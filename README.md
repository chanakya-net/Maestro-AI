# Maestro-AI (AI-Skills)

Turn a software request into small tasks, tested changes, and a pull request.

Maestro-AI helps coding agents work through a project without losing track of the plan. You decide what should be built; the agents clarify the details, implement the work, check it, and report the result.

There are two parts:

- **Seven skills** guide the conversations and tasks: requirements, planning, coding, debugging, design discussions, and concise replies.
- **A Python runtime** starts agents, schedules ready work, saves progress, validates results, and helps recover interruptions. It uses the same commands on **Windows, macOS, and Linux**.

You bring your code repository and installed, authenticated coding agents (Codex, Claude Code, Antigravity, GitHub Copilot). Maestro-AI uses the subscriptions you already have, not metered API keys, and coordinates the work.

![Maestro-AI architecture: break-req, create-git-issue, run-with-it and a final PR, with the run-with-it runtime below](.github/images/architecture.svg)

[Get started](#get-started) · [Choose a skill](#choose-a-skill) · [How a run works](#how-a-run-works) · [Technical reference](#technical-reference) · [Credits](#credits)

New to Maestro-AI? Read the illustrated **[practical guide](GUIDE.md)** first.

## The usual workflow

| 1. Understand | 2. Plan | 3. Build and check |
| --- | --- | --- |
| `break-req` | `create-git-issue` | `run-with-it` |
| Agree on behavior, constraints, and unanswered questions. | Review a product requirements document (PRD), then approve small implementation issues. | Work through ready issues, verify changes, handle review, and prepare a final PR. |

Start with the stage you need. Prepared issues can go straight to `run-with-it`. Debugging and paired design are separate entry points; you do not need every skill for every task.

<a id="installation"></a>

## Get started

<a id="requirements"></a>

### What you need

- **Python 3.12 or newer** and **Git**.
- An installed, authenticated coding-agent CLI for execution, such as Codex, Claude Code, Agy, or OpenCode. Providers distributed through npm also need Node.js.
- The authenticated **GitHub CLI (`gh`)** for GitHub issues and PRs. Local planning and runtime diagnostics do not require GitHub access.

The registry controls supported models and availability. The installer registers skills and packages the runtime; it does not install Python, Node.js, or coding agents, sign in to their accounts, or broaden their permissions.

### 1. Install Maestro (recommended: `uv` or `pipx`, no clone needed)

With [`uv`](https://docs.astral.sh/uv/):

```text
uv tool install git+https://github.com/chanakya-net/Maestro-AI.git && maestro install
```

With [`pipx`](https://pipx.pypa.io/):

```text
pipx install git+https://github.com/chanakya-net/Maestro-AI.git && maestro install
```

Add `--dry-run` to `maestro install` first if you want to preview which skill directories will be registered. When run without `--source`, `maestro install` packages the installed `ai-skills` distribution itself into an immutable runtime under `~/.ai-skill-collections/assets/runtimes/` and registers all seven skills for your detected coding agents.

<details>
<summary><strong>Manual install from a source checkout (macOS / Linux / Windows)</strong></summary>

Clone the repository if you are contributing or installing offline:

```text
git clone https://github.com/chanakya-net/Maestro-AI.git
cd Maestro-AI
```

**macOS / Linux** (Python 3.12+):

```text
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m ai_skills install --source . --dry-run
.venv/bin/python -m ai_skills install --source .
```

**Windows**:

```text
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install .
.venv\Scripts\python.exe -m ai_skills install --source . --dry-run
.venv\Scripts\python.exe -m ai_skills install --source .
```

</details>

### 2. Check the setup

```text
maestro doctor --json
maestro harness detect
```

The `maestro`, `ai-skills`, and `python -m ai_skills` commands provide the same operations. With `uv tool` or `pipx`, `maestro` and `ai-skills` are placed directly on your `PATH`; from a source checkout, activate `.venv` or call `.venv/bin/maestro` (`.venv\Scripts\maestro.exe` on Windows). Operational commands use a run pin first, then the active managed runtime. No arguments, help, version, doctor, install, and uninstall run locally; doctor reports the invoking environment.

`doctor` checks the interpreter and maintained resources. `harness detect` shows which supported coding CLIs are installed and ready; use each provider's own sign-in process to establish account access.

### 3. Open your coding agent in the project you want to work on

Invoke a skill using your agent's normal skill mechanism. Start with `break-req` for a new idea, `help-me-debug` for a diagnosis, or `run-with-it` for prepared issues. These skill names are not shell commands.

The skills prepare the files and runtime configuration for you. The command reference below is for inspecting or configuring that work when you need more control.

<details>
<summary><strong>Installation options, protected files, and uninstall</strong></summary>

Installation packages the maintained prompts, registry, and all seven skills into an immutable runtime under `~/.ai-skill-collections/assets/runtimes/`. It publishes `runtime.json` only after verification. Use `--assets-dest PATH` to select another destination and `--only codex` (or another listed profile) to limit registrations. `install --list` lists profiles. A built wheel can replace `.` in `--source`.

**Existing installations:** To obtain `maestro` for the first time, start from a fresh official checkout containing this command (or use an appropriate wheel). Use the original separately owned bootstrap virtual environment, or create a new one with step 2 if it is absent. Do not install into a directory under `assets/runtimes/`. From the checkout, refresh the bootstrap package even if its version is unchanged:

```text
# macOS / Linux
.venv/bin/python -m pip install --upgrade --force-reinstall .
.venv/bin/python -m ai_skills install --source . --dry-run
.venv/bin/python -m ai_skills install --source .

# Windows
.venv\Scripts\python.exe -m pip install --upgrade --force-reinstall .
.venv\Scripts\python.exe -m ai_skills install --source . --dry-run
.venv\Scripts\python.exe -m ai_skills install --source .
```

Retain your chosen `--assets-dest` and `--only` options on both install commands. A managed runtime installation does not rewrite scripts in an older bootstrap environment or add directories to PATH. Activate the refreshed environment or use the full command paths above. The module form remains available for installation and recovery.

Existing unowned skill directories are protected. Inspect the dry-run output, then use `--replace-existing` to migrate an older installation explicitly; the installer preserves backups and records ownership. Registration uses local packaged content rather than fetching a changing branch.

Updates skip an already recorded source commit without changing the installation. Use `python -m ai_skills update --force` to refresh managed registrations at the same commit, with the usual ownership checks and backups. Existing immutable runtimes are verified and reused, preserving pinned runs. Missing legacy commit metadata is treated as unknown and triggers an update. `--dry-run --force` previews the refresh.

Preview an official update before applying it with `python -m ai_skills update --dry-run`. The JSON output includes the resolved main commit, selected integrations, any planned registration backup paths (backups of user-edited registrations include a timestamp chosen when the update applies, so preview shows `.edited-<UTC-timestamp>.` with `time_dependent: true` instead of an exact path), and whether the active runtime already matches. Preview downloads source into temporary storage, removes it afterward, and does not install a runtime or change registrations. Pass `--only <integration>` to preview an explicit selection; repeat the option to select multiple integrations.

**Update prerequisites and recovery:** Automatic updates require an owned active `runtime.json`; if the error says **install first**, use `ai-skills install --source <checkout-or-wheel>` from a separate bootstrap environment (see **Existing installations** above), or bootstrap a selected integration with `ai-skills update --only <integration>`. Updates also require Git on PATH, network access to github.com, and dependencies in the invoking runtime that satisfy the target requirements. Dependencies are pinned into the isolated candidate; updates never silently resolve new versions. Compatibility checks accept numeric release versions with `==`, `!=`, `>=`, `<=`, `>`, `<`, `~=`, comma-separated constraints and equality wildcards. Unsupported version or requirement syntax fails safely. `tzdata` is now required on every platform: if an update reports it as not installed in the invoking runtime, refresh the bootstrap package once (see **Existing installations** above), or reinstall it with the `uv tool` or `pipx` tool you used.

For an **unowned or invalid manifest**, back it up, inspect ownership, remove only the invalid manifest when appropriate, then reinstall; preserve existing runtime directories and registration backups. For **official source failed/timed out**, check Git, network access, and repository availability, then retry. Fetches are bounded and temporary checkouts are removed on success or failure. For an **incompatible dependency** or candidate **dependency check failed**, refresh the separately owned bootstrap environment from a fresh official checkout using **Existing installations**, then retry. Do not modify an immutable runtime under `assets/runtimes/`. These failures leave the active installation unchanged. If an earlier activation has **pending installation recovery**, a normal update attempts recovery first; preview cannot repair it. For **recovery incomplete**, inspect the reported journal and paths, restore access or missing originals, and retry before updating again. Recovery errors retain their recovery status instead of reporting an unchanged installation.

```text
python -m ai_skills uninstall --dry-run
python -m ai_skills uninstall
```

Uninstall removes owned registrations and restores preserved originals when safe. Edited or unrecognized content is preserved. Runtime versions are retained because other runs may still pin them; inspect the reported retained paths before any manual cleanup.

</details>

<a id="skills"></a>

## Choose a skill

| What you want to do | Skill | What you get |
| --- | --- | --- |
| Work out the details before coding | [`break-req`](skills/break-req/SKILL.md) | Decisions and implementation steps in `technical_requirements.md`. It stops before changing product code or creating issues. |
| Turn agreed requirements into issues | [`create-git-issue`](skills/create-git-issue/SKILL.md) | A PRD and small implementation issues with dependencies. You approve the PRD and issue breakdown before publication. Local fallback: `prd.md` and `issues.md`. |
| Work through ready issues | [`run-with-it`](skills/run-with-it/SKILL.md) | Implemented changes, verification results, GitHub progress updates, and a final PR. Failed or blocked work is reported. |
| Find out why something is broken | [`help-me-debug`](skills/help-me-debug/SKILL.md) | A human-readable `debug_human_report.md` and a detailed implementation handoff in `debug_llm_context.md`. It stops before applying a fix. |
| Explore alternatives before choosing | [`pair-colleague`](skills/pair-colleague/SKILL.md) | A bounded discussion between two AI colleagues and a `final-solution.md` decision document, including trade-offs and disagreements. |
| Implement assigned work with tests first | [`tdd-implementation`](skills/tdd-implementation/SKILL.md) | One behavior at a time: a failing test, enough code to pass, then refactoring with passing tests. Both positive and negative paths are covered. |
| Keep assistant replies short | [`save-tokens`](skills/save-tokens/SKILL.md) | Compact narration. Code, plans, issue bodies, PR descriptions, and saved workflow records keep their normal format. |

<details>
<summary><strong>Example: add invoice CSV export</strong></summary>

Imagine your request is: **“Let users export their invoices as a CSV file.”**

1. **Agree on the behavior.** `break-req` helps settle the fields, permissions, filters, and error cases. It explores the codebase before asking for facts it can find itself, and saves the agreed requirements.
2. **Approve small tasks.** `create-git-issue` proposes a basic export, then support for active filters and an empty-results message. Each issue covers its behavior across the app and tests. You review the PRD and the breakdown before publication.
3. **Run the prepared issues.** `run-with-it` starts work whose prerequisites are complete. Independent work can run together; overlapping work waits under the ownership rules.
4. **Build and check.** Workers implement each issue in its own Git workspace, run the required checks, commit changes, and address review feedback when needed.
5. **Combine accepted changes.** Issue branches merge into a shared feature branch. Merge problems go through recovery. Successful issues are updated and closed as they finish; failed or blocked issues stay open with an explanation.
6. **Review the final PR.** Once every issue has an outcome, the coordinating agent reports what finished and what could not proceed, and prepares the PR from the shared feature branch.

This example uses GitHub. When GitHub is unavailable, local planning and permitted local issue intake remain available; GitHub updates and PR creation still require access.

</details>

<a id="execution-flow"></a>

## How a run works

The main agent prepares the plan. A Python scheduler keeps ready issues moving. Each issue gets its own coordinator, which assigns implementation, review, and recovery work to workers.

| Role | In plain language |
| --- | --- |
| **Main orchestrator** | The agent in your main session. It prepares issues and context, watches the run, and produces the final report and PR. It does not implement issues itself. |
| **Python pool** | One scheduler starts ready issues, respects dependencies and ownership limits, fills freed slots, saves outcomes, and performs per-issue GitHub updates. |
| **Issue coordinator** | Called a *Sub-Coordinator* in the source. It owns one issue from scoring and model selection through implementation, review, integration, and a compact report. |
| **Workers** | Each does one job: score, plan, implement, review, or revise. Recovery workers handle missing or invalid reports and failed merges. |

A **worktree** is a separate Git working folder and branch. An **artifact** is a saved result file, such as a plan, review, or verification report. These let the next agent continue from files rather than relying on chat memory.

The default is up to **four issue coordinators** at once, subject to readiness and ownership rules. Coordinators also launch workers for their phases; four is the issue limit, not a total process limit. Use `PARALLEL_JOBS=1` for one issue at a time.

Only completed prerequisites release dependent issues. GitHub task dependencies come from `## Blocked by`; a parent PRD link is context, not a dependency. New plans use strict concurrency rules to keep overlapping work apart.

A final PR proposes accepted changes to the base branch. Creating it does not merge it. Successful issues are closed during the run; failed and blocked issues stay open with evidence.

<a id="harness-shares"></a>

### Use the subscriptions you already have

Maestro doesn't call paid model APIs itself. Workers run through the coding CLIs you already have installed and signed in to: **Codex**, **Claude Code**, **Antigravity (`agy`)** and **GitHub Copilot**. Their usage counts against your existing subscriptions, not a separate API bill.

When a new `run-with-it` run starts, Maestro checks which of these CLIs are installed and asks once how to split the work, with the default split as the recommended option:

```text
Found Codex, Claude Code, Antigravity, GitHub Copilot. How should work be split?
- (Recommended) Default: Antigravity 34% · Codex 34% · Claude Code 23% · GitHub Copilot 9%
- Custom split, e.g. codex=50, claude=30, agy=20   (0 leaves a CLI out)
```

- Only installed CLIs that have usable models are offered. With just one installed, Maestro uses it without asking.
- Your split is the run's overall target. The registry's per-difficulty preferences are kept but shifted toward your split; for example, Antigravity still gets a little more `medium` work than its overall share. A CLI at 0% is never used.
- The split is a target, not a quota. A CLI only gets work at difficulty levels where it has suitable models. With the current model list, GitHub Copilot only takes `quite-easy` and `easy` work.
- The answer is saved to `.run-with-it/harness-plan.json` and reused on resume. Set `HARNESS_SHARES=default` or `HARNESS_SHARES=codex=60,claude=40` to skip the question.

```text
python -m ai_skills harness detect
python -m ai_skills harness plan --run-root . --shares codex=60,claude=40
python -m ai_skills harness show --run-root .
```

<details>
<summary><strong>Detailed execution flow and architecture diagram</strong></summary>

```mermaid
flowchart TD
    A[Requirements and constraints] --> B[Issues and dependency plan]
    B --> C[Main orchestrator prepares state and issue context]
    C --> D[Python pool admits ready issues within concurrency limits]
    D --> E[Issue coordinator in an isolated Git worktree]
    E --> F[Complexity routing, planning and implementation]
    F --> G[Review and verification]
    G -->|Changes needed| F
    G -->|Accepted| H[Verified integration into the shared feature branch]
    H --> I[Persist result and update issue progress]
    I --> D
    D -->|No active or ready issues| J[Read final state and report blockers or create final PR]
```

1. The main orchestrator loads the issues, writes the dependency/concurrency plan, and prepares context for every pending executable issue. New plans use strict concurrency metadata so overlapping work does not run together.
2. One pool owns scheduling. It records each launch intent before dispatch, admits ready issues up to the configured limit, and fills freed slots as dependencies complete. Missing issue context must be supplied before that issue can launch.
3. Each issue coordinator routes its own workers through implementation, review, and bounded recovery. Coordinator model selection and worker model selection remain independent. Structured artifacts and Git evidence determine completion.
4. Accepted work goes through verified Git integration. Merge failures enter merge recovery; only completed dependencies unblock further work. The pool persists terminal reports and applies authorized GitHub progress updates.
5. The main orchestrator watches the pool, reads the final state, and prepares the final ledger and PR. A drained pool can still have blocked or unreachable issues, which must be reported.

**Required checks that already fail.** When a required check fails on an issue, the worker reruns the failing tests on the issue's base commit. If they pass there, the issue caused the failure and is reported as `failed-review`, wherever the test file lives. If they fail there too, the issue is not at fault: it keeps its commit and is reported as `pre-existing-gate-failure`. The pool then waits for an unfinished issue that owns the failing tests, or re-dispatches the issue once to repair those test files (never product code, never a weakened assertion). If that is not enough, the issue shows as `blocked(gate)` and resumes with its commit intact once the check is fixed:

```bash
ai-skills state resume-gate-block --state-file .run-with-it/main-state.json --issue <n>
```

Set `execution_plan.gate_repair_attempts` to `0` in the main state to turn the automatic repair off.

</details>

<details>
<summary><strong>Paired design: two colleagues, one decision document</strong></summary>

Use `pair-colleague` separately when you want to compare solutions before implementing one.

You explicitly choose each colleague's agent, model, and reasoning effort. Both work read-only and receive the same saved context for each round. The coordinating agent reads both responses, records agreements and disagreements, and chooses the next focus.

Defaults are **at least 3 rounds and at most 8**. Matching “ready” responses do not end the discussion automatically: the coordinating agent decides whether the evidence is sufficient. It then writes `final-solution.md` with the selected approach, rejected alternatives, risks, and unresolved disagreements.

Runtime flow: `pair start` → `pair run-round` → coordinator assessment and `pair record-decision` → another round or `pair finalize`.

`pair status --run-dir PATH` reports the resume point. A busy round (exit 4) means wait and collect the existing attempt rather than launch another. See the [skill instructions](skills/pair-colleague/SKILL.md) for configuration and exact steps.

</details>

## Progress, failures, and recovery

Progress messages show the current stage and activity counts. Saved state records what is waiting, running, completed, or blocked.

**A successful process exit is not enough to mark work complete.** Managed results must pass validation, including required verification and Git evidence for implementation work. Unverified changes are preserved for recovery rather than counted as successful.

Existing agents can still be running after a chat or terminal stops. Resume using the saved run: the runtime checks process identities and results before starting replacements. Live or uncertain ownership prevents duplicate launches. An empty pool can still leave blocked or unreachable issues, so the final report must show what could not proceed.

<details>
<summary><strong>Saved files, resuming, and cleanup</strong></summary>

| Path | What it contains |
| --- | --- |
| `.run-with-it/main-state.json` | Overall plan, issue states, completed summaries, and final ledger. |
| `.run-with-it/issues/<n>/report.json` | A compact result for one issue, with verification and blockers. |
| `.run-with-it/issues/<n>/sub-state.json` | The issue coordinator's resume point and saved worker identities. |
| `.run-with-it/issues/<n>/workers/` | Plans, reviews, reports, state, and logs for individual attempts. |
| `.run-with-it/worktrees/` | Separate workspaces for issue implementation and integration. |
| `.pair-colleague/runs/` | Saved discussion rounds, coordinator decisions, and final decision documents. |

Restart with the same pool configuration or pair run directory so existing attempts can be reconciled. Do not reset running issues to pending just because the session ended.

Failed or interrupted runs retain state and worktrees. Before discarding a run, use the runtime's stop operation to confirm shutdown. Destructive cleanup needs authorization, and user-modified files are preserved. Exact cleanup rules live in [run-with-it](skills/run-with-it/SKILL.md).

</details>

<details>
<summary><strong>Skipping unaffected checks</strong></summary>

By default every implementation and every review-fix (modify) round runs every required check. To skip checks a change cannot affect, such as a frontend build for a backend-only change, commit `.ai-skills-check-scopes.json` to the repository:

```json
{
  "schema_version": 1,
  "scopes": [
    {"name": "frontend", "check_prefixes": ["cd src/frontend && "], "paths": ["src/frontend/**"]}
  ]
}
```

A required check whose text starts with one of a scope's `check_prefixes` is declared to depend only on files matching that scope's `paths` globs (`*`, `?` and `**`). When the change touches no such file, the worker may record the check as skipped. A modify round is measured from the reviewed commit; an implementation is measured over its whole diff from the issue base. Only list paths a check truly depends on: if a frontend test calls the real backend, or both sides share contract files, include those paths too.

The rules are deliberately strict:

- The map is read from the issue's base commit, so a worker cannot change it to skip its own checks. A commit that edits the map skips nothing.
- The dispatcher recomputes the allowed skips from Git commits and rejects any other skip.
- A missing or invalid map skips nothing. Skips are only accepted through the dispatcher's `result_capture` contract.
- A coordinator can list checks in `result_capture.force_checks`; those are never skipped, which suits acceptance issues that must run cross-project suites whatever they touch.
- There is no separate pre-merge full-suite rerun after approval beyond the merge gate: safety holds by induction from a passing shared branch plus each change that touched a scope's declared paths, so include every shared contract or cross-layer dependency in each dependent scope's `paths`.

Workers query the allowed skips with `ai-skills artifact check-scope` (`--working-tree` to preview before committing, and `--to HEAD` to confirm after committing).

</details>

## Technical reference

Expand the part you need. The [skill instructions](skills/) and maintained runtime code define exact behavior.

<a id="model-routing-configuration"></a>

### Model selection and configuration

Issues are scored for difficulty. The router uses the difficulty, worker role, eligible models, availability, and configured usage targets to choose an agent/model pair. Planning moves up two difficulty levels and review one, capped at the highest.

Model policy lives in [`assets/agent-registry.json`](assets/agent-registry.json). CLI launch settings live in [`assets/agent-definitions.json`](assets/agent-definitions.json). The issue coordinator's model and the worker models it routes are independent choices.

<details>
<summary><strong>Common execution settings</strong></summary>

| Setting | What it changes |
| --- | --- |
| `PARALLEL_JOBS` | Maximum active issues; default 4. Dependencies and ownership conflicts can reduce actual concurrency. |
| `ISSUE_LABEL` / `ISSUE_LIMIT` | Intake label and maximum issue count; defaults `ready-for-agent` and 1000. |
| `SUB_COORD_AGENT` / `SUB_COORD_MODEL` | Issue coordinator selection, separate from worker routing. |
| `FORCED_AGENT` / `FORCED_MODEL` | Explicit worker overrides, subject to compatibility and availability checks. |
| `AGENT_REGISTRY_FILE` | A custom model and routing registry. |

For the full list, see [run-with-it](skills/run-with-it/SKILL.md).

</details>

<details>
<summary><strong>Model catalog, eligibility, effort, and usage targets</strong></summary>

For model and routing updates, edit [`assets/agent-registry.json`](assets/agent-registry.json).
CLI commands, permissions, prompt transports, and agent aliases live separately in
[`assets/agent-definitions.json`](assets/agent-definitions.json). Its `defaults`
are shared by all agents; an agent's own values override them. Model support is
derived from the registry, so there is no second `known_models` list to maintain.

The bundled Claude lineup is limited to Opus 5.5 (`claude-opus-5-5`), Fable 5.2
(`claude-fable-5-2`), Sonnet 5.5 (`claude-sonnet-5-5`), and Haiku 5.5
(`claude-haiku-5-5`), using the IDs in [Anthropic's model documentation](https://platform.claude.com/docs/en/models/overview).
They run through the direct Claude CLI, whose default is Sonnet 5.5.

Codex supports only GPT-6.2 Sol (`gpt-6.2-sol`, the default), GPT-6.2 Astra
(`gpt-6.2-astra`), and GPT-6.1 Terra (`gpt-6.1-terra`),
using the IDs in [OpenAI's model documentation](https://learn.chatgpt.com/docs/models#recommended-models).
Terra handles simple through medium work and scoring, Sol harder work, and
Astra the highest work tier. Older model entries retained for other agents do
not enable those models on Codex.

Each `model_catalog` entry groups a model's settings together:

```json
"gpt-6.2-sol": {
  "provider": "openai",
  "ability": "frontier",
  "complexity_weight": 7,
  "context_window": 1050000,
  "reasoning_effort": "high",
  "agents": ["codex"],
  "work_bands": ["medium-hard", "complex", "extreme"],
  "effort_by_band": {"medium-hard": "high", "complex": "high", "extreme": "high"}
}
```

This is an example of the main fields; the actual Sol entry also retains its
complexity-scoring restrictions and required-pool settings.

| Field | Purpose |
| --- | --- |
| Model entry key | Exact CLI model ID; it is passed unchanged to the agent. |
| `agents` | CLIs that support this ID. An empty list retains metadata without enabling execution. |
| `work_bands` | Automatic eligibility for implementation, modification, review, planning, and recovery, using the effective task band. Omit to keep it out of explicit worker band lists. |
| `complexity_weight` | Capability ranking used by scoring and as a selection tie breaker. |
| `context_window` | Context size used as a selection tie breaker. |
| `ability` | Descriptive capability label included in route decisions. |
| `reasoning_effort` | Default effort for direct runs and routes without a band-specific effort. |
| `effort_by_band` | Effort overrides at each effective task band. |
| `complexity_bands` | Optional exact bands for the worker that **scores** task complexity, separate from the workers doing the task. Otherwise scoring uses the existing weight/minimum-band rules. |
| `min_band` | Minimum scoring band when `complexity_bands` is absent; it does not override explicit `work_bands`. |
| `exclude_from_complexity` | Prevents normal selection as the complexity-scoring worker. |
| `explicit_only` | Excludes the model from complexity-scoring pools. Automatic non-scoring work is governed by `work_bands`. |
| `required_bands` | Adds the model to complexity-scoring candidate pools at these bands, subject to existing restrictions; selection is still balanced. |
| `alias_of` | Reuses another model's metadata for a different CLI ID. Declare its own `agents`, `work_bands`, and `required_bands`; these memberships are not inherited. |

Direct Claude and Codex runs apply one effort policy by canonical harness
(aliases such as `codex-cli` and `claude-code` resolve first) and the run's
actual role. Task difficulty and model provider never change it. `ai-skills route`
returns this effective effort for the selected role, so route output and the
executed argv agree. Configured `effort_by_band` values are defaults, not explicit
requests: automatic planning returns the planning default regardless of them, and
non-planning routes return the configured value after the cap below.

| Harness | Non-planning role | `plan` role |
| --- | --- | --- |
| Codex | Every recognized effort becomes `high` | Every recognized effort becomes `xhigh` |
| Claude | `low`/`medium`/`high` kept; `xhigh`, `max`, `maximum` become `high`; unset becomes `high` | `low`/`medium`/`high`/`xhigh` kept; `max`, `maximum` become `xhigh`; unset becomes `xhigh` |

Accepted legacy tokens are `low`, `medium`, `high`, `xhigh`, `max`, and
`maximum`; any other value fails before launch. Neither `max` nor `maximum` is
sent to Claude or Codex. When normalization changes an explicit request, the
effective value is used in argv and dry-run output, and the original is kept as
`requested_effort`. AGY and other harnesses are unchanged.

Pair-colleague starts with `--purpose general` by default; only `general` and
`plan` are accepted. General runs use the same non-planning policy after
resolving harness aliases. Their saved configuration, colleague prompts, and
provider arguments use effective effort; adjusted explicit requests remain in
`requested_effort` and appear in the startup report and final dossier record.

Opt into planning for both colleagues with `--purpose plan`. Codex uses `xhigh`
for every recognized request. Claude keeps explicit `low`/`medium`/`high`/`xhigh`
and maps `max`/`maximum` to `xhigh`; explicit lower Claude planning requests remain lower.
Purpose is recorded once in `config.json` and reused for rounds, retries, and
resume. Neither task wording nor inherited planning variables change it.
Pair runs still require explicit harness, model, and effort for both colleagues:

```sh
ai-skills pair start task.md --purpose plan --agent-1-harness codex --agent-1-model gpt-6.1-terra --agent-1-effort high --agent-2-harness claude --agent-2-model claude-sonnet-5-5 --agent-2-effort medium
```

This uses Codex `xhigh` and Claude `medium`.

Standalone planning requires an explicit role, for example:

```sh
ai-skills agent run --agent codex --role plan --context-file context.md --unattended --dry-run
```

This previews Codex effort `xhigh`; omitting `--role plan` uses `high` even
if `RUN_WITH_IT_ROLE=plan` is inherited or the prompt asks for a plan. An
explicit non-planning role takes precedence over the inherited role. Other
inherited worker roles retain their existing artifact behavior. Structured API
and dispatcher configurations can still explicitly set the `plan` role.

Set effort through `--effort` or `MODEL_EFFORT` for standalone runs, the
dispatcher effort option or config, and pair `--agent-N-effort` options. The
role-aware policy normalizes the requested effort before invocation. Raw Claude
`--effort` and inline `--settings` containing `effortLevel` or
`env.CLAUDE_CODE_EFFORT_LEVEL`, and Codex `-c`/`--config` overrides of
`model_reasoning_effort`, are rejected as duplicates, even when values match.
Other extra arguments and settings file paths are passed unchanged.

To add a model, add one entry with its supported agents and desired bands. To
change effort, edit that entry's `effort_by_band`. To change usage percentages,
edit `model_routing.usage_distribution`:

- `default_target_percent` sets the global usage target.
- `non_complexity_band_target_percent` sets worker targets by effective band.
  `default` covers bands without an override.
- `role_band_target_percent.complexity` sets scoring-worker targets with the same
  default/override convention.
- `role_agent_preference.default` sets the tie-breaking order; individual roles
  can override it.
- `role_target_percent` retains legacy role summaries in route output and the
  scoring fallback policy. Worker selection uses the **band** targets above.
- `harness_default_share_percent` sets the default split offered when a new
  `run-with-it` run asks which installed harnesses to use (it falls back to
  `default_target_percent`). A run's saved split replaces these targets for
  that run; see [Use the subscriptions you already have](#harness-shares).

The installed AGY catalog lists 21 exact IDs, including 14 Gemini 4 variants.
All 21 IDs are registered for AGY only.

| Family | Explicit model IDs |
| --- | --- |
| Gemini 4 Argon | `gemini-4-argon-low`, `gemini-4-argon-medium`, `gemini-4-argon-high` |
| Gemini 4 Neon | `gemini-4-neon-low`, `gemini-4-neon-medium`, `gemini-4-neon-high`, `gemini-4-neon-xhigh` |
| Gemini 4 Hydrogen | `gemini-4-hydrogen-low`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-high`, `gemini-4-hydrogen-xhigh` |
| Gemini 4 Carbon | `gemini-4-carbon-low`, `gemini-4-carbon-medium`, `gemini-4-carbon-high` |
| Claude Opus 5.5 through AGY | `claude-opus-5-5-low`, `claude-opus-5-5-medium`, `claude-opus-5-5-high` |
| Claude Sonnet 5.5 through AGY | `claude-sonnet-5-5-low`, `claude-sonnet-5-5-medium`, `claude-sonnet-5-5-high` |
| GPT-OSS | `gpt-oss-120b-medium` |

Automatic non-scoring AGY work follows the approved band matrix. Only Neon Medium
(`gemini-4-neon-medium`) serves `quite-easy` and `easy`, Neon High
(`gemini-4-neon-high`) serves `medium`, `medium-hard`, and `complex` (fallback),
Neon XHigh (`gemini-4-neon-xhigh`) is preferred at `complex` when available
(falling back to Neon High), and Carbon High (`gemini-4-carbon-high`) serves
`extreme`. Hydrogen High (`gemini-4-hydrogen-high`) is the sole
AGY complexity-scoring model and is eligible at all six scoring bands. AGY
models outside Hydrogen High carry `explicit_only`. The Gemini 4 work models
above also carry `work_bands`. The 14 Gemini 4 IDs declare no context limit. Select
Carbon by exact ID with an entitled account. Listing the model or selecting a
route performs no authenticated inference or entitlement check. A direct AGY run
without an explicit model uses `gemini-4-neon-high`.

| Effective worker band | Codex | Claude | AGY |
| --- | ---: | ---: | ---: |
| `quite-easy`, `easy` | 33% | 33% | 33% |
| `medium`, `medium-hard` | 35% | 25% | 40% |
| `complex`, `extreme` | 38% | 24% | 38% |

Complexity scoring (`schema_version: 2`) uses 7 dimensions (`7–35`, mapped in
`model_routing.score_to_weight`: `7–9` `quite-easy`, `10–14` `easy`, `15–19`
`medium`, `20–23` `medium-hard`, `24–28` `complex`, `29–35` `extreme`, with
peak floors `4 → medium` and `5 → complex`). Passing `--complexity-score` /
`COMPLEXITY_SCORE` uses this `7–35` scale (scores above `35` clamp to
`extreme`); resumed legacy v1 (`9–45`) artifacts remain readable and route
from their persisted `level`.

During automatic selection, a 0% AGY route is a fallback when eligible
positive-target candidates are exhausted. Explicit agent or model overrides still
observe compatibility and availability checks. A sticky reviewer preference can
retain an eligible model across cycles. Review raises the effective band by one
and planning by two, capped at the highest. Usage counts against AGY for every
model selected through that harness.

List the installed catalog and preview the `complex` fallback with only AGY
available. The route preview uses an empty ledger if the path is absent.

```text
python -m ai_skills agent models agy
python -m ai_skills route --role impl --complexity-level complex --detected-agents agy --ledger-file preview-ledger.json
```

Managed planning and pair read-only eligibility for `general` and `plan`
depend on a verified AGY profile for the selected invocation. The profile must
enforce source and Git protection and bind trusted output capture. The stock
runtime refuses these AGY routes without a verified profile, including forced
planning and pair runs with `PAIR_COLLEAGUE_ALLOW_UNVERIFIED_SAFE=1`. Use an
eligible harness for these roles. CLI flags and registry permission tokens
alone provide no enforcement evidence.

`selection_strategy: "usage-share-debt"` describes the existing deterministic
algorithm. The router ranks eligible agent/model pairs by global and role usage
deficits and projected share error, then agent preference, distance from the target
weight, context size, and stable model/agent IDs. An eligible sticky reviewer
preference can retain the previous model. It does not randomly choose a pool or
compare prices. The strategy is fixed in Python; unsupported strategy names are
rejected in version 2 registries.

Validate edits with `python -m ai_skills doctor --json`. For a custom version 2
registry, keep its referenced definitions JSON beside it and set
`AGENT_REGISTRY_FILE` to the registry path. In a pinned run, `ai-skills route`
refuses any other registry that differs from the pinned runtime's. Existing
self-contained version 1 registries remain supported. Python consumers should call
`ai_skills.registry.load_registry(path)` to expand defaults, aliases, and model
memberships into the runner/router's self-contained version 1 data structure.
The expanded result can also be saved as a standalone registry override.

</details>

<a id="runtime-commands"></a>

### Runtime operations

<details>
<summary><strong>CLI commands, pool configuration, watching, and stopping</strong></summary>

| Command | Responsibility |
| --- | --- |
| `agent run`, `agent list`, `agent models` | Provider invocation, detection, and model discovery. |
| `worker dispatch`, `worker inspect`, `worker emit` | Durable worker execution, inspection, and structured status events. |
| `run pool`, `run watch`, `run inspect`, `run stop` | Dependency scheduling, event observation, worker inspection, and owned process shutdown. |
| `state` | Transactional main-state operations. |
| `issue` | Sub-Coordinator state (`sub-state.json`), worker configs, failure classification, review gating, loop transitions, resume plans, and compact reports. |
| `route` | Registry-driven model selection and budget policy. |
| `harness detect`, `harness plan`, `harness show` | Detect installed coding CLIs and save or show a run's usage split. |
| `artifact` | Validate and recover role-specific artifacts against Git evidence. |
| `git prepare-issue`, `git merge-issue`, `git preserve-worktree` | Prepare resumable issue worktrees, verify disposable integration worktrees, and preserve binary diffs/untracked files before recovery. |
| `github update` | Apply authorized issue progress updates through `gh`. |
| `report pr` | Render the final PR description from persisted results. |
| `pair` | Start, continue, inspect, and finalize a paired discussion. |

Use `python -m ai_skills COMMAND --help` for exact arguments. There is no shell selection or PowerShell parameter variant.

Workers accept JSON configuration through `worker dispatch --config PATH`. Pools accept a versioned configuration through `run pool --config PATH`; pool configuration records use `schema_version: 1`. JSON booleans must be `true` or `false`, rather than strings such as `"false"`.

The [run-with-it skill](skills/run-with-it/SKILL.md) creates the main state and issue context files before launching the pool. After that preparation, a minimal `.run-with-it/pool.json` is:

```json
{
  "schema_version": 1,
  "state_file": "/absolute/run/.run-with-it/main-state.json",
  "run_root": "/absolute/run",
  "parallel_jobs": 4,
  "sub_coord_agent": "codex",
  "sub_coord_model": "gpt-6.2-sol",
  "detach": true
}
```

Replace the paths with absolute paths for your system, including a drive letter on Windows, and choose an installed, authenticated coordinator provider/model. Windows paths in JSON can use forward slashes, such as `C:/work/project`. Keep generated configuration under the ignored `.run-with-it/` directory. Run the following commands from the run root. With `detach: true`, launch returns after startup so the same terminal can watch; the default is foreground execution.

`sub_coord_agent` and `sub_coord_model` select the pool's coordinators.
`forced_agent` and `forced_model` independently constrain child worker
routing when set.

```text
python -m ai_skills run pool --config .run-with-it/pool.json --validate-only
python -m ai_skills run pool --config .run-with-it/pool.json
python -m ai_skills run watch --events-log .run-with-it/status/events.log --pool-state-file .run-with-it/main/pool.state.json --wait-seconds 30
python -m ai_skills state status-board --state-file .run-with-it/main-state.json
```

Validation checks the prepared configuration/state without launching issue workers. It can write runtime state and the engine pin; use it in the intended run directory.

| Watch result | Next action |
| --- | --- |
| `running` (exit 0) | Watch again. The window ended or buffered events remain to be delivered. |
| `pool-empty` (exit 0) | Read the main state and status board for completed work, blockers, or unreachable dependencies. |
| `pool-dead` (exit 3) | Inspect the persisted state and re-enter with the same pool config for ownership reconciliation. Unknown ownership can still block admission. |

Repeat watch calls until `pool-empty` so final buffered events are included. Completion belongs to the current pool identity: restarting a drained pool with requeued work does not reuse the previous pool's terminal cursor state.

To stop a run when authorized:

```text
python -m ai_skills run stop --run-root . --term-wait-seconds 1
```

The stop command first requests that pool admission halt, then verifies and stops owned processes. Pool scheduling sleeps check stop requests at intervals of at most one second. `STOP|state=dead` (exit 0) confirms shutdown; `STOP|state=unknown` (exit 3) requires preserving state and investigating ownership or surviving processes before cleanup. The termination grace period does not bound the whole shutdown operation.

`git merge-issue` accepts `--verification-file` containing a JSON list of argument lists, for example `[["python", "-m", "pytest", "-q"]]`. Commands run without a shell. Supply the project's actual verification commands; the default Git whitespace check alone does not establish project correctness. Pushing requires explicit `--push`.

A target repository can also commit a merge gate at `.maestro/merge-gate.json`. `merge-issue` runs it after the coordinator's commands on every issue merge, so a narrowly verified issue cannot merge a cross-cutting regression (for example missing translations) that then fails the baseline for every later issue. The gate is read from the shared branch tip before the merge, so an issue branch cannot weaken its own gate. It runs in a fresh disposable worktree, so list setup steps (dependency installs) first:

```json
{
  "schema_version": 1,
  "commands": [
    {"name": "frontend deps", "argv": ["bun", "install", "--frozen-lockfile"], "cwd": "src/frontend", "when_changed": ["src/frontend/*"]},
    {"name": "i18n coverage", "argv": ["bun", "run", "test", "--run", "src/app/core/i18n"], "cwd": "src/frontend",
     "timeout_seconds": 900, "when_changed": ["src/frontend/*"]}
  ]
}
```

`cwd` is relative to the repository root, `timeout_seconds` defaults to 1800 (maximum 14400), and `when_changed` globs (matched against the merge's changed paths) skip a check when nothing relevant changed. Checks declared here run once per issue at merge, so the Sub-Coordinator leaves them out of the per-attempt required checks unless the issue's acceptance criteria name them; this is the place for slow cross-project suites that would otherwise run on every implementation and review-fix round. A missing file means no gate; an invalid file fails the merge with `reason=invalid-merge-gate`, and a failing check returns `reason=merge-gate-failed` with `failed_gate`.

Provider selection follows explicit configuration, environment overrides, then registry defaults. `SUB_COORD_AGENT`/`SUB_COORD_MODEL` select coordinator execution; `FORCED_AGENT`/`FORCED_MODEL` constrain worker routing independently. Deprecated ambient `AGENT`/`MODEL` aliases remain available for direct agent execution, while dispatchers clear them before launching providers. Credentials are inherited at execution time and are not serialized into runtime records.

</details>

<details>
<summary><strong>Provider prompt transport and AGY compatibility</strong></summary>

Maintained providers receive full prompts through stdin, avoiding operating-system command-line length limits. CLI text input and output use UTF-8 on every platform. AGY receives the selected model ID unchanged through `--model`, including partner-model IDs and their effort suffixes. AGY requires a current CLI advertising `--model`, `--input-format`, and `--output-format`; the runtime checks all three before launching inference and reports the missing capability with upgrade guidance. Additional AGY arguments cannot contain `--model`, `--model=...`, or `-m` because they could override the maintained model selection. Its [documented streaming protocol](https://antigravity.google/docs/cli/headless/#stream-prompts-from-stdin) is decoded back into the normal response text while retaining raw output for recovery. Custom registries retain argv input by default; set `invocation.prompt_transport` to `stdin` for a provider that supports plain stdin.

</details>

<details>
<summary id="managed-attempt-reporting"><strong>Managed attempt reporting and validated outcomes</strong></summary>

Dispatcher-managed workers receive one packaged `artifact-protocol.md` appended to their role prompt with authoritative run/attempt IDs and named absolute output paths. Every terminal attempt publishes a report at its usual primary result path: verified success uses the existing role schema; failed, blocked, or orderly interrupted work uses `schema_version=1`, `artifact_kind="role_failure"`, exact `run_id`, `attempt_id`, `issue`, `role`, terminal `status`, and nonempty `reason` and `summary`. Optional verification/evidence records describe actual commands and errors. Failure publication needs no commit, review instructions, or plan Markdown; it must never claim passing verification. Use the existing `ai-skills artifact write-json` command for both paths. A failed test is a reason to publish a failure report, not to omit it. Success still requires the existing commit/Git proof or verified no-op, passing required verification, and role companions.

Before any wrapper or provider launch, the dispatcher persists the exclusive attempt claim, configuration, and pending outcome; a storage failure prevents launch. Timeout/interruption intent is durably recorded before signaling the owned tree. The provider return code describes only its process. After proving owned-tree shutdown and durable exit status, the dispatcher validates the artifact and publishes the runtime-owned `<state_file>.outcome.json`, terminal state, then DONE, in that order. The versioned outcome binds identity and paths and records pending/success/failed/blocked/interrupted, both provider and worker return codes, timestamps, reason, failure class, and optional `issue_outcome`. Workers never write this sidecar or managed DONE. Standalone `agent run` and paired discussions retain their existing process-facing API and collection behavior.

A Sub-Coordinator's valid `blocked`, `failed-review`, `merge_failed`, or `failed-merge` report is a successful **report handoff**: dispatcher completed/0, sidecar success with separate `issue_outcome`, and DONE scope `role-handoff`. The pool consumes that bound validated outcome and applies issue policy: only completed issues satisfy dependencies; merge failures enter existing merge recovery. A typed role failure means the report handoff failed and follows bounded recovery. Availability failures keep their separate route-exclusion policy. Raw process success, chat, log messages, and premature DONE cannot advance a phase. Rejected provider bytes stay at their attempt-bound primary path while the attempt is current. For rejected handoffs, pool-generated blocked policy reports use `<state_file>.policy-report.json`; issue state, summaries and GitHub updates may refer to that separate report without changing the worker artifact/outcome binding. A replacement intent is persisted before shared prior outputs are quarantined for retry.

Unknown process ownership or missing exit evidence leaves the attempt nonterminal and prohibits duplicate launch. Adoption rechecks identity, report evidence and the outcome journal after proven shutdown, then repairs interrupted publication without relaunching. The outcome/state/DONE writes are ordered, not a transaction: a crash can leave later files missing, and storage failure may prevent even a terminal outcome from being recorded. Claims remain for reconciliation; corrupt/conflicting journals fail closed. Abrupt process termination may prevent the provider from publishing a failure report, so the runtime records the evidence it can prove rather than fabricating successful work.

</details>

<details>
<summary id="recovery-and-upgrades"><strong>Runtime versions, process ownership, and recovery details</strong></summary>

A pool records its Python engine and interpreter in `.run-with-it/engine.json`.
Pair runs pin their engine in `config.json`. Commands select the pinned
interpreter before parsing version-specific arguments. An installed update
changes the default for new runs. Saved runs keep their pinned interpreter and
its bundled registry and prompts. A saved launch intent reuses its recorded
run and attempt IDs, worker configuration, and explicit execution limits.
Resume with the saved pool configuration to reuse its recovery-wait setting.
Missing or incompatible pinned runtimes fail explicitly.

Only a JSON object explicitly containing `engine_runtime` is treated as a pair runtime pin. Other valid project `config.json` values do not select a pair runtime; malformed JSON or an invalid explicit pin still reports an error.

Finish or stop legacy runs before migrating. Active legacy state is refused rather than adopted into an incompatible engine. The Python runtime preserves existing state schema contracts and supports guarded imports of quiescent pair runs. Historical design documents describe earlier implementations; executable instructions in `skills/` and this README describe the current runtime.

New pools default to `timeout_seconds=0` and `hard_limit_seconds=0` for
Sub-Coordinator and Merge Recovery Coordinator attempts. Set either limit to a
positive number of seconds to opt in to an execution deadline. The separate
`max_worker_wait_seconds` setting defaults to zero, which disables recovery
wait expiry notices. A positive value reports expiry after a Sub-Coordinator
exits. Live or uncertain child ownership keeps the issue slot held even after
expiry. Replacement requires confirmed release of every listed child.

Ordinary child workers have a 7,200-second hard limit by default. The
dispatcher measures provider stdout and stderr silence separately from wrapper
heartbeats. By default it reports `quiet` after 900 seconds and `stalled` with
`stall_reason=alive-but-silent` after 1,200 seconds. These diagnostics leave
the worker running. New output returns its status to `running`. Preserved
work without passing verification enters artifact recovery.

Restart with the same pool configuration or pair run directory to reconcile existing attempts. Live or uncertain ownership prevents a replacement launch, including when provider startup metadata is still being published. Detached worker startup allows for capability checks and the ownership handshake in addition to its configured bootstrap interval. Preserve run state, process records, logs, and worktrees until recovery or confirmed shutdown is complete.

State updates use atomic replacement and ownership-aware directory locks. Process records include creation identity, allowing a restarted controller to distinguish owned workers from recycled PIDs. On POSIX the runtime owns a process session; deliberately detached descendants that create a new session can escape that boundary. On Windows, suspended launch into a kill-on-close Job Object prevents the normal child-launch race. Consoleless Windows shutdown terminates the owned job. Use a local filesystem supporting atomic creation and rename for runtime state.

</details>

## Repository map

| Where | What belongs there |
| --- | --- |
| [`skills/`](skills/) | The seven skill guides: scope, workflow, boundaries, and outputs. |
| [`src/ai_skills/`](src/ai_skills/) | Python installation, scheduling, dispatch, routing, state, result validation, Git integration, and paired discussions. |
| [`assets/`](assets/) | Worker prompts, coordinator rules, agent definitions, model policy, and the shared result-reporting protocol. |
| [`tests/`](tests/) | Unit, integration, contract, and packaging checks using fixture providers and temporary repositories. |
| [`GUIDE.md`](GUIDE.md) | Illustrated, plain-language guide to the workflow, roles, routing, and recovery. |
| [`.github/images/`](.github/images/) | Diagrams used by the README and guide. |
| [`pyproject.toml`](pyproject.toml) | Dependencies, the CLI entry point, and packaged resources. |
| [`.github/workflows/test.yml`](.github/workflows/test.yml) | Native test matrix for Windows, macOS, and Linux with Python 3.12 and 3.15. |

The maintained runtime is Python on all three operating systems. Earlier Bash and PowerShell launch recipes are historical. Generated logs, run state, and virtual environments are not maintained source.

## Development

<details>
<summary><strong>Run tests and build the package</strong></summary>

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m build
```

CI runs the native Python suite on Windows, macOS, and Linux with Python 3.12 and 3.15. Tests use fixture providers and temporary repositories, including process recovery, scheduling, artifact policy, installation, and wheel resources. Provider credentials and paid requests are unnecessary for the suite. Live provider authentication and interactive registration remain environment-specific checks.

</details>

## Credits

The following skills contain closely matching material adapted from upstream sources. Each skill's Credits section links the compared version and identifies Maestro-AI's additions.

| Maestro-AI skill | Upstream source |
| --- | --- |
| [`break-req`](skills/break-req/SKILL.md#credits) | Matt Pocock's `grill-me` in [mattpocock/skills](https://github.com/mattpocock/skills). |
| [`create-git-issue`](skills/create-git-issue/SKILL.md#credits) | Matt Pocock's `to-prd`, `to-issues`, and `triage` in [mattpocock/skills](https://github.com/mattpocock/skills). |
| [`tdd-implementation`](skills/tdd-implementation/SKILL.md#credits) | Matt Pocock's `tdd` in [mattpocock/skills](https://github.com/mattpocock/skills). |
| [`save-tokens`](skills/save-tokens/SKILL.md#credits) | Julius Brussee's `caveman` in [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman). |

## License

See [LICENSE](LICENSE) for the repository's AGPL-3.0 license. Upstream credit and source links are recorded in the adapted skill files.
