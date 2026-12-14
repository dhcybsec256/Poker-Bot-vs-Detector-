import random

import pytest

from engine import (
    ActionType,
    Decision,
    GameConfig,
    HandStarted,
    IllegalActionError,
    ShowdownReached,
    Street,
    Table,
    evaluate,
    hand_name,
    parse_cards,
    play_hand,
)
from engine.state import HandState

class RandomPlayer:
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def act(self, obs, legal):
        return Decision(self.rng.choice(legal), self.rng.uniform(200, 3000))

class CallingStation:
    def act(self, obs, legal):
        return ActionType.CALL if ActionType.CALL in legal else ActionType.CHECK

def E(text):
    return evaluate(parse_cards(text))

def test_hand_categories_in_order():
    hands = [
        "As Ks Qs Js Ts",  # straight flush
        "9h 9d 9c 9s 2d",  # four of a kind
        "Kh Kd Kc 2s 2d",  # full house
        "2h 7h 9h Jh Kh",  # flush
        "5c 4d 3h 2s Ad",  # straight (wheel)
        "Qh Qd Qc 2s 3d",  # three of a kind
        "Qh Qd 3c 3s 2d",  # two pair
        "Ah Ad 7c 6s 2d",  # pair
        "Ah Kd 7c 6s 2d",  # high card
    ]
    ranks = [E(h) for h in hands]
    assert ranks == sorted(ranks, reverse=True)
    assert len(set(r[0] for r in ranks)) == 9

def test_kickers_and_ties():
    assert E("Qh Qd 3c 3s Ad") > E("Qh Qd 3c 3s Kd")
    assert E("6c 5d 4h 3s 2d") > E("5c 4d 3h 2s Ad")  
    assert E("Ah Kh 2c 2d 7s 9s Jd") == E("Ad Kd 2c 2d 7s 9s Jd")  

def test_best_five_of_seven():
    assert hand_name(E("As 2s 3s 4s 5s 9d Kc")) == "straight flush"
    assert E("Ah Ad Ac Kd Kc Ks 2d") == (6, 14, 13)  

def test_heads_up_blinds_and_order():
    st = HandState(2, 0, GameConfig(), random.Random(1))
    assert st.contributed == [1, 2]
    assert st.to_act == 0 
    st.apply(ActionType.CALL)
    assert st.to_act == 1  
    assert st.legal_actions() == [ActionType.CHECK, ActionType.RAISE]
    st.apply(ActionType.CHECK)
    assert st.street == Street.FLOP and len(st.board) == 3
    assert st.to_act == 1 

def test_raise_cap():
    st = HandState(2, 0, GameConfig(), random.Random(1))
    st.apply(ActionType.RAISE) 
    st.apply(ActionType.RAISE)  
    st.apply(ActionType.RAISE)  
    assert ActionType.RAISE not in st.legal_actions()
    with pytest.raises(IllegalActionError):
        st.apply(ActionType.RAISE)

def test_turn_and_river_use_big_bet():
    st = HandState(2, 0, GameConfig(), random.Random(1))
    st.apply(ActionType.CALL)
    st.apply(ActionType.CHECK)  
    st.apply(ActionType.CHECK)
    st.apply(ActionType.CHECK)  
    assert st.street == Street.TURN
    st.apply(ActionType.BET)
    assert st.current_bet == 4

def test_showdown_reached_when_nobody_folds():
    result = play_hand([CallingStation(), CallingStation()], seed=5)
    assert any(isinstance(e, ShowdownReached) for e in result.events)

def test_players_never_see_hole_cards_of_others():
    seen = []
    class Spy(CallingStation):
        def act(self, obs, legal):
            seen.extend(obs.history)
            return super().act(obs, legal)

    play_hand([Spy(), Spy()], seed=3)
    assert seen and not any(isinstance(e, HandStarted) for e in seen)

def test_1000_random_hands_conserve_chips():
    table = Table([RandomPlayer(1), RandomPlayer(2)], seed=7)
    for result in table.play(1000):
        assert sum(result.net) == 0
        assert all(-x <= GameConfig().max_commitment for x in result.net)

def test_button_alternates():
    table = Table([CallingStation(), CallingStation()], seed=1)
    assert [r.button for r in table.play(4)] == [0, 1, 0, 1]

def test_same_seed_same_hands():
    def run():
        return [r.events for r in Table([RandomPlayer(1), RandomPlayer(2)], seed=99).play(200)]

    assert run() == run()
