"""Deterministic pool fixtures; no provider executable or network connection."""
import json
import time
from pathlib import Path
from ai_skills.pool import PoolConfig
from ai_skills.dispatch import WorkerResult
from ai_skills.storage import write_json_atomic

class FakePoolDriver:
    def __init__(self,outcomes=None,delays=None):
        self.outcomes=outcomes or {};self.delays=delays or {};self.started=[];self.workers={};self.maximum=0
    def dispatch(self,config):
        issue=str(config.agent_run.issue);sequence=self.outcomes.get(issue,['completed'])
        outcome=sequence[min(sum(str(old.agent_run.issue)==issue for old in self.started),len(sequence)-1)]
        self.started.append(config)
        self.workers[str(config.state_file)]={'config':config,'outcome':outcome,'ticks':self.delays.get(issue,0),'done':False}
        self.maximum=max(self.maximum,sum(not item['done'] for item in self.workers.values()))
        Path(config.state_file).parent.mkdir(parents=True,exist_ok=True)
        write_json_atomic(Path(str(config.state_file)+'.config.json'),config.to_record())
        write_json_atomic(config.state_file,{'state':'running'})
        return WorkerResult('running',0,Path(config.state_file))
    def adopt(self,path):
        item=self.workers[str(path)];config=item['config'];outcome=item['outcome']
        # A dict outcome is a complete report, for outcomes that carry extra evidence.
        report=outcome if isinstance(outcome,dict) else None
        if report is not None: outcome=report['outcome']
        if item['ticks']:
            item['ticks']-=1
            return WorkerResult('running',0,Path(path))
        if not item['done']:
            item['done']=True
            if outcome in ('crash','compaction'):
                write_json_atomic(Path(config.agent_run.issue_dir)/'sub-state.json',{'phase':'impl','in_flight_agents':[], 'compaction_requested':outcome=='compaction'})
            else:
                write_json_atomic(Path(config.agent_run.result_file),report or {'outcome':outcome,'summary':'fixture '+outcome,'verification':{'passed':outcome=='completed'},'blocking_reasons':['fixture blocker'] if outcome=='blocked' else []})
            write_json_atomic(Path(path),{'state':'failed' if outcome in ('crash','compaction') else 'completed','return_code':1 if outcome in ('crash','compaction') else 0})
        if outcome not in ('crash','compaction'):
            from ai_skills.outcomes import pending_outcome, outcome_path, role_artifact_paths
            import time
            run=config.agent_run
            journal=pending_outcome(run_id=run.run_id,attempt_id=run.attempt_id,issue=str(run.issue),role=run.role,
                state_file=path,expected_artifacts=role_artifact_paths(role=run.role,result_file=run.result_file,issue_dir=run.issue_dir))
            journal.update(status='success',finished_at=time.time(),provider_return_code=0,worker_return_code=0,issue_outcome=outcome)
            write_json_atomic(outcome_path(path),journal)
        return WorkerResult('failed' if outcome in ('crash','compaction') else 'completed',1 if outcome in ('crash','compaction') else 0,Path(path))


def pool_fixture(tmp_path,issues,*,parallel=2,strict=False):
    registry={}
    for issue,info in issues.items():
        context=tmp_path/f'context-{issue}.md';context.write_text('fixture context')
        registry[str(issue)]={'status':'pending','deps':[],'context_file':str(context),**info}
    state=tmp_path/'.run-with-it'/'main-state.json';state.parent.mkdir(parents=True,exist_ok=True)
    state.write_text(json.dumps({'schema_version':4,'issue_registry':registry,'execution_plan':{'topo_order':list(issues),'parallel_jobs':parallel,'concurrency_policy':'strict' if strict else 'permissive'}}))
    return PoolConfig(state_file=state,parallel_jobs=parallel,poll_seconds=.001,heartbeat_seconds=.01,sub_coord_agent='fake',sub_coord_model='fixture')


def install_fake(monkeypatch,driver):
    import ai_skills.pool as pool
    monkeypatch.setattr(pool,'dispatch_worker',driver.dispatch)
    monkeypatch.setattr(pool,'adopt_worker',driver.adopt)
    monkeypatch.setattr(pool,'update_github',lambda request:None)


def _provider_started(state_file):
    """Production deadlines count from the durable provider identity, so simulated time waits for it."""
    try: return bool(json.loads(Path(state_file).read_text()).get('provider_identity'))
    except (OSError,ValueError): return False


