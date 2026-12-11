"""Boot-resume hook: advance queued work across a Railway redeploy.

Runs from start.sh on EVERY boot, before the gateway starts. If the persistent
pending-tasks queue holds unfinished work (for example a memory consolidation
queued behind an update redeploy), schedule a one-shot agent task that fires
shortly after the gateway's cron scheduler comes up and resumes the queue.

Design notes:
- The cron store is file-based and durable, so `hermes cron add` works here even
  though the gateway is not up yet; the scheduler picks the job up on start.
- Idempotent: if a boot-resume job is already scheduled, do not add another.
- Never breaks the boot: every failure is logged and swallowed; exit code is 0.
- The hook only *dispatches*; the heavy work stays in the scheduled jobs it
  triggers, so this stays well inside the cron run budget.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERMES = "/opt/hermes/bin/hermes"
JOB_NAME = "boot-resume-hook"
# Fire a couple of minutes after boot so the gateway + cron scheduler are up.
SCHEDULE = "in 2m"

RESUME_PROMPT = (
    "You are the boot-resume dispatcher, fired shortly after a Railway redeploy "
    "restarted the gateway. Your job is to advance the persistent task queue, not "
    "to do heavy work inline.\n\n"
    "Read /data/.hermes/pending-tasks.json. It holds {\"tasks\": [...]} where each "
    "task has id, action, status, and action-specific fields.\n\n"
    "Process each task whose status is \"pending\", in order:\n"
    "1. If the task has \"after_deploy_commit\", first confirm the redeploy actually "
    "took effect: GET https://hermes-agent-production-894b1116.up.railway.app/health "
    "and read git_sha. If it does not equal after_deploy_commit, leave the task "
    "pending and note why; do not run it.\n"
    "2. action == \"run-cron\": trigger the named scheduled job with "
    "`/opt/hermes/bin/hermes cron run <job>` (that job does the heavy work on its "
    "own schedule/budget). Then set the task status to \"done\".\n"
    "3. action == \"deploy\" or any other high-risk/irreversible action: do NOT "
    "execute it unattended. Deliver a short message asking the user for explicit "
    "approval and leave the task pending.\n"
    "4. action == \"notify\": deliver the task's message text, then mark it done.\n\n"
    "Write the updated queue back to /data/.hermes/pending-tasks.json (keep done "
    "tasks for the record). Finally report briefly what you resumed and what you "
    "left pending and why. Keep the report short. If the queue is missing or has no "
    "pending tasks, just say so and stop."
)


def _home() -> str:
    return os.environ.get("HERMES_HOME", "/data/.hermes")


def _log(msg: str) -> None:
    try:
        path = os.path.join(_home(), "boot-resume.log")
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{stamp} {msg}\n")
    except Exception:
        pass


def _pending_tasks() -> list:
    path = os.path.join(_home(), "pending-tasks.json")
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return [t for t in data.get("tasks", []) if t.get("status") == "pending"]
    except Exception as exc:
        _log(f"queue read error: {exc}")
        return []


def _already_scheduled() -> bool:
    try:
        result = subprocess.run(
            [HERMES, "cron", "list"],
            capture_output=True, text=True, timeout=30,
        )
        return JOB_NAME in result.stdout
    except Exception as exc:
        _log(f"cron list error: {exc}")
        # If we cannot check, do not risk a duplicate; skip scheduling.
        return True


def main() -> int:
    try:
        pending = _pending_tasks()
        if not pending:
            return 0
        if _already_scheduled():
            _log(f"{len(pending)} pending task(s); {JOB_NAME} already scheduled, skip")
            return 0
        result = subprocess.run(
            [
                HERMES, "cron", "add", SCHEDULE, RESUME_PROMPT,
                "--name", JOB_NAME,
                "--repeat", "1",
                "--deliver", "origin",
                "--no-wrap-response",
            ],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            _log(f"scheduled {JOB_NAME} for {len(pending)} pending task(s): "
                 f"{result.stdout.strip().splitlines()[0] if result.stdout.strip() else 'ok'}")
        else:
            _log(f"cron add failed rc={result.returncode}: {result.stderr.strip()}")
    except Exception as exc:
        _log(f"boot-resume error: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
