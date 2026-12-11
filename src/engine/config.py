"""
Game settings for fixed-limit Texas Hold'em
"""

from __future__ import annotations

from dataclasses import dataclass

from .actions import Street

@dataclass(frozen=True)
class GameConfig:
    small_blind: int = 1
    big_blind: int = 2
    small_bet: int = 2 
    big_bet: int = 4  
    max_bets_per_round: int = 4  
    starting_stack: int = 200

    def __post_init__(self) -> None:
        if not 0 < self.small_blind < self.big_blind:
            raise ValueError("need 0 < small_blind < big_blind")
        if self.small_bet <= 0 or self.big_bet <= 0 or self.max_bets_per_round < 1:
            raise ValueError("bet sizes and max_bets_per_round must be positive")
        if self.starting_stack < self.max_commitment:
            raise ValueError(
                f"starting_stack {self.starting_stack} is below the most a player "
                f"can put in one hand ({self.max_commitment}); all-ins are not supported"
            )

    def bet_size(self, street: Street) -> int:
        return self.small_bet if street <= Street.FLOP else self.big_bet

    @property
    def max_commitment(self) -> int:
        cap = self.max_bets_per_round
        preflop = self.big_blind + (cap - 1) * self.small_bet
        return preflop + cap * self.small_bet + 2 * cap * self.big_bet
