"""A required check that already fails on the issue base must not strand the run."""
import json
from pathlib import Path

import pytest

from ai_skills import artifacts, issue as issue_cli, state
from ai_skills.pool import run_pool
from pool_support import FakePoolDriver, install_fake, pool_fixture

REASON = 'pre-existing-gate-failure'


def gate(**changes):
    value = {'command': 'run-browser-suite --filter Notices', 'failing_units': ['Notices.MerchantSeesNotice'],
        'unit_files': ['tests/browser/notices.spec.ts'], 'candidate_sha': 'c' * 40,
        'baseline': {'sha': 'b' * 40, 'result': 'fails', 'evidence': 'Notices.MerchantSeesNotice failed at base'},
        'owning_issues': []}
    value.update(changes)
    return value


def report(**changes):
    value = {'outcome': 'blocked', 'summary': 'Scoped checks passed; the notices browser check fails at base too.',
        'blocking_reasons': [REASON], 'verification': {'passed': False}, 'gate_failure': gate()}
    value.update(changes)
    return value


def blocked_issue(tmp_path, registry=None, *, payload=None, plan=None):
    """Main state with issue 7 in progress and its coordinator report on disk."""
    directory = tmp_path / '7'; directory.mkdir()
    (directory / 'sub-state.json').write_text('{"phase":"modify"}')
    context = tmp_path / 'context-7.md'; context.write_text('original issue context\n')
    report_file = directory / 'report.json'; report_file.write_text(json.dumps(payload or report()))
    entries = {'7': {'status': 'in_progress', 'deps': [], 'issue_dir': str(directory), 'context_file': str(context)}}
    entries.update(registry or {})
    path = tmp_path / 'main-state.json'
    path.write_text(json.dumps({'schema_version': 4, 'issue_registry': entries, 'active_pool_issues': ['7'],
        'execution_plan': plan or {}}))
    return path, directory, report_file


def finalize(path, report_file):
    return state.main(['finalize-issue', '--state-file', str(path), '--issue', '7', '--report-file', str(report_file)])


def entry(path, issue='7'):
    return json.loads(path.read_text())['issue_registry'][issue]


@pytest.mark.parametrize('change,expected', [
    ({'gate_failure': None}, 'missing-gate-failure-evidence'),
    ({'gate_failure': gate(failing_units=[])}, 'invalid-gate-failure-evidence'),
    ({'gate_failure': gate(candidate_sha='')}, 'invalid-gate-failure-evidence'),
    ({'gate_failure': gate(unit_files=['/etc/passwd'])}, 'invalid-gate-failure-unit-files'),
    ({'gate_failure': gate(unit_files=['../outside.ts'])}, 'invalid-gate-failure-unit-files'),
    ({'gate_failure': gate(unit_files=['tests\\..\\..\\outside.ts'])}, 'invalid-gate-failure-unit-files'),
    ({'gate_failure': gate(unit_files=['C:\\repo\\notices.spec.ts'])}, 'invalid-gate-failure-unit-files'),
    ({'gate_failure': gate(unit_files=['\\\\host\\share\\notices.spec.ts'])}, 'invalid-gate-failure-unit-files'),
    ({'gate_failure': gate(unit_files=['tests\\browser\\notices.spec.ts'])}, ''),
    ({'gate_failure': gate(baseline={'sha': 'b' * 40, 'result': 'passes', 'evidence': 'passed'})},
        'gate-failure-baseline-did-not-fail'),
    ({'gate_failure': gate(baseline={'sha': 'b' * 40, 'result': 'fails'})}, 'missing-gate-failure-baseline'),
    ({'outcome': 'failed-review'}, 'gate-failure-requires-blocked-outcome'),
    ({}, ''),
    ({'gate_failure': gate(unit_files=[])}, ''),
])
def test_gate_block_report_needs_complete_baseline_evidence(change, expected):
    assert artifacts.terminal_report_reason('sub-coord', report(**change)) == expected


def test_other_blocked_reports_need_no_gate_evidence():
    payload = report(blocking_reasons=['fixture database unavailable'], gate_failure=None)
    assert artifacts.terminal_report_reason('sub-coord', payload) == ''


