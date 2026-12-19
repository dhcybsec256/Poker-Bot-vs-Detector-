import random
import statistics

import pytest

from engine import ActionTaken, ActionType, GameConfig, Street, Table
from engine.state import HandState
from humans import TIMING_RANGES, HumanPlayer, TimingModel, draw_timing
from humans.timing import CAP_MS, FLOOR_MS, TimingParams

N = 4000

def obs_at(street=Street.PREFLOP, facing_bet=False, hand_id=0):
    """A real observation, moved to the street and situation we want."""
    state = HandState(2, 0, GameConfig(), random.Random(1), hand_id=hand_id)
    obs = state.observation(state.to_act)
    return obs.__class__(**{**obs.__dict__, "street": street, "to_call": 2 if facing_bet else 0})

def median_ms(model, obs, closeness=0.0, tilt=0.0, seed=0):
    rng = random.Random(seed)
    return statistics.median(
        model.think_ms(rng, obs, ActionType.CALL, closeness, tilt) for _ in range(N)
    )

@pytest.fixture
def model():
    return TimingModel(draw_timing("solid_regular", random.Random(1)))

def test_times_stay_between_floor_and_cap(model):
    rng = random.Random(0)
    times = [model.think_ms(rng, obs_at(Street.RIVER, True, 500), ActionType.CALL, 1.0)
             for _ in range(N)]
    assert min(times) >= FLOOR_MS
    assert max(times) <= CAP_MS

def test_harder_decisions_take_longer(model):
    easy = median_ms(model, obs_at(Street.PREFLOP))
    river = median_ms(model, obs_at(Street.RIVER))
    facing = median_ms(model, obs_at(Street.PREFLOP, facing_bet=True))
    close = median_ms(model, obs_at(Street.PREFLOP), closeness=1.0)
    assert easy < river and easy < facing and easy < close

def test_fatigue_slows_later_hands(model):
    assert median_ms(model, obs_at(hand_id=0)) < median_ms(model, obs_at(hand_id=250))

def test_tilt_speeds_up(model):
    assert median_ms(model, obs_at(), tilt=1.0) < median_ms(model, obs_at())

def test_long_pauses_happen_at_roughly_the_set_rate():
    params = TimingParams(1000, 0.3, 0, 0, 0, 0, pause_chance=0.05, pause_median_ms=10_000)
    rng = random.Random(0)
    times = [TimingModel(params).think_ms(rng, obs_at(), ActionType.CALL) for _ in range(N)]
    long_share = sum(t > 5000 for t in times) / N
    assert 0.03 < long_share < 0.07

def test_archetype_speeds_differ():
    def typical(arch):
        return statistics.median(draw_timing(arch, random.Random(s)).median_ms for s in range(200))

    assert typical("maniac") < typical("solid_regular") < typical("weak_tight")

@pytest.mark.parametrize("arch", list(TIMING_RANGES))
def test_timing_params_inside_ranges(arch):
    for seed in range(50):
        params = draw_timing(arch, random.Random(seed))
        for name, (lo, hi) in TIMING_RANGES[arch].items():
            assert lo <= getattr(params, name) <= hi

def test_humans_use_timing_in_real_hands():
    players = [HumanPlayer("weak_tight", seed=1, n_samples=20), HumanPlayer("maniac", seed=2, n_samples=20)]
    times = [e.think_ms for r in Table(players, seed=3).play(100)
             for e in r.events if isinstance(e, ActionTaken)]
    assert len(set(round(t) for t in times)) > len(times) * 0.9  
    assert all(FLOOR_MS <= t <= CAP_MS for t in times)

def test_timing_does_not_change_decisions():
    def actions(timing):
        players = [HumanPlayer("solid_regular", seed=1, n_samples=20, timing=timing),
                   HumanPlayer("calling_station", seed=2, n_samples=20)]
        return [(e.seat, e.action) for r in Table(players, seed=4).play(100)
                for e in r.events if isinstance(e, ActionTaken)]

    slow = TimingModel(TimingParams(5000, 0.1, 0, 0, 0, 0, 0, 1))
    fast = TimingModel(TimingParams(100, 0.1, 0, 0, 0, 0, 0, 1))
    assert actions(slow) == actions(fast)
