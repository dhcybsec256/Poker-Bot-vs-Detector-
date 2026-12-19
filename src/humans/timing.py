"""
Human decision times (T11)
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from engine import ActionType, Observation

FLOOR_MS = 350.0  # fastest a human can read, decide and click
CAP_MS = 30_000.0  

@dataclass(frozen=True)
class TimingParams:
    median_ms: float  
    sigma: float 
    street_weight: float  
    facing_bet_weight: float
    close_weight: float  
    fatigue_per_100: float  
    pause_chance: float  
    pause_median_ms: float  

Ranges = dict[str, tuple[float, float]]

TIMING_RANGES: dict[str, Ranges] = {
    # quick and consistent
    "solid_regular": {
        "median_ms": (800, 1300), "sigma": (0.30, 0.45),
        "street_weight": (0.10, 0.18), "facing_bet_weight": (0.20, 0.35),
        "close_weight": (0.50, 0.80), "fatigue_per_100": (0.02, 0.05),
        "pause_chance": (0.005, 0.015), "pause_median_ms": (4000, 8000),
    },
    # cautious
    "weak_tight": {
        "median_ms": (1400, 2200), "sigma": (0.40, 0.55),
        "street_weight": (0.12, 0.20), "facing_bet_weight": (0.35, 0.55),
        "close_weight": (0.70, 1.00), "fatigue_per_100": (0.04, 0.08),
        "pause_chance": (0.01, 0.02), "pause_median_ms": (5000, 9000),
    },
    # recreational
    "calling_station": {
        "median_ms": (1100, 1900), "sigma": (0.55, 0.75),
        "street_weight": (0.05, 0.12), "facing_bet_weight": (0.05, 0.15),
        "close_weight": (0.20, 0.40), "fatigue_per_100": (0.05, 0.10),
        "pause_chance": (0.02, 0.04), "pause_median_ms": (6000, 12000),
    },
    # fast and impulsive
    "maniac": {
        "median_ms": (550, 950), "sigma": (0.40, 0.60),
        "street_weight": (0.05, 0.10), "facing_bet_weight": (0.05, 0.15),
        "close_weight": (0.20, 0.40), "fatigue_per_100": (0.02, 0.06),
        "pause_chance": (0.01, 0.025), "pause_median_ms": (4000, 8000),
    },
}

def draw_timing(archetype: str, rng: random.Random) -> TimingParams:
    if archetype not in TIMING_RANGES:
        raise ValueError(f"unknown archetype {archetype!r}; choose from {sorted(TIMING_RANGES)}")
    return TimingParams(**{k: rng.uniform(lo, hi) for k, (lo, hi) in TIMING_RANGES[archetype].items()})

def difficulty(params: TimingParams, obs: Observation, closeness: float) -> float:
    return (
        params.street_weight * int(obs.street)
        + params.facing_bet_weight * (obs.to_call > 0)
        + params.close_weight * min(1.0, max(0.0, closeness))
    )

class TimingModel:
    def __init__(self, params: TimingParams) -> None:
        self.params = params

    def think_ms(
        self,
        rng: random.Random,
        obs: Observation,
        action: ActionType,
        closeness: float = 0.0,
        tilt: float = 0.0,
    ) -> float:
        p = self.params
        hands_in = obs.hand_id  
        fatigue = p.fatigue_per_100 * hands_in / 100
        log_shift = difficulty(p, obs, closeness) + fatigue - 0.3 * tilt
        sigma = p.sigma * (1 + fatigue)  # tired players are also less consistent
        ms = p.median_ms * math.exp(log_shift) * rng.lognormvariate(0.0, sigma)
        if rng.random() < p.pause_chance:
            ms += rng.lognormvariate(math.log(p.pause_median_ms), 0.5)
        return min(CAP_MS, FLOOR_MS + ms)