def test_issue_report_carries_the_gate_evidence_or_refuses(tmp_path):
    directory = tmp_path / '7'; directory.mkdir()
    with pytest.raises(issue_cli.IssueError, match='missing-gate-failure-evidence'):
        issue_cli.write_issue_report(issue_dir=directory, outcome='blocked', summary='gate', blocking_reasons=[REASON])
    evidence = tmp_path / 'gate.json'; evidence.write_text(json.dumps(gate()))
    written = issue_cli.write_issue_report(issue_dir=directory, outcome='blocked', summary='gate',
        blocking_reasons=[REASON], gate_failure_file=evidence)
    assert json.loads((directory / 'report.json').read_text())['gate_failure'] == gate()
    assert written['report']['gate_failure']['baseline']['result'] == 'fails'


def test_first_gate_block_requeues_the_issue_for_one_repair(tmp_path, capsys):
    path, directory, report_file = blocked_issue(tmp_path)
    finalize(path, report_file)
    assert capsys.readouterr().out.strip() == 'pending'
    saved = entry(path)
    assert saved['status'] == 'pending' and saved['blocking_reasons'] == []
    assert saved['gate_block']['repair_attempts'] == 1 and saved['gate_block']['last_action'] == 'repair'
    context = Path(saved['context_file']).read_text()
    assert 'GATE_RESUME_MODE=repair' in context
    assert 'GATE_CANDIDATE_SHA=' + 'c' * 40 in context
    assert 'GATE_REPAIR_FILES=["tests/browser/notices.spec.ts"]' in context
    assert context.endswith('original issue context\n')
    # The candidate's resume state is kept: this is a continuation, not a fresh retry.
    assert (directory / 'sub-state.json').read_text() == '{"phase":"modify"}'
    assert report_file.exists()
    assert json.loads(path.read_text())['active_pool_issues'] == []


def test_crash_recovery_of_a_gate_resume_keeps_the_gate_instructions(tmp_path):
    path, directory, report_file = blocked_issue(tmp_path)
    finalize(path, report_file)
    recovery = directory / 'recovery-context.md'
    state.main(['write-sub-coord-recovery-context', '--state-file', str(path), '--issue', '7',
        '--context-file', str(recovery), '--attempt', '1', '--reason', 'sub-coordinator-died'])
    text = recovery.read_text()
    assert 'SUB_COORD_RECOVERY_MODE=1' in text and 'GATE_RESUME_MODE=repair' in text
    assert text.endswith('original issue context\n')


def test_second_gate_block_stays_blocked_with_a_resume_path(tmp_path, capsys):
    path, directory, report_file = blocked_issue(tmp_path)
    finalize(path, report_file)
    finalize(path, report_file)
    assert capsys.readouterr().out.split() == ['pending', 'blocked']
    saved = entry(path)
    assert saved['status'] == 'blocked' and REASON in saved['blocking_reasons']
    assert saved['gate_block']['repair_attempts'] == 1 and saved['gate_block']['last_action'] == 'blocked'
    state.main(['status-board', '--state-file', str(path)])
    assert 'blocked(gate)' in capsys.readouterr().out

    assert state.main(['resume-gate-block', '--state-file', str(path), '--issue', '7']) == 0
    assert capsys.readouterr().out.strip() == 'pending'
    saved = entry(path)
    assert saved['status'] == 'pending' and saved['gate_block']['repair_attempts'] == 1
    context = Path(saved['context_file']).read_text()
    assert 'GATE_RESUME_MODE=manual' in context and 'GATE_RESUME_ATTEMPT=2' in context
    # Resume contexts never nest: each wraps the original issue context once.
    assert context.count('Original sub-coordinator context follows:') == 1
    assert (directory / 'sub-state.json').exists()


def test_gate_with_no_repairable_file_is_not_repaired(tmp_path, capsys):
    path, _, report_file = blocked_issue(tmp_path, payload=report(gate_failure=gate(unit_files=[])))
    finalize(path, report_file)
    assert capsys.readouterr().out.strip() == 'blocked'
    assert entry(path)['gate_block'].get('repair_attempts', 0) == 0


