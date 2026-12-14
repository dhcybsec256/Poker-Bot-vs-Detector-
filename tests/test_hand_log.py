import json
import random
import re
from pathlib import Path

from engine import Decision, Table, play_hand
from engine.hand_log import (
    MatchLog,
    PlayerLabel,
    hand_to_dict,
    labels_path,
    new_player_id,
    read_hands,
    read_labels,
)

DOC = Path(__file__).resolve().parents[1] / "docs" / "log_format.md"

class RandomPlayer:
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def act(self, obs, legal):
        return Decision(self.rng.choice(legal), self.rng.uniform(300, 3000))

def write_match(path, seed, hands=1000):
    rng = random.Random(seed)
    players = [
        PlayerLabel(new_player_id(rng), "bot", "bot_v0"),
        PlayerLabel(new_player_id(rng), "human_sim", "human_v0"),
    ]
    with MatchLog(path, "r0_m0001", 0, players) as log:
        for result in Table([RandomPlayer(seed + 1), RandomPlayer(seed + 2)], seed=seed).play(hands):
            log.write(result)
    return players

def test_matches_example_in_docs():
    example = json.loads(
        re.search(r"## One hand.*?```json\n(.*?)```", DOC.read_text(encoding="utf-8"), re.S).group(1)
    )
    result = play_hand([RandomPlayer(10), RandomPlayer(1010)], seed=7)
    assert hand_to_dict(result, "r0_m0001", 0, ["p_3f9a", "p_81c2"]) == example

def test_same_seed_gives_identical_log(tmp_path):
    a, b, c = tmp_path / "a.jsonl", tmp_path / "b.jsonl", tmp_path / "c.jsonl"
    write_match(a, seed=1)
    write_match(b, seed=1)
    write_match(c, seed=2)
    assert a.read_bytes() == b.read_bytes()
    assert labels_path(a).read_bytes() == labels_path(b).read_bytes()
    assert a.read_bytes() != c.read_bytes()

def test_1000_hand_match_is_valid(tmp_path):
    path = tmp_path / "round_0" / "match_0001.jsonl"
    write_match(path, seed=5)
    hands = list(read_hands(path, include_private=True))
    assert len(hands) == 1000
    for h in hands:
        assert sum(h["net"]) == 0
        blinds = h["blinds"]["small"] + h["blinds"]["big"]
        assert sum(a["amount"] for a in h["actions"]) + blinds == h["pot"]
        assert len(h["board"]) in (0, 3, 4, 5)
        assert all(isinstance(a["think_ms"], int) for a in h["actions"])
        assert len(h["private"]["hole_cards"]) == 2
        folded = any(a["action"] == "fold" for a in h["actions"])
        assert bool(h["showdown"]) == (not folded)

def test_detector_view_hides_private_and_labels(tmp_path):
    path = tmp_path / "match_0001.jsonl"
    players = write_match(path, seed=3, hands=50)
    assert all("private" not in h for h in read_hands(path))
    assert "human_sim" not in path.read_text()  
    labels = read_labels(path)
    assert labels["players"][players[0].player_id]["type"] == "bot"
    assert labels_path(path).name == "match_0001.labels.json"

def test_seeded_player_ids():
    assert new_player_id(random.Random(1)) == new_player_id(random.Random(1))
    assert re.fullmatch(r"p_[0-9a-f]{6}", new_player_id(random.Random(1)))
    assert re.fullmatch(r"p_[0-9a-f]{6}", new_player_id())
