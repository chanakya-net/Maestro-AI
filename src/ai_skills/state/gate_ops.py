"""Resumable blocks for required checks that already fail without the issue's change.

A sub-coordinator reports `pre-existing-gate-failure` when a required check
fails on the issue head and the same failing units also fail on the issue's
base commit. The issue did not cause that failure, but an ordinary `blocked`
is terminal: only `completed` satisfies a dependency, so the whole downstream
cone is stranded and the pool drains while sound work sits unmerged.

This module turns that block into one the runtime can act on. It keeps the
preserved candidate and the coordinator's resume state, and then either waits
for the issue that owns the failing units, or re-dispatches the coordinator
once with permission to repair the named test files, or leaves the issue
blocked with a one-command resume.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from ai_skills.state.concurrency import utc_stamp
from ai_skills.state.io import issue_dir_for_report, issue_entry, load_json, save_json, state_transaction, unique

GATE_BLOCK_REASON = "pre-existing-gate-failure"
DEFAULT_GATE_REPAIR_ATTEMPTS = 1
GATE_RESUME_MODES = ("wait-owner", "repair", "manual")
_UNFINISHED_OWNER_STATUSES = {"pending", "waiting", "in_progress", "merge_recovery"}


def gate_block_from_report(report: dict[str, Any]) -> dict[str, Any] | None:
    """Return the report's gate evidence only when it is complete enough to act on."""
    from ai_skills.artifacts.validators import gate_failure_reason

    reasons = report.get("blocking_reasons")
    if report.get("outcome") != "blocked" or not isinstance(reasons, list) or GATE_BLOCK_REASON not in reasons:
        return None
    if gate_failure_reason(report):
        return None
    return dict(report["gate_failure"])


def gate_repair_budget(state: dict[str, Any]) -> int:
    value = state.get("execution_plan", {}).get("gate_repair_attempts", DEFAULT_GATE_REPAIR_ATTEMPTS)
    return value if type(value) is int and value >= 0 else DEFAULT_GATE_REPAIR_ATTEMPTS


def _depends_on(registry: dict[str, Any], issue: str, target: str) -> bool:
    """True when `issue` reaches `target` through its dependency edges."""
    seen: set[str] = set()
    stack = [str(issue)]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        entry = registry.get(current, {})
        for dep in (entry.get("deps", []) or []) if isinstance(entry, dict) else []:
            if str(dep) == str(target):
                return True
            stack.append(str(dep))
    return False


def unfinished_gate_owners(state: dict[str, Any], issue: str, gate: dict[str, Any]) -> list[int]:
    """Owning issues in this run that can still land a fix for the failing units.

    An owner that is terminal cannot help, and one that already waits on this
    issue would deadlock both, so neither is worth waiting for."""
    registry = state.get("issue_registry", {})
    owners: list[int] = []
    for owner in gate.get("owning_issues", []) or []:
        key = str(owner)
        entry = registry.get(key)
        if key == str(issue) or not isinstance(entry, dict):
            continue
        if str(entry.get("status") or "") not in _UNFINISHED_OWNER_STATUSES:
            continue
        if _depends_on(registry, key, str(issue)):
            continue
        owners.append(int(owner))
    return sorted(set(owners))


def _write_resume_context(entry: dict[str, Any], issue_dir: str, block: dict[str, Any], mode: str, attempt: int) -> str:
    original = block.get("original_context_file") or ""
    original_text = ""
    if original and os.path.isfile(str(original)):
        original_text = Path(str(original)).read_text(encoding="utf-8")
    context_file = Path(issue_dir) / f"gate-resume-{attempt}-context.md"
    context_file.parent.mkdir(parents=True, exist_ok=True)
    baseline = block.get("baseline", {}) if isinstance(block.get("baseline"), dict) else {}
    lines = [
        f"GATE_RESUME_MODE={mode}",
        f"GATE_RESUME_ATTEMPT={attempt}",
        f"GATE_COMMAND={block.get('command', '')}",
        f"GATE_CANDIDATE_SHA={block.get('candidate_sha', '')}",
        f"GATE_BASELINE_SHA={baseline.get('sha', '')}",
        f"GATE_FAILING_UNITS={json.dumps(block.get('failing_units', []))}",
        f"GATE_REPAIR_FILES={json.dumps(block.get('unit_files', []))}",
        f"GATE_OWNING_ISSUES={json.dumps(block.get('owning_issues', []))}",
        f"SUB_COORD_STATE_FILE={Path(issue_dir) / 'sub-state.json'}",
        f"SUB_COORD_ORIGINAL_CONTEXT_FILE={original}",
        "",
        "Gate resume instructions:",
        "This issue was blocked because a required check already fails without its change.",
        "Follow Gate Resume Mode in the Sub-Coordinator prompt. Do not restart from scratch.",
        "The preserved candidate commit and every finished phase stay valid; never rerun them.",
        "",
        "Original sub-coordinator context follows:",
    ]
    text = "\n".join(lines) + "\n" + original_text
    if original_text and not original_text.endswith("\n"):
        text += "\n"
    context_file.write_text(text, encoding="utf-8")
    return str(context_file)