class SimulatedClock:
    """Monotonic clock that advances per dispatcher poll, so former limits pass without real waits."""
    def __init__(self,step,state_file=None):
        self.step=step;self.offset=0;self.state_file=state_file
    def monotonic(self):
        if self.state_file is None or _provider_started(self.state_file):
            self.offset+=self.step
        return time.monotonic()+self.offset


def install_simulated_dispatch(monkeypatch,step=600.0):
    """Run each pool attempt in-process on a simulated clock; returns per-attempt records.

    Detached dispatchers run their poll loop in a child process that monkeypatching cannot reach,
    so attempts are forced in-process while the production deadline logic runs unchanged.
    """
    import dataclasses
    from types import SimpleNamespace
    import ai_skills.dispatch as dispatch
    import ai_skills.pool as pool
    clock=SimulatedClock(step);records=[];real_dispatch=dispatch.dispatch_worker
    def simulated_dispatch(config):
        before=clock.offset;clock.state_file=config.state_file
        result=real_dispatch(dataclasses.replace(config,detach=False))
        records.append(SimpleNamespace(config=config,result=result,simulated_seconds=clock.offset-before))
        return result
    monkeypatch.setattr(dispatch,'time',SimpleNamespace(monotonic=clock.monotonic,sleep=time.sleep,time=time.time))
    monkeypatch.setattr(pool,'dispatch_worker',simulated_dispatch)
    return records


def real_pool_fixture(tmp_path,*,delay=.15,mode='completed',limits=None):
    import os,sys
    from dataclasses import replace
    config=pool_fixture(tmp_path,{1:{}},parallel=1)
    context=tmp_path/'context-1.md';context.write_text(f'OUTCOME={mode}\nDELAY={delay}\n')
    script=tmp_path/'provider.py'
    script.write_text('''import json,os,sys,time
from pathlib import Path
payload=sys.argv[1]
issue=os.environ['RUN_WITH_IT_ISSUE']
role=os.environ['RUN_WITH_IT_ROLE']
with Path('launches.log').open('a') as stream:
    stream.write(json.dumps({'issue':issue,'role':role,'forced_agent':os.environ.get('FORCED_AGENT'),'forced_model':os.environ.get('FORCED_MODEL')})+'\\n')
recovery='SUB_COORD_RECOVERY_MODE=1' in payload or role=='merge-recovery'
mode=next((line.split('=',1)[1] for line in payload.splitlines() if line.startswith('OUTCOME=')),'completed')
delay=float(next((line.split('=',1)[1] for line in payload.splitlines() if line.startswith('DELAY=')),os.environ.get('FIXTURE_DELAY','0')))
time.sleep(delay)
if mode in ('crash','compaction') and not recovery:
    path=Path(os.environ['RUN_WITH_IT_ISSUE_DIR'])/'sub-state.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'phase':'impl','in_flight_agents':[],'compaction_requested':mode=='compaction'}))
    raise SystemExit(1)
result=Path(os.environ['RUN_WITH_IT_RESULT_FILE']);result.parent.mkdir(parents=True,exist_ok=True)
result.write_text(json.dumps({'outcome':'completed' if recovery else mode,'summary':'real fake provider','verification':{'passed':True,'evidence':'fixture'},'blocking_reasons':['fixture blocker'] if mode=='blocked' and not recovery else []}))
print('STATUS|type=heartbeat|issue='+issue+'|role='+role+'|progress=done',flush=True)
''')
    registry=tmp_path/'registry.json';registry.write_text(json.dumps({'agents':{'fake':{'invocation':{'command':sys.executable,'args_template':[str(script),'{{prompt}}']},'permission_modes':{'default':''},'model':{'default':'fixture','flag_template':''}}}}))
    prompt=tmp_path/'prompt.md';prompt.write_text('Write fixture report and exit.')
    return replace(config,registry_file=registry,prompt_file=prompt,merge_prompt_file=prompt,poll_seconds=.01,heartbeat_seconds=.05,bootstrap_seconds=5,**({'hard_limit_seconds':5} if limits is None else limits),environment=dict(os.environ, RUN_WITH_IT_GITHUB_UPDATES='0', FIXTURE_DELAY=str(delay)))