def test_repair_budget_of_zero_disables_automatic_repair(tmp_path, capsys):
    path, _, report_file = blocked_issue(tmp_path, plan={'gate_repair_attempts': 0})
    finalize(path, report_file)
    assert capsys.readouterr().out.strip() == 'blocked'


def test_unfinished_owner_is_awaited_before_any_repair(tmp_path, capsys):
    owners = {'5': {'status': 'pending', 'deps': []}, '6': {'status': 'completed', 'deps': []},
        '8': {'status': 'pending', 'deps': [7]}}
    path, _, report_file = blocked_issue(tmp_path, owners,
        payload=report(gate_failure=gate(owning_issues=[5, 6, 8, 7, 99])))
    finalize(path, report_file)
    saved = entry(path)
    # 6 is finished, 8 waits on this issue, 7 is this issue, 99 is not in the run.
    assert saved['status'] == 'pending' and saved['deps'] == [5]
    assert saved['gate_block']['last_action'] == 'wait-owner' and saved['gate_block'].get('repair_attempts', 0) == 0
    assert 'GATE_RESUME_MODE=wait-owner' in Path(saved['context_file']).read_text()
    state.main(['status-board', '--state-file', str(path), '--oneline'])
    assert '#7 blocked:5' in capsys.readouterr().out

    # The owner's fix did not help: the next block gets the single repair, not another wait.
    finalize(path, report_file)
    assert entry(path)['gate_block']['last_action'] == 'repair'


def test_resume_refuses_an_issue_blocked_for_another_reason(tmp_path, capsys):
    path, _, report_file = blocked_issue(tmp_path,
        payload=report(blocking_reasons=['fixture database unavailable'], gate_failure=None))
    finalize(path, report_file)
    assert state.main(['resume-gate-block', '--state-file', str(path), '--issue', '7']) == 2
    assert 'not blocked on a pre-existing gate failure' in capsys.readouterr().err
    assert entry(path)['status'] == 'blocked'


def test_pool_repairs_once_then_runs_the_dependent(tmp_path, monkeypatch):
    config = pool_fixture(tmp_path, {1: {}, 2: {'deps': [1]}}, parallel=1)
    driver = FakePoolDriver(outcomes={'1': [report(), 'completed']}); install_fake(monkeypatch, driver)
    assert run_pool(config).state == 'pool-empty'
    assert [str(item.agent_run.issue) for item in driver.started] == ['1', '1', '2']
    assert 'GATE_RESUME_MODE=repair' in Path(driver.started[1].agent_run.context_file).read_text()
    registry = json.loads(Path(config.state_file).read_text())['issue_registry']
    assert registry['1']['status'] == registry['2']['status'] == 'completed'
    events = config.resolved().events_log.read_text()
    assert events.count('type=gate-block|issue=1|action=repair') == 1
    assert 'type=pool-unreachable' not in events


def test_pool_reports_how_to_resume_when_the_repair_fails(tmp_path, monkeypatch):
    config = pool_fixture(tmp_path, {1: {}, 2: {'deps': [1]}}, parallel=1)
    driver = FakePoolDriver(outcomes={'1': [report()]}); install_fake(monkeypatch, driver)
    assert run_pool(config).state == 'pool-empty'
    assert [str(item.agent_run.issue) for item in driver.started] == ['1', '1']
    events = config.resolved().events_log.read_text()
    assert 'type=gate-block|issue=1|action=blocked' in events
    assert 'resume=ai-skills state resume-gate-block --state-file' in events
    assert 'type=pool-unreachable' in events and '2:1' in events
    assert '#1 blocked(gate)' in events

    # After the check is fixed, one command puts the issue and its dependent back in play.
    state.main(['resume-gate-block', '--state-file', str(config.state_file), '--issue', '1'])
    driver.outcomes['1'] = ['completed']
    driver.started.clear()
    assert run_pool(config).state == 'pool-empty'
    assert [str(item.agent_run.issue) for item in driver.started] == ['1', '2']
    assert 'GATE_RESUME_MODE=manual' in Path(driver.started[0].agent_run.context_file).read_text()
