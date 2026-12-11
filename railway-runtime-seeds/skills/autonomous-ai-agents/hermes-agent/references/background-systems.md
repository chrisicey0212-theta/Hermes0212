# Durable & Background Systems

Four systems run alongside the main conversation loop. Quick reference
here; full developer notes live in `AGENTS.md`, user-facing docs under
`website/docs/user-guide/features/`.

### Delegation (`delegate_task`)

Spawn a subagent with an isolated context + terminal session.

- **Single:** `delegate_task(goal, context)`.
- **Batch:** `delegate_task(tasks=[{goal, ...}, ...])` runs children in
  parallel, capped by `delegation.max_concurrent_children` (default 3).
- **Background:** `delegate_task(background=true)` returns a handle
  immediately and keeps the parent loop going; the child's result
  re-enters the conversation as a new turn when it finishes.
- **Roles:** `leaf` (default; cannot re-delegate) vs `orchestrator`
  (can spawn its own workers, bounded by `delegation.max_spawn_depth`).
- **Not durable.** A backgrounded child is still process-local — if the
  parent process exits, the child is lost. For work that must outlive
  the process, use `cronjob`; a notified `terminal` background job still
  dies with the gateway. See **Monitoring a long background run** below
  for where completion notices do and don't arrive.

Config: `delegation.*` in `config.yaml`.

### Cron (scheduled jobs)

Durable scheduler — `cron/jobs.py` + `cron/scheduler.py`. Drive it via
the `cronjob` tool, the `hermes cron` CLI (`list`, `add`, `edit`,
`pause`, `resume`, `run`, `remove`), or the `/cron` slash command.

- **Schedules:** duration (`"30m"`, `"2h"`), "every" phrase
  (`"every monday 9am"`), 5-field cron (`"0 9 * * *"`), or ISO timestamp.
