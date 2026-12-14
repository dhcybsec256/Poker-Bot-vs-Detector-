import random
import pytest
from engine import ActionType as A, Decision, GameConfig, HandState, Street, Table
from bot.policy import BotV0, choose_action, estimate_equity, pot_odds, to_treys
from bot.preflop import preflop_equity

FACING_BET = [A.FOLD, A.CALL, A.RAISE]
NO_BET = [A.CHECK, A.BET]

class RandomPlayer:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def act(self, obs, legal):
        return Decision(self.rng.choice(legal), 1000.0)

# testing pot odds works
def test_pot_odds():
    assert pot_odds(0, 10) == 0.0
    assert pot_odds(2, 4) == pytest.approx(1 / 3)
    assert pot_odds(4, 12) == pytest.approx(0.25)

# testing decision logic works

def test_strong_hand_bets_when_unopened():
    assert choose_action(0.85, 0, 4, NO_BET) == A.BET

def test_weak_hand_checks_when_unopened():
    assert choose_action(0.40, 0, 4, NO_BET) == A.CHECK

def test_strong_hand_raises_facing_bet():
    assert choose_action(0.85, 2, 4, FACING_BET) == A.RAISE

def test_calls_when_equity_beats_pot_odds():
    assert choose_action(0.40, 2, 4, FACING_BET) == A.CALL

def test_folds_when_equity_below_pot_odds():
    assert choose_action(0.20, 2, 4, FACING_BET) == A.FOLD

def test_calls_instead_of_raising_at_cap():
    assert choose_action(0.85, 2, 4, [A.FOLD, A.CALL]) == A.CALL

def test_big_blind_option_uses_raise():
    """ preflop BB with nothing to call: legal is [CHECK, RAISE], not BET """
    assert choose_action(0.85, 0, 4, [A.CHECK, A.RAISE]) == A.RAISE

def test_never_folds_when_checking_is_free():
    for eq in (0.0, 0.1, 0.3, 0.5):
        assert choose_action(eq, 0, 4, NO_BET) != A.FOLD

# check equity from engine observations

def test_preflop_uses_table():
    state = HandState(2, 0, GameConfig(), random.Random(42))
    obs = state.observation(state.to_act)
    assert obs.street is Street.PREFLOP
    assert estimate_equity(obs, 300, random.Random(0)) == preflop_equity(to_treys(obs.hole_cards))

def test_postflop_equity_is_a_probability():
    state = HandState(2, 0, GameConfig(), random.Random(42))
    while state.street is Street.PREFLOP:
        state.apply(state.legal_actions()[1])
    obs = state.observation(state.to_act)
    eq = estimate_equity(obs, 300, random.Random(0))
    assert 0.0 <= eq <= 1.0

# check that the bot can play through the engine

def test_bot_plays_through_engine():
    """ 200 hands with no illegal actions; constant think time """
    table = Table([BotV0(seed=1), RandomPlayer(seed=2)], seed=7)
    for hand in table.play(200):
        assert sum(hand.net) == 0
        for e in hand.events:
            if getattr(e, "seat", None) == 0 and hasattr(e, "think_ms"):
                assert e.think_ms == 150.0

def test_same_seeds_same_results():
    def run():
        table = Table([BotV0(seed=1), RandomPlayer(seed=2)], seed=7)
        return [hand.net for hand in table.play(100)]
    assert run() == run()

def test_beats_random_player():
    table = Table([BotV0(seed=1), RandomPlayer(seed=2)], seed=7)
    net = sum(hand.net[0] for hand in table.play(300))
    assert net > 0