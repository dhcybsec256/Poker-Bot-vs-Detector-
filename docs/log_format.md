## Files

Logs are [JSON Lines](https://jsonlines.org/): one JSON object per line, one
line per hand. One file per match (a run of hands between the same two players).

## One hand (one line)
```json
{
  "schema_version": "1.0",
  "match_id": "r0_m0001",
  "round": 0,
  "hand_id": 0,
  "seed": 7,
  "players": [
    {"seat": 0, "player_id": "p_3f9a"},
    {"seat": 1, "player_id": "p_81c2"}
  ],
  "button": 0,
  "blinds": {"small": 1, "big": 2},
  "actions": [
    {"street": "preflop", "seat": 0, "action": "raise", "amount": 3, "pot_before": 3,  "think_ms": 388},
    {"street": "preflop", "seat": 1, "action": "raise", "amount": 4, "pot_before": 6,  "think_ms": 1931},
    {"street": "preflop", "seat": 0, "action": "call",  "amount": 2, "pot_before": 10, "think_ms": 1861},
    {"street": "flop",    "seat": 1, "action": "check", "amount": 0, "pot_before": 12, "think_ms": 1743},
    {"street": "flop",    "seat": 0, "action": "check", "amount": 0, "pot_before": 12, "think_ms": 1549},
    {"street": "turn",    "seat": 1, "action": "bet",   "amount": 4, "pot_before": 12, "think_ms": 1472},
    {"street": "turn",    "seat": 0, "action": "call",  "amount": 4, "pot_before": 16, "think_ms": 2524},
    {"street": "river",   "seat": 1, "action": "check", "amount": 0, "pot_before": 20, "think_ms": 685},
    {"street": "river",   "seat": 0, "action": "check", "amount": 0, "pot_before": 20, "think_ms": 393}
  ],
  "board": ["Kc", "2c", "8d", "Ks", "Tc"],
  "showdown": [
    {"seat": 0, "cards": ["6d", "2s"], "hand": "two pair"},
    {"seat": 1, "cards": ["7h", "Qc"], "hand": "pair"}
  ],
  "winners": [0],
  "pot": 20,
  "net": [10, -10],
  "private": {
    "hole_cards": [["6d", "2s"], ["7h", "Qc"]]
  }
}
```

## Fields

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | Format version, `"1.0"` |
| `match_id` | string | `r<round>_m<match number>` |
| `round` | int | Arms-race round (0, 1, 2, ...) |
| `hand_id` | int | Hand number within the match, from 0 |
| `seed` | int | Seed that dealt this hand; replays it exactly |
| `players` | list | Seat number and anonymous `player_id` for each seat |
| `button` | int | Seat on the button (posts the small blind, acts first preflop) |
| `blinds` | object | Blind sizes for the hand |
| `actions` | list | Every decision in order (blinds are not actions) |
| `actions[].street` | string | `preflop` / `flop` / `turn` / `river` |
| `actions[].action` | string | `fold` / `check` / `call` / `bet` / `raise` |
| `actions[].amount` | int | Chips this action put in |
| `actions[].pot_before` | int | Pot just before the action |
| `actions[].think_ms` | int | Simulated decision time in milliseconds, rounded |
| `board` | list | Board cards dealt (0, 3, 4 or 5), in order |
| `showdown` | list | Cards shown at showdown; empty if someone folded |
| `winners` | list | Seats that won the pot |
| `pot` | int | Final pot |
| `net` | list | Chips won (+) or lost (-) by each seat; sums to 0 |
| `private` | object | Hidden information, for analysis only |

## Labels file

```json
{
  "match_id": "r0_m0001",
  "players": {
    "p_3f9a": {"type": "bot", "version": "bot_v0"},
    "p_81c2": {"type": "human_sim", "version": "human_v0"}
  }
}
```
