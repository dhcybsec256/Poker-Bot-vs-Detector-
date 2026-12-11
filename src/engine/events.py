""" 
Recording each step of a hand, Events with public=False hold hidden information (everyone's hole cards) and are never shown to players.
"""

from __future__ import annotations

from dataclasses import dataclass

from .actions import ActionType, Street
from .cards import Card

@dataclass(frozen=True)
class HandStarted:
    hand_id: int
    seed: int | None
    button: int
    num_players: int
    hole_cards: tuple[tuple[Card, ...], ...]  
    public = False

@dataclass(frozen=True)
class BlindPosted:
    seat: int
    amount: int
    public = True

@dataclass(frozen=True)
class ActionTaken:
    street: Street
    seat: int
    action: ActionType
    amount: int  
    pot_before: int
    think_ms: float
    public = True

@dataclass(frozen=True)
class BoardDealt:
    street: Street
    cards: tuple[Card, ...]  
    public = True

@dataclass(frozen=True)
class ShowdownReached:
    shown: dict[int, tuple[tuple[Card, ...], str]]
    public = True

@dataclass(frozen=True)
class HandEnded:
    winners: tuple[int, ...]
    pot: int
    net: tuple[int, ...] 
    public = True

Event = HandStarted | BlindPosted | ActionTaken | BoardDealt | ShowdownReached | HandEnded
