# Running a fair A/B between model routes

When the user wants to compare two routes (e.g. `qwen4-max` vs `auto`) to pick one, this is the procedure. The goal is a result that reflects route quality, not a method artifact.

## 1. Match the harness to the task (the make-or-break step)

Decide what you are measuring first:

- **Text quality** on a self-contained prompt → strip tool/file/JSON-only requirements and send a plain text prompt. This is the only fair bare-API comparison.
- **Task fidelity** on a real task → run BOTH routes agentically (Hermes one-shot or `delegate_task`) with the same tools, then judge the actual deliverables.

Do NOT send an agentic prompt (read repo files, run tests, write an `md`, "output only JSON") to a tool-less bare API call. It degenerates on both routes and says nothing about quality:

- One route emits a tool call as plain text and stops: `finish=stop`, content is a ~144-char "I'll start by…" + a bash command, no deliverable.
- A reasoning router spends its whole output budget on reasoning and returns EMPTY content: `finish=length`, `reasoning_tokens` = full `max_tokens`, `content = ""`.

Both "fail"; call it a method artifact, not a ranking, and re-run under a valid harness before drawing conclusions.

## 2. Control the variables

- Send the IDENTICAL prompt verbatim to both (recover the exact previous input from the session DB / child kickoff; do not paraphrase or trim).
- Identical params to both: `max_tokens`, `reasoning_effort`, `temperature`, same endpoint.
- Do NOT quietly raise one route's `max_tokens` to rescue an empty answer. That invalidates the comparison — report the empty result as-is.
- **Isolate the environment.** Run the routes SEQUENTIALLY (not concurrently) so neither races a fixed/shared output path; copy each route's deliverable to a route-named file right after its run, then clear the target before the next. Sweep the shared output dir + scratch of prior deliverables/proposals before each run — otherwise route B reads route A's output (or an older design) and the "independent" proposals contaminate. Back files up by moving (never delete) and restore in a `finally` block so a crash loses nothing. Keep the worktree clean at the same HEAD for both; the repo is ground truth, not scratch siblings.

## 3. Blind judge

- Randomize A/B labels with `random.SystemRandom()`; keep the mapping private until after the verdict.
- Strip route identity from the judge payload: send delivered `content`, `finish_reason`, and `usage`; omit `requested_model` / `resolved_model`.
- Judge = an independent native model, e.g. `deepseek-flash` (serves V4.1-Flash-1017) on `api.deepseek.com`; record `response.model` to confirm the judge build. Same judging prompt for both.
- Ask for 1–10 scores per axis (substance, correctness, completeness, usefulness), a winner, and concrete evidence; explicitly say not to reward verbosity.

## 4. Report raw

- Save every raw return (content + reasoning + `finish_reason` + `usage`), the blind mapping, and the judge verdict to files; attach them so the user can audit every byte.
- Report failures raw and name them as method artifacts. Give the one genuine signal separately (e.g. "auto returned empty at identical params; qwen4-max responded") without dressing it up as a quality verdict.
- Offer the valid re-run options (agentic-with-tools, or self-contained text prompt) and let the user choose — do not change the agreed protocol unilaterally.
