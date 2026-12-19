"""
Plot simulated human decision times per archetype (T11 'Done when').

Run from the repo root:
    python scripts/plot_timing.py
Writes docs/figures/timing_by_archetype.png and prints medians by street.
"""

import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  

matplotlib.use("Agg")
import matplotlib.pyplot as plt 

from engine import ActionTaken, Table  
from humans import ARCHETYPES, HumanPlayer  

PLAYERS, HANDS = 8, 400 
BOT_V0_MS = 150  
OUT = Path(__file__).resolve().parents[1] / "docs" / "figures" / "timing_by_archetype.png"

COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e5e5e5"
NAMES = {"solid_regular": "Solid regular", "weak_tight": "Weak-tight",
         "calling_station": "Calling station", "maniac": "Maniac"}

def collect(arch):
    """Hero's think times, overall and by street."""
    times, by_street = [], defaultdict(list)
    for i in range(PLAYERS):
        hero = HumanPlayer(arch, seed=1000 + i, n_samples=30)
        opp = HumanPlayer("solid_regular", seed=2000 + i, n_samples=30)
        for result in Table([hero, opp], seed=i).play(HANDS):
            for e in result.events:
                if isinstance(e, ActionTaken) and e.seat == 0:  
                    times.append(e.think_ms / 1000)
                    by_street[e.street.name.lower()].append(e.think_ms / 1000)
    return times, by_street

def main():
    data = {arch: collect(arch) for arch in ARCHETYPES}

    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), sharex=True, sharey=True)
    bins = [0.3 * (1.06 ** k) for k in range(80)]  # log-spaced, 0.3 s to ~30 s
    for ax, (arch, color) in zip(axes.flat, zip(ARCHETYPES, COLORS)):
        times, _ = data[arch]
        ax.hist(times, bins=bins, color=color, edgecolor="white", linewidth=0.5)
        med = statistics.median(times)
        p90 = statistics.quantiles(times, n=10)[-1]
        ax.axvline(med, color=TEXT, linewidth=1)
        ax.axvline(BOT_V0_MS / 1000, color=TEXT_2, linewidth=1, linestyle="--")
        ax.set_xscale("log")
        ax.set_title(NAMES[arch], color=TEXT, fontsize=11, loc="left")
        ax.text(0.98, 0.95, f"median {med:.1f} s\n90th pct {p90:.1f} s\nn = {len(times):,}",
                transform=ax.transAxes, ha="right", va="top", color=TEXT, fontsize=9)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(TEXT_2)
        ax.tick_params(colors=TEXT_2, labelsize=9)
    axes[0, 0].text(BOT_V0_MS / 1000 * 1.08, axes[0, 0].get_ylim()[1] * 0.9, "bot v0\n(constant)",
                    color=TEXT_2, fontsize=8, va="top")
    for ax in axes[1]:
        ax.set_xlabel("Decision time (seconds, log scale)", color=TEXT_2)
        ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20])
        ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "20"])
    for ax in axes[:, 0]:
        ax.set_ylabel("Decisions", color=TEXT_2)
    fig.suptitle("Simulated human decision times by archetype (human_v1)",
                 color=TEXT, fontsize=13, x=0.01, ha="left")
    fig.text(0.01, 0.005, f"Simulated: {PLAYERS} players × {HANDS} hands per archetype vs solid regulars. "
             "Solid line = median; dashed = bot v0's constant 150 ms.", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150, facecolor="white")
    print("wrote", OUT)

    print(f"\n{'median seconds':16s}" + "".join(f"{s:>9s}" for s in ("preflop", "flop", "turn", "river")))
    for arch in ARCHETYPES:
        _, by_street = data[arch]
        row = "".join(f"{statistics.median(by_street[s]):9.2f}" for s in ("preflop", "flop", "turn", "river"))
        print(f"{NAMES[arch]:16s}{row}")

if __name__ == "__main__":
    main()
