"""
HumanPlayer: a simulated human that plays through the engine
"""

from __future__ import annotations

import random
from typing import Sequence

from treys import Card as TreysCard

from bot.equity import equity
from bot.preflop import load_table
from engine import ActionTaken, ActionType, Decision, HandEnded, Observation, Street

from .archetypes import HumanParams, draw_params
from .timing import TimingModel, draw_timing

VERSION = "human_v1"

def _combos(key: str) -> int:
    return 6 if len(key) == 2 else (4 if key[2] == "s" else 12)

def _build_percentiles() -> dict[str, float]:
    table = load_table()
    ordered = sorted(table, key=lambda k: table[k])
    pct, below = {}, 0
    for key in ordered:
        n = _combos(key)
        pct[key] = (below + n / 2) / 1326
        below += n
    return pct

_PERCENTILES: dict[str, float] | None = None

def hand_percentile(hole) -> float:
    global _PERCENTILES
    if _PERCENTILES is None:
        _PERCENTILES = _build_percentiles()
    a, b = sorted(hole, key=lambda c: c.rank, reverse=True)
    key = str(a)[0] + str(b)[0]
    if a.rank != b.rank:
        key += "s" if a.suit == b.suit else "o"
    return _PERCENTILES[key]

def _to_treys(cards) -> list[int]:
    return [TreysCard.new(str(c)) for c in cards]

def _closeness(distance: float, width: float = 0.1) -> float:
    return max(0.0, 1.0 - abs(distance) / width)

class HumanPlayer:
    version = VERSION

    def __init__(
        self,
        archetype: str,
        seed: int | None = None,
        params: HumanParams | None = None,
        n_samples: int = 100,
        timing: TimingModel | None = None,
    ) -> None:
        self.rng = random.Random(seed)
        self.archetype = archetype
        self.params = params or draw_params(archetype, self.rng)
        self.n_samples = n_samples
        self.timing = timing or TimingModel(draw_timing(archetype, self.rng))
        self.timing_rng = random.Random(self.rng.getrandbits(64))
        self.tilt = 0.0
        self._closeness = 0.0  

    def act(self, obs: Observation, legal: Sequence[ActionType]) -> Decision:
        if self.rng.random() < self.params.mistake:
            action = self.rng.choice(list(legal))
            self._closeness = 0.5
        elif obs.street is Street.PREFLOP:
            action = self._preflop(obs, legal)
        else:
            action = self._postflop(obs, legal)
        ms = self.timing.think_ms(self.timing_rng, obs, action, self._closeness, self.tilt)
        return Decision(action, ms)

    def hand_over(self, obs: Observation) -> None:
        """Tilt: a big loss sets it, and it fades over the next hands."""
        self.tilt *= 0.85
        ended = next((e for e in reversed(obs.history) if isinstance(e, HandEnded)), None)
        if ended and ended.net[obs.seat] <= -self.params.tilt_loss:
            self.tilt = 1.0

    def _preflop(self, obs: Observation, legal: Sequence[ActionType]) -> ActionType:
        p, t = self.params, self.tilt * self.params.tilt_strength
        pct = hand_percentile(obs.hole_cards) + self.rng.gauss(0, p.noise / 2)

        def top(share: float) -> bool:
            return pct >= 1 - min(1.0, share)

        acted = any(
            isinstance(e, ActionTaken) and e.seat == obs.seat and e.street is Street.PREFLOP
            for e in obs.history
        )
        is_button = obs.seat == obs.button
        raise_ = ActionType.RAISE

        def near(*shares: float) -> None:
            self._closeness = max(_closeness(pct - (1 - min(1.0, s + 0.15 * t))) for s in shares)

        if is_button and not acted: 
            near(p.sb_raise, p.sb_raise + p.sb_limp)
            if top(p.sb_raise + 0.15 * t):
                return raise_
            if top(p.sb_raise + p.sb_limp + 0.15 * t):
                return ActionType.CALL
            return ActionType.FOLD

        if not acted and obs.to_call == 0:  
            near(p.bb_raise_vs_limp)
            return raise_ if raise_ in legal and top(p.bb_raise_vs_limp + 0.15 * t) else ActionType.CHECK

        if not acted: 
            near(p.bb_3bet, p.bb_defend)
            if raise_ in legal and top(p.bb_3bet + 0.15 * t):
                return raise_
            return ActionType.CALL if top(p.bb_defend + 0.15 * t) else ActionType.FOLD

        near(p.reraised_raise)
        if raise_ in legal and top(p.reraised_raise + 0.15 * t):
            return raise_
        return ActionType.FOLD if pct < p.reraised_fold * (1 - t) else ActionType.CALL

    def _postflop(self, obs: Observation, legal: Sequence[ActionType]) -> ActionType:
        p, t = self.params, self.tilt * self.params.tilt_strength
        eq = equity(
            _to_treys(obs.hole_cards),
            board=_to_treys(obs.board),
            n_samples=self.n_samples,
            seed=self.rng.getrandbits(32),
        )
        eq = min(1.0, max(0.0, eq + self.rng.gauss(0, p.noise)))

        if obs.to_call == 0:
            aggressive = ActionType.BET if ActionType.BET in legal else ActionType.RAISE
            self._closeness = _closeness(eq - (p.bet_equity - 0.08 * t))
            wants = eq >= p.bet_equity - 0.08 * t or self.rng.random() < p.bluff + 0.1 * t
            return aggressive if wants and aggressive in legal else ActionType.CHECK

        pot_odds = obs.to_call / (obs.pot + obs.to_call)
        self._closeness = _closeness(eq - (pot_odds + p.call_margin - 0.05 * t))
        if ActionType.RAISE in legal and (
            eq >= p.raise_equity - 0.08 * t or self.rng.random() < (p.bluff + 0.1 * t) / 2
        ):
            return ActionType.RAISE
        if eq >= pot_odds + p.call_margin - 0.05 * t:
            return ActionType.CALL
        return ActionType.FOLD
