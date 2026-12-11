"""
Hand evaluation: the best 5-card hand from 5 to 7 cards.
evaluate() returns a tuple; a bigger tuple is a better hand, and equal tuples tie. The first element is the category (0 = high card ... 8 = 
straight flush), the rest are tie-breakers.
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Iterable

from .cards import Card

HandRank = tuple[int, ...]

HAND_NAMES = (
    "high card",
    "pair",
    "two pair",
    "three of a kind",
    "straight",
    "flush",
    "full house",
    "four of a kind",
    "straight flush",
)

def _rank5(cards: tuple[Card, ...]) -> HandRank:
    ranks = sorted((c.rank for c in cards), reverse=True)
    groups = sorted(Counter(ranks).items(), key=lambda rc: (rc[1], rc[0]), reverse=True)
    is_flush = len({c.suit for c in cards}) == 1

    straight_high = 0
    unique = sorted(set(ranks), reverse=True)
    if len(unique) == 5:
        if unique[0] - unique[4] == 4:
            straight_high = unique[0]
        elif unique == [14, 5, 4, 3, 2]:
            straight_high = 5

    if straight_high and is_flush:
        return (8, straight_high)
    if groups[0][1] == 4:
        return (7, groups[0][0], groups[1][0])
    if groups[0][1] == 3 and groups[1][1] == 2:
        return (6, groups[0][0], groups[1][0])
    if is_flush:
        return (5, *ranks)
    if straight_high:
        return (4, straight_high)
    if groups[0][1] == 3:
        return (3, *(r for r, _ in groups))
    if groups[0][1] == 2 and groups[1][1] == 2:
        return (2, *(r for r, _ in groups))
    if groups[0][1] == 2:
        return (1, *(r for r, _ in groups))
    return (0, *ranks)

def evaluate(cards: Iterable[Card]) -> HandRank:
    cards = tuple(cards)
    if not 5 <= len(cards) <= 7:
        raise ValueError(f"need 5-7 cards, got {len(cards)}")
    if len(set(cards)) != len(cards):
        raise ValueError("duplicate cards")
    return max(_rank5(combo) for combo in combinations(cards, 5))

def hand_name(rank: HandRank) -> str:
    return HAND_NAMES[rank[0]]
