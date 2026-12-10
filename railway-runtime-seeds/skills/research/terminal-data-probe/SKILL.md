---
name: terminal-data-probe
description: Probe terminal for data analysis and charting readiness.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [terminal, data, probe, environment]
---

# Terminal data-stack probe

Run this before promising any terminal data analysis, charting, or large option-data work. The Hermes `execute_code` kernel and Hermes venvs ship bare — no data libraries by default.

## When to Use

Load before promising any terminal data analysis, charting, or large option-data work — especially when the user asks whether the terminal can analyze parquet option data, draw charts, or run a data-analyst-mode workflow.

## Always-on rules

- Never promise pandas/polars/duckdb/matplotlib/plotly until an import test succeeds.
- Charting requires matplotlib or plotly (+ kaleido for static PNG from plotly); a failed smoke test means no charts yet.
- `execute_code` is capped at 5 min per call and 50 KB inline stdout (full output auto-saved to file). Terminal is 600 s foreground or background with `notify`.
- Huge data: prefer polars/duckdb (columnar, lazy, out-of-core) over loading everything into pandas.

## Procedure

1. Hardware: `nproc`, `free -h`, `df -h /data`.
2. Python: check version and pip in the execute_code kernel, system python, and each Hermes venv (`/opt/hermes/venv`, `/opt/hermes/wrapper-venv`, `/opt/hermes/pm-runtime`).
3. Imports: try `import pandas, numpy, pyarrow, polars, duckdb, matplotlib, plotly` in execute_code. Record each as present/missing.
4. Smoke test: if matplotlib is present, render a headless PNG (`matplotlib.use("Agg")`) and confirm the file and byte size.
5. Network: `curl -sI --max-time 12 https://pypi.org/simple/` → expect HTTP/2 200.
6. Stack source: read the target repo's `requirements.txt` for the pinned install list (e.g. pandas, numpy, pyarrow, polars, duckdb, plotly pins).

## Fix path (missing libraries)

- `pip3` exists on the tools Python (`/opt/hermes/tools/python-3.14.9+.../bin/pip3`, pip 26.2.2); `venv` module works on 3.14 and 3.13.
- Create a dedicated venv: `python3 -m venv /data/.hermes/venvs/data` (choose a writable path under /data).
- Install the target repo's pinned stack from its `requirements.txt` (e.g. `pip install pandas numpy pyarrow polars duckdb plotly` at the repo's pinned versions).
- Re-run the import test and smoke test; only then promise analysis or charts.

## Pitfalls

- The execute_code kernel (Python 3.14.9) has no pip and no data libs — do not assume imports will work.
- System python (3.13.5) has no pip either; `ensurepip` is missing. Use the tools Python or create a venv first.
- Hermes venvs (`wrapper-venv`, `pm-runtime`) are bare — no pip, no data libs.
- PyPI is reachable from this host, so `pip install` works once a venv with pip exists.
- Environment-dependent failures (missing binary, uninstalled package) are fixable setup steps, not durable rules — do not write "tool does not work" as a constraint.
