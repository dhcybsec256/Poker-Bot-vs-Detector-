"""
Cards and a seeded deck
"""

from __future__ import annotations

import random
from dataclasses import dataclass

RANK_CHARS = "23456789TJQKA"
SUITS = "cdhs"

@dataclass(frozen=True, order=True)
class Card:
    rank: int
    suit: str

    def __post_init__(self) -> None:
        if not 2 <= self.rank <= 14 or self.suit not in SUITS:
            raise ValueError(f"invalid card: rank={self.rank!r} suit={self.suit!r}")

    @classmethod
    def parse(cls, text: str) -> "Card":
        if len(text) != 2 or text[0].upper() not in RANK_CHARS:
            raise ValueError(f"invalid card: {text!r}")
        return cls(RANK_CHARS.index(text[0].upper()) + 2, text[1].lower())

    def __str__(self) -> str:
        return RANK_CHARS[self.rank - 2] + self.suit

    def __repr__(self) -> str:
        return str(self)

def parse_cards(text: str) -> list[Card]:
    return [Card.parse(t) for t in text.split()]

FULL_DECK: tuple[Card, ...] = tuple(Card(r, s) for s in SUITS for r in range(2, 15))

class Deck:
    def __init__(self, rng: random.Random) -> None:
        self._cards = list(FULL_DECK)
        rng.shuffle(self._cards)

    def deal(self, n: int = 1) -> list[Card]:
        if n > len(self._cards):
            raise RuntimeError("deck is empty")
        dealt, self._cards = self._cards[:n], self._cards[n:]
        return dealt

    def __len__(self) -> int:
        return len(self._cards)
