"""
Turns engine hands into the JSON Lines log format in docs/log_format.md,
and reads those logs back.
"""

from __future__ import annotations

import json
import random
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Sequence

from .events import ActionTaken, BlindPosted, BoardDealt, HandStarted, ShowdownReached
from .state import HandResult

SCHEMA_VERSION = "1.0"

@dataclass(frozen=True)
class PlayerLabel:
    player_id: str
    type: str  # "bot" or "human_sim"
    version: str  # e.g. "bot_v0"

def new_player_id(rng: random.Random | None = None) -> str:
    if rng is None:
        return "p_" + secrets.token_hex(3)
    return f"p_{rng.getrandbits(24):06x}"

def hand_to_dict(
    result: HandResult, match_id: str, round_num: int, player_ids: Sequence[str]
) -> dict[str, Any]:
    if len(player_ids) != len(result.net):
        raise ValueError(f"{len(player_ids)} player ids for a {len(result.net)}-player hand")

    hole_cards: list[list[str]] = []
    blinds: list[int] = []
    actions: list[dict[str, Any]] = []
    board: list[str] = []
    showdown: list[dict[str, Any]] = []

    for event in result.events:
        if isinstance(event, HandStarted):
            hole_cards = [[str(c) for c in hand] for hand in event.hole_cards]
        elif isinstance(event, BlindPosted):
            blinds.append(event.amount)
        elif isinstance(event, ActionTaken):
            actions.append({
                "street": event.street.name.lower(),
                "seat": event.seat,
                "action": event.action.value,
                "amount": event.amount,
                "pot_before": event.pot_before,
                "think_ms": round(event.think_ms),
            })
        elif isinstance(event, BoardDealt):
            board.extend(str(c) for c in event.cards)
        elif isinstance(event, ShowdownReached):
            showdown = [
                {"seat": seat, "cards": [str(c) for c in cards], "hand": name}
                for seat, (cards, name) in sorted(event.shown.items())
            ]

    return {
        "schema_version": SCHEMA_VERSION,
        "match_id": match_id,
        "round": round_num,
        "hand_id": result.hand_id,
        "seed": result.seed,
        "players": [{"seat": s, "player_id": pid} for s, pid in enumerate(player_ids)],
        "button": result.button,
        "blinds": {"small": blinds[0], "big": blinds[1]},
        "actions": actions,
        "board": board,
        "showdown": showdown,
        "winners": list(result.winners),
        "pot": result.pot,
        "net": list(result.net),
        "private": {"hole_cards": hole_cards},
    }

def labels_path(log_path: str | Path) -> Path:
    path = Path(log_path)
    return path.with_name(path.name.removesuffix(".jsonl") + ".labels.json")

class MatchLog:
    def __init__(
        self,
        path: str | Path,
        match_id: str,
        round_num: int,
        players: Sequence[PlayerLabel],
    ) -> None:
        self.path = Path(path)
        if self.path.suffix != ".jsonl":
            raise ValueError("log file must end in .jsonl")
        self.match_id = match_id
        self.round_num = round_num
        self.players = list(players)
        self.hands_written = 0

        self.path.parent.mkdir(parents=True, exist_ok=True)
        labels = {
            "match_id": match_id,
            "players": {p.player_id: {"type": p.type, "version": p.version} for p in self.players},
        }
        labels_path(self.path).write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")
        self._file = self.path.open("w", encoding="utf-8")

    def write(self, result: HandResult) -> None:
        record = hand_to_dict(
            result, self.match_id, self.round_num, [p.player_id for p in self.players]
        )
        self._file.write(json.dumps(record, separators=(",", ":")) + "\n")
        self.hands_written += 1

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> "MatchLog":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

def read_hands(path: str | Path, include_private: bool = False) -> Iterator[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("schema_version") != SCHEMA_VERSION:
                raise ValueError(
                    f"{path}:{line_number}: schema_version {record.get('schema_version')!r}, "
                    f"expected {SCHEMA_VERSION!r}"
                )
            if not include_private:
                record.pop("private", None)
            yield record

def read_labels(log_path: str | Path) -> dict[str, Any]:
    return json.loads(labels_path(log_path).read_text(encoding="utf-8"))
