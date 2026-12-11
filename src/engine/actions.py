"""
Actions, streets and the decision a player returns
"""

from __future__ import annotations

from enum import Enum, IntEnum
from typing import NamedTuple

class Street(IntEnum):
    PREFLOP = 0
    FLOP = 1
    TURN = 2
    RIVER = 3

class ActionType(str, Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"

class Decision(NamedTuple):
    action: ActionType
    think_ms: float = 0.0

class IllegalActionError(ValueError):
    pass
