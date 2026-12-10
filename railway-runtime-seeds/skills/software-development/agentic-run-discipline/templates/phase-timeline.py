"""Phase-timeline recap chart — copy, edit PHASES/EVENTS, run.

Requires matplotlib (pip install matplotlib into a scratch venv if missing).
Writes phase_timeline.png (or OUT) next to the working directory.

Design rules that matter:
- labels alternate above (+1) / below (-1) the axis, two tiers per side;
  a same-side pair closer than ~10 min goes on different tiers so boxes never collide
- phases are thick colored segments on the axis with a duration legend
- dark palette: bg #0d1117, text #e6edf3, muted #8b949e, grid #30363d
- always vision_analyze the PNG for overlaps/clipping before sending
"""
from datetime import datetime, timedelta
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG, FG, MUTED, GRID = "#0d1117", "#e6edf3", "#8b949e", "#30363d"
DATE = (2026, 1, 1)           # axis date (labels show HH:MM only)
X0, X1 = "21:30", "23:00"     # axis window
TITLE = "Operation recap"
SUBTITLE = "Tue Jan 1, 2026 · all times HKT · total elapsed ~80 min"
OUT = "phase_timeline.png"


def t(hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(*DATE, h, m)


PHASES = [  # (start, end, color, name, duration)
    ("21:34", "21:48", "#f0883e", "Triage", "14 min"),
    ("21:48", "22:06", "#58a6ff", "Restore & seed", "18 min"),
    ("22:06", "22:14", "#3fb950", "Re-point", "8 min"),
    ("22:14", "22:45", "#bc8cff", "Build + tests", "31 min"),
    ("22:45", "22:56", "#f778ba", "Deploy & verify", "11 min"),
]
EVENTS = [  # (time, side +1|-1, tier 1|2, label)
    ("21:34", +1, 1, "21:34  Fork created"),
    ("21:38", -1, 1, "21:38  Discovery: no wrapper;\nold repo 404"),
    ("21:48", +1, 2, "21:48  Private repo created\n(independent copy)"),
    ("21:58", -1, 2, "21:58  PR #1 merged:\nhistory + skills seeded"),
    ("22:06", +1, 1, "22:06  PR #2 merged:\nreplay fix"),
    ("22:13", -1, 1, "22:13  Deploy SUCCESS\n(core re-pointed)"),
    ("22:45", +1, 2, "22:45  PR #3 merged\n(tests green) → build"),
    ("22:48", -1, 2, "22:48  Deploy SUCCESS\n(new image live)"),
    ("22:56", +1, 1, "22:56  Verified live ✓"),
]

fig, ax = plt.subplots(figsize=(16, 9), dpi=140)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_xlim(t(X0), t(X1))
ax.set_ylim(0, 1)
ax.axis("off")

Y = 0.50
for a, b, c, name, dur in PHASES:
    ax.plot([t(a), t(b)], [Y, Y], color=c, lw=10, solid_capstyle="butt", zorder=2)

tier_y = {(+1, 1): 0.66, (+1, 2): 0.86, (-1, 1): 0.34, (-1, 2): 0.14}
for hhmm, side, tier, text in EVENTS:
    x = t(hhmm)
    ly = tier_y[(side, tier)]
    ax.plot([x, x], [Y, ly - side * 0.045], color=GRID, lw=1.2, zorder=1)
    ax.scatter([x], [Y], s=90, color="#ffffff", edgecolors=BG, linewidths=1.5, zorder=4)
    ax.text(x, ly, text, color=FG, fontsize=10.5, ha="center",
            va="bottom" if side > 0 else "top", linespacing=1.45, zorder=5,
            bbox=dict(boxstyle="round,pad=0.45", fc="#161b22", ec=GRID, lw=0.8))

span = int((t(X1) - t(X0)).total_seconds() // 60)
for mins in range(0, span + 1, 10):
    x = t(X0) + timedelta(minutes=mins)
    ax.plot([x, x], [Y - 0.012, Y + 0.012], color=GRID, lw=1)
    ax.text(x, Y - 0.035, x.strftime("%H:%M"), color=MUTED, fontsize=9,
            ha="center", va="top")

fig.text(0.5, 0.965, TITLE, color=FG, fontsize=19, fontweight="bold", ha="center")
fig.text(0.5, 0.935, SUBTITLE, color=MUTED, fontsize=11.5, ha="center")

handles = [plt.Line2D([0], [0], color=c, lw=6, label=f"{name} · {dur}")
           for _, _, c, name, dur in PHASES]
leg = fig.legend(handles=handles, loc="lower center", ncol=len(PHASES),
                 frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.015))
for txt in leg.get_texts():
    txt.set_color(FG)

fig.savefig(OUT, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
print("saved", OUT)
