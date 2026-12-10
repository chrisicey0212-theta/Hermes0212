# Run recap charts (timeline visuals)

When Chris asks to visualize a past operation ("time chart", "timeline of what happened"), don't narrate from memory — rebuild the timeline from ground truth and render it.

## 1. Anchor on external ground truth, not chat timestamps
Reliable anchors, in order:
- GitHub API: repo `created_at`, PR `created_at`/`merged_at`, release `published_at`.
- Railway: deployment `createdAt`/`updatedAt`, build logs.
- git log, file mtimes.

Chat session-DB message timestamps are recorded at processing/delivery time and can be out of order relative to message IDs — use them only to sequence conversational beats, never as chart axis anchors. When a message timestamp and an external record disagree, the external record wins and the message timestamp is wrong.

When the user's own claim about who did what (who created a repo, when) conflicts with an API record, state the record; don't attribute silently.

## 2. Build the event list
(time HKT, side, tier, ≤2-line label). Keep every event that marks a state change the user cares about — discovery, decision, PR merge, deploy success, verification. Merge events closer than ~10 min on one axis when their labels would collide.

## 3. Render
- Dark theme: bg `#0d1117`, text `#e6edf3`, muted `#8b949e`, grid `#30363d`.
- Horizontal time axis; phases as thick colored segments on the axis with a legend carrying phase name + duration.
- White markers with thin leader lines; labels alternating above (+1) / below (−1), two tiers per side (tier map: +1→0.66/0.86, −1→0.34/0.14) — a same-side pair closer than ~10 min goes on a different tier.
- Title + subtitle stating the total elapsed time.
- Copy `templates/phase-timeline.py`, edit the PHASES/EVENTS lists, run.

## 4. Vision-verify before sending
Call `vision_analyze` on the PNG and ask specifically about label overlaps, edge clipping, and legend readability. Fix and re-render on any finding — never send an unchecked chart.

## 5. Deliver
Telegram: `MEDIA:/abs/path.png` plus 1–2 sentences; the chart carries the detail, the caption stays short.

## Rendering setup
The image runtime python has no matplotlib. Use a scratch venv under `/data/.hermes/cache/scratch` (create with `python -m venv`, install with `python -m pip install matplotlib`; `uv` may not be on PATH in the deploy shell — pip works). Scratch entries idle 24h are pruned: if the venv is gone, recreate it (seconds), don't conclude matplotlib is unavailable.