def recovery_child(issue_dir, monkeypatch, *, wrapper='alive', provider='dead', exit_code=0):
    """Persist admitted child files with process evidence in its own worktree."""
    from dataclasses import asdict
    from ai_skills.dispatch import WorkerConfig, expected_artifact_paths
    from ai_skills.outcomes import outcome_path, pending_outcome
    from ai_skills.processes import Liveness, ProcessIdentity, ProcessSupervisor
    from ai_skills.runner import AgentRunConfig

    issue_dir = Path(issue_dir)
    worktree = issue_dir/'worktree'
    records = worktree/'.ai-skills'/'processes'
    path = issue_dir/'workers'/'child.state.json'
    run = AgentRunConfig(agent='fake', model='fixture', context_file=issue_dir/'context.md',
        prompt_file=issue_dir/'prompt.md', repo_root=worktree, issue_dir=issue_dir,
        issue=issue_dir.name, role='complexity', cycle='1', run_id='child-run', attempt_id='child-attempt',
        state_file=path, done_file=path.with_name('child.done'), result_file=path.with_name('child-result.json'))
    config = WorkerConfig(run, path, detach=True)
    write_json_atomic(Path(str(path)+'.config.json'), config.to_record())
    write_json_atomic(path, {'state':'running', 'run_id':run.run_id, 'attempt_id':run.attempt_id})
    write_json_atomic(outcome_path(path), pending_outcome(run_id=run.run_id, attempt_id=run.attempt_id,
        issue=run.issue, role=run.role, state_file=path, expected_artifacts=expected_artifact_paths(config)))
    identities = {run.run_id:asdict(ProcessIdentity(4000, 1, 'fixture', run.run_id, run.attempt_id)),
        run.run_id+'-dispatcher':asdict(ProcessIdentity(4001, 1, 'fixture', run.run_id+'-dispatcher', run.attempt_id))}
    ownership = {'wrapper':wrapper, 'provider':provider, 'exit_code':exit_code}
    inspect, lookup, return_code = ProcessSupervisor.inspect, ProcessSupervisor.lookup_attempt, ProcessSupervisor.return_code

    def fake_lookup(supervisor, run_id, attempt_id):
        if supervisor.directory == records and attempt_id == run.attempt_id and run_id in identities:
            kind = 'wrapper' if run_id.endswith('-dispatcher') else 'provider'
            if ownership[kind] != 'missing':
                return {'identity':identities[run_id]}
        return lookup(supervisor, run_id, attempt_id)

    def fake_inspect(supervisor, identity):
        if supervisor.directory == records and identity.attempt_id == run.attempt_id:
            key = 'wrapper' if identity.run_id.endswith('-dispatcher') else 'provider'
            return Liveness(ownership[key], reason='fixture '+key)
        return inspect(supervisor, identity)

    def fake_return_code(supervisor, identity):
        if supervisor.directory == records and identity == ProcessIdentity(**identities[run.run_id]):
            return ownership['exit_code']
        return return_code(supervisor, identity)

    monkeypatch.setattr(ProcessSupervisor, 'lookup_attempt', fake_lookup)
    monkeypatch.setattr(ProcessSupervisor, 'inspect', fake_inspect)
    monkeypatch.setattr(ProcessSupervisor, 'return_code', fake_return_code)
    ledger = {key:str(getattr(run, key)) for key in ('state_file','result_file','done_file','run_id','attempt_id','role')}
    ledger['cycle'] = 1
    return config, ledger, ownership


def finalize_prelaunch_child(child, reason):
    from ai_skills.dispatch import _finalize_attempt, _record_stop_intent

    if reason == 'interrupted':
        _record_stop_intent(child, reason)
    result = _finalize_attempt(child, provider_return_code=None, reason=reason,
        failure_class='infrastructure', prelaunch_failure=True)
    assert result.state == ('interrupted' if reason == 'interrupted' else 'failed')
    assert result.reason == reason


def valid_complexity_result():
    from ai_skills.artifacts import COMPLEXITY_SCHEMA_VERSION, COMPLEXITY_SCORE_KEYS

    return {'schema_version':COMPLEXITY_SCHEMA_VERSION,
            'level':'quite-easy', 'total':len(COMPLEXITY_SCORE_KEYS),
            'scores':{key:1 for key in COMPLEXITY_SCORE_KEYS},
            'rationale':{key:'fixture' for key in COMPLEXITY_SCORE_KEYS},
            'files_inspected':['src/example.py']}
