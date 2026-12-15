from collections import Counter
from dataclasses import replace

import pytest

from engine.hand_log import read_hands, read_labels
from simulation.config import SimConfig
from simulation.population import make_population
from simulation.run import run_simulation
from simulation.schedule import make_schedule

SMALL = SimConfig(name="test", seed=3, n_players=10, bot_share=0.2,
                  sessions_per_player=2, hands_per_session=10, hands_jitter=2)

# test config

def test_rejects_bad_settings():
    with pytest.raises(ValueError):
        SimConfig(name="x", seed=1, bot_share=1.5)
    with pytest.raises(ValueError):
        SimConfig(name="x", seed=1, hands_per_session=10, hands_jitter=10)

# test account population

def test_population_size_and_bot_count():
    accounts = make_population(SMALL)
    assert len(accounts) == 10
    assert sum(a.is_bot for a in accounts) == 2

def test_player_ids_unique():
    ids = [a.player_id for a in make_population(replace(SMALL, n_players=500))]
    assert len(set(ids)) == 500

def test_population_reproducible():
    a = make_population(SMALL)
    b = make_population(SMALL)
    assert [x.player_id for x in a] == [x.player_id for x in b]
    assert [x.is_bot for x in a] == [x.is_bot for x in b]

# test session scheduling

def test_everyone_plays_same_number_of_sessions():
    sessions = make_schedule(SMALL, make_population(SMALL))
    counts = Counter()
    for s in sessions:
        assert s.seat0.player_id != s.seat1.player_id # no player plays themselves
        counts.update([s.seat0.player_id, s.seat1.player_id])
    assert set(counts.values()) == {SMALL.sessions_per_player}

def test_session_lengths_within_jitter():
    for s in make_schedule(SMALL, make_population(SMALL)):
        assert abs(s.n_hands - SMALL.hands_per_session) <= SMALL.hands_jitter

# full run

def test_run_writes_logs_and_labels(tmp_path):
    out = run_simulation(replace(SMALL, out_dir=str(tmp_path)))
    logs = sorted(out.glob("*.jsonl"))
    assert len(logs) == 10
    assert (out / "config.json").exists()

    bots = {a.player_id for a in make_population(SMALL) if a.is_bot}
    for log in logs:
        labels = read_labels(log)["players"]
        for pid, info in labels.items():
            assert (info["type"] == "bot") == (pid in bots)
        hands = list(read_hands(log))
        assert all(sum(h["net"]) == 0 for h in hands)

def test_logs_hide_labels_from_detector(tmp_path):
    """The hand logs the detector reads must not reveal who is a bot."""
    out = run_simulation(replace(SMALL, out_dir=str(tmp_path)))
    text = next(out.glob("*.jsonl")).read_text()
    assert "bot" not in text and "human" not in text

def test_same_config_same_dataset(tmp_path):
    a = run_simulation(replace(SMALL, out_dir=str(tmp_path / "a")))
    b = run_simulation(replace(SMALL, out_dir=str(tmp_path / "b")))
    files = sorted(p.name for p in a.glob("r*"))
    assert files == sorted(p.name for p in b.glob("r*"))
    for name in files:
        assert (a / name).read_text() == (b / name).read_text(), name