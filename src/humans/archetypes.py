"""
The four human archetypes
Each simulated human draws its own parameters from its archetype's ranges, so
no two players of the same type are identical (per-player variation). A
"leak" pushes one or two parameters to the extreme end of their range.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, fields

@dataclass(frozen=True)
class HumanParams:
    # preflop: fractions of all starting hands, strongest first
    sb_raise: float  # button raises its top X of hands
    sb_limp: float  # ... and limps the next X; folds the rest
    bb_defend: float  # big blind vs a raise: continues with its top X
    bb_3bet: float  # ... and re-raises with its top X of those
    bb_raise_vs_limp: float  # big blind raises its top X after a limp
    reraised_fold: float  # already in, then re-raised: folds hands below this percentile
    reraised_raise: float  # ... and raises again with its top X
    # post-flop: decisions on the player's (noisy) estimate of its equity
    bet_equity: float  # bets when checked to with at least this equity
    bluff: float  # chance of betting anyway when checked to
    raise_equity: float  # raises a bet with at least this equity
    call_margin: float  # calls if equity >= pot odds + this (negative = calls too much)
    # imperfections
    noise: float  # how badly the player misjudges hand strength (std dev)
    mistake: float  # chance of a random legal action
    tilt_loss: int  # chips lost in one hand that put the player on tilt
    tilt_strength: float  # how much tilt loosens play (0-1)


Ranges = dict[str, tuple[float, float]]

ARCHETYPES: dict[str, Ranges] = {
    "solid_regular": {
        "sb_raise": (0.82, 0.87), "sb_limp": (0.0, 0.02),
        "bb_defend": (0.82, 0.90), "bb_3bet": (0.18, 0.26), "bb_raise_vs_limp": (0.45, 0.65),
        "reraised_fold": (0.0, 0.03), "reraised_raise": (0.06, 0.12),
        "bet_equity": (0.46, 0.52), "bluff": (0.36, 0.44), "raise_equity": (0.54, 0.60),
        "call_margin": (0.05, 0.10),
        "noise": (0.03, 0.06), "mistake": (0.005, 0.015),
        "tilt_loss": (30, 40), "tilt_strength": (0.1, 0.3),
    },
    "weak_tight": {
        "sb_raise": (0.44, 0.56), "sb_limp": (0.02, 0.08),
        "bb_defend": (0.44, 0.56), "bb_3bet": (0.04, 0.08), "bb_raise_vs_limp": (0.12, 0.24),
        "reraised_fold": (0.60, 0.75), "reraised_raise": (0.02, 0.05),
        "bet_equity": (0.52, 0.58), "bluff": (0.10, 0.15), "raise_equity": (0.64, 0.70),
        "call_margin": (0.12, 0.18),
        "noise": (0.04, 0.08), "mistake": (0.01, 0.02),
        "tilt_loss": (24, 32), "tilt_strength": (0.2, 0.4),
    },
    "calling_station": {
        "sb_raise": (0.22, 0.36), "sb_limp": (0.66, 0.76),
        "bb_defend": (0.95, 1.0), "bb_3bet": (0.01, 0.04), "bb_raise_vs_limp": (0.02, 0.08),
        "reraised_fold": (0.0, 0.02), "reraised_raise": (0.0, 0.02),
        "bet_equity": (0.62, 0.70), "bluff": (0.05, 0.09), "raise_equity": (0.78, 0.84),
        "call_margin": (-0.12, -0.06),
        "noise": (0.08, 0.14), "mistake": (0.01, 0.02),
        "tilt_loss": (30, 40), "tilt_strength": (0.2, 0.4),
    },
    "maniac": {
        "sb_raise": (0.94, 0.99), "sb_limp": (0.0, 0.03),
        "bb_defend": (0.97, 1.0), "bb_3bet": (0.40, 0.55), "bb_raise_vs_limp": (0.75, 0.95),
        "reraised_fold": (0.0, 0.02), "reraised_raise": (0.25, 0.40),
        "bet_equity": (0.38, 0.45), "bluff": (0.55, 0.70), "raise_equity": (0.42, 0.50),
        "call_margin": (0.0, 0.06),
        "noise": (0.06, 0.12), "mistake": (0.01, 0.02),
        "tilt_loss": (36, 48), "tilt_strength": (0.3, 0.5),
    },
}

_LEAKABLE = [f.name for f in fields(HumanParams)][:11]

def draw_params(archetype: str, rng: random.Random, leaks: int | None = None) -> HumanParams:
    if archetype not in ARCHETYPES:
        raise ValueError(f"unknown archetype {archetype!r}; choose from {sorted(ARCHETYPES)}")
    ranges = ARCHETYPES[archetype]
    values = {name: rng.uniform(lo, hi) for name, (lo, hi) in ranges.items()}

    n_leaks = rng.choice((1, 2)) if leaks is None else leaks
    for name in rng.sample(_LEAKABLE, n_leaks):
        lo, hi = ranges[name]
        edge = hi if rng.random() < 0.5 else lo
        values[name] = edge + (lo + hi - 2 * edge) * rng.uniform(0, 0.1)

    values["tilt_loss"] = round(values["tilt_loss"])
    return HumanParams(**values)
