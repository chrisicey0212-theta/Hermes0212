# What this host cannot execute — and how to say so

- No docker, no uv. `execute_code` runs toolchain Python 3.14 with stdlib plus `requests`/`httpx`; pandas/numpy must be reinstalled after every redeploy.
- There is no project venv for the repositories and no browser. Some repo test suites cannot be run here, and live production surfaces are GET-only — they cannot be started or rebuilt from this host.
- Consequence for review work: read the diff, read the CI result, reason about it — then say plainly what was read versus what was run. Never phrase a static review as "I ran the tests".
- Live production reads go through GET endpoints only (read-only, authenticated where required). Control/mutation routes and build triggers are off-limits for monitoring.
- Files under `/data` persist across redeploys; anything installed under `/opt` does not.
- Credential hygiene: use the existing `gh` CLI auth, never paste keys into commands or files, and avoid flows that trigger interactive logins — a repo review should not look like a new-device sign-in.
- This deployment is used as an always-on chat and operations agent, not as a coding IDE; code changes are implemented by delegated sub-agents and reviewed here. Do not claim an editor-like capability the host does not have.
