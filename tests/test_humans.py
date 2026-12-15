import random

import pytest

from engine import Card, HandEnded, Table
from engine.hand_log import hand_to_dict
from engine.stats import player_stats
from humans import ARCHETYPES, HumanPlayer, draw_params, hand_percentile

HANDS = 1000

def cards(text):
    return [Card.parse(t) for t in text.split()]

@pytest.fixture(scope="module")
def archetype_stats():
    stats = {}
    for i, arch in enumerate(ARCHETYPES):
        hero = HumanPlayer(arch, seed=10 + i, n_samples=30)
        opp = HumanPlayer("solid_regular", seed=50 + i, n_samples=30)
        records = [
            hand_to_dict(r, "m", 0, ["hero", "opp"])
            for r in Table([hero, opp], seed=i).play(HANDS)
        ]
        stats[arch] = player_stats(records)["hero"]
    return stats

def test_every_archetype_plays_1000_hands(archetype_stats):
    assert set(archetype_stats) == set(ARCHETYPES)
    assert all(s.hands == HANDS for s in archetype_stats.values())

def test_archetypes_differ_in_the_right_direction(archetype_stats):
    s = archetype_stats
    assert s["weak_tight"].vpip < s["solid_regular"].vpip < s["calling_station"].vpip
    assert s["solid_regular"].vpip < s["maniac"].vpip
    assert s["calling_station"].pfr < s["weak_tight"].pfr < s["solid_regular"].pfr < s["maniac"].pfr
    assert s["calling_station"].af < 1 < s["weak_tight"].af < s["maniac"].af
    assert s["solid_regular"].af < s["maniac"].af


def test_hand_percentile_order():
    assert hand_percentile(cards("As Ah")) > 0.99
    assert hand_percentile(cards("3c 2d")) < 0.01 
    assert hand_percentile(cards("7c 2d")) < 0.05
    assert hand_percentile(cards("Ks As")) > hand_percentile(cards("Kd Ac")) > hand_percentile(cards("9c 8d"))
    assert hand_percentile(cards("Td 9d")) == hand_percentile(cards("9s Ts")) 


@pytest.mark.parametrize("arch", list(ARCHETYPES))
def test_params_stay_inside_archetype_ranges(arch):
    for seed in range(50):
        params = draw_params(arch, random.Random(seed))
        for name, (lo, hi) in ARCHETYPES[arch].items():
            value = getattr(params, name)
            if name == "tilt_loss":
                lo, hi = round(lo), round(hi)
            assert lo <= value <= hi, (name, value)

def test_players_of_one_archetype_differ():
    a = HumanPlayer("maniac", seed=1).params
    b = HumanPlayer("maniac", seed=2).params
    assert a != b

def test_same_seed_same_player_and_hands():
    def run():
        players = [HumanPlayer("calling_station", seed=3, n_samples=20),
                   HumanPlayer("weak_tight", seed=4, n_samples=20)]
        return [r.events for r in Table(players, seed=5).play(50)]

    assert run() == run()

def test_unknown_archetype():
    with pytest.raises(ValueError):
        HumanPlayer("shark")

def test_tilt_after_big_loss_then_fades():
    player = HumanPlayer("solid_regular", seed=1)

    class FakeObs:
        def __init__(self, net):
            self.seat = 0
            self.history = (HandEnded(winners=(1,), pot=0, net=(net, -net)),)

    player.hand_over(FakeObs(-100))
    assert player.tilt == 1.0
    player.hand_over(FakeObs(+5))
    assert 0 < player.tilt < 1.0
    for _ in range(40):
        player.hand_over(FakeObs(+5))
    assert player.tilt < 0.01

def test_engine_calls_hand_over_every_hand():
    player = HumanPlayer("solid_regular", seed=1, n_samples=20)
    calls = []
    original = player.hand_over
    player.hand_over = lambda obs: (calls.append(obs.hand_id), original(obs))
    list(Table([player, HumanPlayer("maniac", seed=2, n_samples=20)], seed=1).play(25))
    assert calls == list(range(25))