def resume_gate_block(state: dict[str, Any], issue: str, mode: str, *, owners: list[int] | None = None) -> dict[str, Any]:
    """Return a gate-blocked issue to `pending` so the pool re-dispatches its coordinator.

    Unlike `requeue`, nothing is archived here: `sub-state.json` and the worker
    artifacts are the resume state, and the pool quarantines the stale terminal
    markers itself at dispatch."""
    if mode not in GATE_RESUME_MODES:
        raise ValueError(f"unsupported gate resume mode: {mode}")
    entry = issue_entry(state, issue)
    block = entry.get("gate_block")
    if not isinstance(block, dict):
        raise ValueError(f"issue {issue} has no recorded gate block")
    issue_dir = entry.get("issue_dir", "") or issue_dir_for_report(state, issue, entry.get("report_file", ""))
    if not issue_dir:
        raise ValueError(f"issue {issue} has no issue directory to resume from")
    timestamp = utc_stamp()
    resumes = block.setdefault("resumes", [])
    attempt = len(resumes) + 1
    if not block.get("original_context_file"):
        block["original_context_file"] = (entry.get("sub_coord_original_context_file")
            or entry.get("context_file") or entry.get("sub_coord_context_file") or "")
    context_file = _write_resume_context(entry, str(issue_dir), block, mode, attempt)
    if mode == "wait-owner":
        added = [owner for owner in owners or [] if owner not in [int(dep) for dep in entry.get("deps", []) or []]]
        entry["deps"] = list(entry.get("deps", []) or []) + added
        block["owner_waits"] = int(block.get("owner_waits", 0)) + 1
        block["added_deps"] = unique(list(block.get("added_deps", [])) + added)
    elif mode == "repair":
        block["repair_attempts"] = int(block.get("repair_attempts", 0)) + 1
    resumes.append({"at": timestamp, "mode": mode, "context_file": context_file})
    block["last_action"] = mode
    # A crash recovery wraps this file, so the gate instructions survive it.
    entry["context_file"] = context_file
    entry["sub_coord_original_context_file"] = context_file
    entry["status"] = "pending"
    entry["blocking_reasons"] = [reason for reason in entry.get("blocking_reasons", []) if reason != GATE_BLOCK_REASON]
    entry["sub_coord_recovery_attempts"] = 0
    entry["sub_coord_compaction_handoffs"] = 0
    state["active_pool_issues"] = [value for value in state.get("active_pool_issues", []) if str(value) != str(issue)]
    repair = {"at": timestamp, "kind": f"gate-resume-{mode}-issue-{issue}", "issue": int(issue) if str(issue).isdigit() else str(issue),
        "context_file": context_file}
    state.setdefault("auto_repairs", []).append(repair)
    return repair


def record_gate_block(state: dict[str, Any], issue: str, gate: dict[str, Any], report_file: str) -> str:
    """Record the evidence and decide the next move: `wait-owner`, `repair`, or `blocked`."""
    entry = issue_entry(state, issue)
    previous = entry.get("gate_block") if isinstance(entry.get("gate_block"), dict) else {}
    block = {**gate, "report_file": report_file, "recorded_at": utc_stamp()}
    for key in ("resumes", "repair_attempts", "owner_waits", "added_deps", "original_context_file"):
        if key in previous:
            block[key] = previous[key]
    entry["gate_block"] = block
    owners = unfinished_gate_owners(state, issue, gate)
    if owners and int(block.get("owner_waits", 0)) < 1:
        resume_gate_block(state, issue, "wait-owner", owners=owners)
        return "wait-owner"
    if block.get("unit_files") and int(block.get("repair_attempts", 0)) < gate_repair_budget(state):
        resume_gate_block(state, issue, "repair")
        return "repair"
    block["last_action"] = "blocked"
    return "blocked"


def is_resumable_gate_block(entry: dict[str, Any]) -> bool:
    return (entry.get("status") == "blocked" and isinstance(entry.get("gate_block"), dict)
        and GATE_BLOCK_REASON in (entry.get("blocking_reasons") or []))


def resumable_gate_blocks(state: dict[str, Any]) -> list[str]:
    return [str(key) for key, entry in state.get("issue_registry", {}).items()
        if isinstance(entry, dict) and is_resumable_gate_block(entry)]


@state_transaction
def resume_gate_block_command(args: argparse.Namespace) -> int:
    """Resume an issue left blocked on a pre-existing gate failure, keeping its candidate."""
    state = load_json(args.state_file)
    entry = state.get("issue_registry", {}).get(str(args.issue))
    if not isinstance(entry, dict) or not is_resumable_gate_block(entry):
        print(f"error: issue {args.issue} is not blocked on a pre-existing gate failure", file=sys.stderr)
        return 2
    try:
        resume_gate_block(state, str(args.issue), args.mode)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    save_json(args.state_file, state)
    print("pending")
    return 0
