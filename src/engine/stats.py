"""
Player stats (VPIP, PFR, AF) from hand-log records
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable

AGGRESSIVE = ("bet", "raise")

@dataclass
class PlayerStats:
    hands: int = 0
    vpip_hands: int = 0  
    pfr_hands: int = 0 
    postflop_aggressive: int = 0  
    postflop_calls: int = 0

    @property
    def vpip(self) -> float:
        return self.vpip_hands / self.hands if self.hands else 0.0

    @property
    def pfr(self) -> float:
        return self.pfr_hands / self.hands if self.hands else 0.0

    @property
    def af(self) -> float:
        if self.postflop_calls == 0:
            return float("inf") if self.postflop_aggressive else 0.0
        return self.postflop_aggressive / self.postflop_calls

    def __str__(self) -> str:
        return f"hands={self.hands} VPIP={self.vpip:.1%} PFR={self.pfr:.1%} AF={self.af:.2f}"

def player_stats(hands: Iterable[dict[str, Any]]) -> dict[str, PlayerStats]:
    stats: dict[str, PlayerStats] = defaultdict(PlayerStats)
    for hand in hands:
        seat_to_id = {p["seat"]: p["player_id"] for p in hand["players"]}
        vpip: set[int] = set()
        pfr: set[int] = set()
        for a in hand["actions"]:
            s = stats[seat_to_id[a["seat"]]]
            if a["street"] == "preflop":
                if a["action"] in ("call", "raise"):
                    vpip.add(a["seat"])
                if a["action"] == "raise":
                    pfr.add(a["seat"])
            elif a["action"] in AGGRESSIVE:
                s.postflop_aggressive += 1
            elif a["action"] == "call":
                s.postflop_calls += 1
        for seat, pid in seat_to_id.items():
            s = stats[pid]
            s.hands += 1
            s.vpip_hands += seat in vpip
            s.pfr_hands += seat in pfr
    return dict(stats)
