import time
import pytest
from treys import Card
from bot.equity import equity
from bot.preflop import (all_hand_keys, example_hole, hand_key,
                         load_table, preflop_equity)


def cards(*names):
    return [Card.new(n) for n in names]

# hand key and list of hand types

def test_169_unique_keys():
    keys = all_hand_keys()
    assert len(keys) == 169
    assert len(set(keys)) == 169 # no dupes

def test_round_trip_all_keys():
    """ name -> cards -> name gives back the same name, for every type """
    for key in all_hand_keys():
        assert hand_key(example_hole(key)) == key

def test_hand_key_ignores_order_and_which_suits():
    assert hand_key(cards("As", "Ks")) == hand_key(cards("Kh", "Ah")) == "AKs"
    assert hand_key(cards("As", "Kd")) == hand_key(cards("Kc", "Ah")) == "AKo"
    assert hand_key(cards("7h", "7c")) == "77"


# the saved preflop table

def test_table_has_every_hand():
    table = load_table()
    assert set(table) == set(all_hand_keys())

def test_table_loads_under_1s():
    start = time.perf_counter()
    load_table()
    assert time.perf_counter() - start < 1.0

def test_strongest_and_weakest():
    table = load_table()
    assert max(table, key=table.get) == "AA"
    assert min(table, key=table.get) == "32o"

def test_suited_beats_offsuit():
    """ same ranks, suited is always worth more """
    table = load_table()
    for key in all_hand_keys():
        if key.endswith("s"):
            assert table[key] > table[key[:2] + "o"], key


def test_table_matches_equity():
    """ looked-up values agree with running equity() directly """
    for hole in [cards("Ah", "Ad"), cards("9c", "8c"), cards("Jd", "4s")]:
        direct = equity(hole, n_samples=20000, seed=99)
        assert preflop_equity(hole) == pytest.approx(direct, abs=0.015)