- **Per-job knobs:** `skills`, `model`/`provider` override, `script`
  (pre-run data collection; `no_agent=True` makes the script the whole
  job; the `script` value must be a bare filename that lives directly
  under `$HERMES_HOME/scripts/` — absolute or `~/` paths are rejected
  with "must be relative to …/scripts/"), `context_from` (chain job A's output into job B), `workdir`
  (run in a specific dir with its `AGENTS.md` / `CLAUDE.md` loaded),
  multi-platform delivery.
- **Invariants:** per-run inactivity watchdog (default 600s, override
  `HERMES_CRON_TIMEOUT`, 0 = unlimited — not a wall-clock cap; `script`
  runs get a separate 1-hour timeout), `.tick.lock` file
  prevents duplicate ticks across processes, cron sessions pass
  `skip_memory=True` by default, and cron deliveries are framed with a
  header/footer instead of being mirrored into the target gateway
  session (keeps role alternation intact).

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### Monitoring a long background run

`terminal(background=True)` returns a `session_id`. `notify` takes a real
boolean or a list of strings: `notify=true` → ping on exit;
`notify=["PAT"]` → ping when a line matches. A string (`notify="true"`)
or a dict is rejected ("notify must be true/false … or a list of
strings"), and `notify` on a foreground call is refused. The completion
notice is one short agent turn carrying the output tail — not zero
tokens — and it is silently dropped in cron, Kanban, `/bg`, hosted and
stateless sessions; in a subagent it never reaches the parent and the
process is killed when the child finishes (transfer it first with
`process_manage(action="handoff")`). Two things shape how you watch a run:

- **`process_manage(action="wait", timeout=N)` is capped by
  `TERMINAL_TIMEOUT`**, bridged from `terminal.timeout` (code default
  180s; 60s on this deployment). A larger wait is clamped and returns
  `timeout` with `process_running: true` while the job keeps going. The
  env is seeded at process start and re-applied on `/reload`: change
  `terminal.timeout`, then `/reload` or restart. Don't loop on `wait` to block through a 20–40 min
  run.
- **`terminal.process_wait_auto_notify` is on by default**: two
  consecutive checks with no new output (the 2nd call for a process
  silent since spawn, the 3rd if the first check saw output) set
  `notify_on_complete` so you can stop polling. It does nothing where a
  completion can't be delivered (subagents, cron, Kanban, stateless).
  List-form `notify` is rate-limited to 1/15s per process and falls back
  to notify-on-exit after 3 consecutive strike windows or 8 total hits.

**Reliable completion watchdog (durable, zero tokens):** create a
`no_agent=True` cron job (`schedule="every 2m"`, `deliver` to the origin
chat) whose `script` checks for the run's result file and prints the
delivery once, staying silent otherwise:

```python
# $HERMES_HOME/scripts/<run>_watch.py  — empty stdout => nothing sent
import os
AB = "/path/to/run/dir"; report = os.path.join(AB, "REPORT.md")
flag = os.path.join(AB, ".delivered")
if os.path.exists(flag):
    raise SystemExit(0)                       # already delivered -> silent
if os.path.exists(report):
    open(flag, "w").write("1")
    print(open(report, encoding="utf-8").read())
    print(f"MEDIA:{report}")                   # attach artifacts as files
# else: still running -> stay silent. Non-zero exit/timeout alerts you.
```

The flag file makes it fire exactly once; the job then idles silently.
Also detect a hard crash by grepping the run log for a traceback and
emitting one final message.

**Verifying a `hermes -z` child is alive:** `hermes -z …` runs through a
`python3 -I -c '<bootstrap>' … -z <prompt>` wrapper, so `ps | grep
"hermes -z"` finds nothing and looks hung. Inspect the runner's children
instead — `ps -eo pid,ppid,etime,stat,cmd | awk '$2==<runner_pid>'` —
or look for `-m <model>` + `--usage-file` in the argv. Also expected: an
agentic one-shot writes its deliverable file near the END of the run, so
an empty output file mid-run is progress, not a stall.

### Curator (skill lifecycle)

Background maintenance for agent-created skills. Tracks usage, marks
idle skills stale, archives stale ones, keeps a pre-run tar.gz backup
so nothing is lost.

- **CLI:** `hermes curator <verb>` — `status`, `usage`, `run`, `pause`,
  `resume`, `pin`, `unpin`, `archive`, `restore`, `list-archived`, `prune`,
  `backup`, `rollback`.
- **Slash:** `/curator <subcommand>` mirrors the CLI.
- **Scope:** only touches skills with `created_by: "agent"` provenance.
  Bundled + hub-installed skills are off-limits. **Never deletes** —
  max destructive action is archive. Pinned skills are exempt from
  every auto-transition and every LLM review pass.
- **Cost:** the deterministic inactivity/prune sweep runs for free. The
  aux-model "consolidate overlapping skills into umbrellas" pass is
  **off by default** — opt in with `curator.consolidate: true` or
  `hermes curator run --consolidate`. Routine background curation costs
  zero tokens.
- **Telemetry:** sidecar at `~/.hermes/skills/.usage.json` holds
  per-skill `use_count`, `view_count`, `patch_count`,
  `last_activity_at`, `state`, `pinned`.

Config: `curator.*` (`enabled`, `interval_hours`, `min_idle_hours`,
`stale_after_days`, `archive_after_days`, `backup.*`).
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/curator

### Kanban (multi-agent work queue)

Durable SQLite board for multi-profile / multi-worker collaboration.
Users drive it via `hermes kanban <verb>`; dispatcher-spawned workers
see a focused `kanban_*` toolset gated by `HERMES_KANBAN_TASK`, and
orchestrator profiles can opt into the broader `kanban` toolset. Normal
sessions still have zero `kanban_*` schema footprint unless configured.

- **CLI verbs (common):** `init`, `create`, `list` (alias `ls`),
  `show`, `assign`, `link`, `unlink`, `comment`, `complete`, `block`,
  `unblock`, `archive`, `tail`. Less common: `watch`, `stats`, `runs`,
  `log`, `dispatch`, `daemon`, `gc`.
- **Worker/orchestrator toolset:** `kanban_show`, `kanban_complete`,
  `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`,
  `kanban_link`; profiles that explicitly enable the `kanban` toolset
  outside a dispatcher-spawned task also get `kanban_list` and
  `kanban_unblock` for board routing.
- **Dispatcher** runs inside the gateway by default
  (`kanban.dispatch_in_gateway: true`) — reclaims stale claims,
  promotes ready tasks, atomically claims, spawns assigned profiles.
  Auto-blocks a task after `failure_limit` consecutive spawn failures
  (default 2; configurable via `kanban.failure_limit` or per-task
  `max_retries`).
- **Isolation:** board is the hard boundary (workers get
  `HERMES_KANBAN_BOARD` pinned in env); tenant is a soft namespace
  within a board for workspace-path + memory-key isolation.

Project-linked tasks (worktree + branch by default under a Project's primary folder, when it has one):
`references/projects-and-folders.md`.
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban
