import pytest
from treys import Card
from bot.equity import equity, remaining_cards

N = 20000 # big sample so the estimate is tight (standard error ≈ 0.3%)
TOL = 0.015    # allow ±1.5 percentage points (~5 standard errors)


def cards(*names):
    """Helper: cards("As", "Kd") -> list of treys cards."""
    return [Card.new(n) for n in names]


# --- Known preflop matchups ---

def test_aa_vs_kk():
    assert equity(cards("As", "Ah"), opp_hole=cards("Ks", "Kd"),
                  n_samples=N, seed=1) == pytest.approx(0.82, abs=TOL)


def test_aks_vs_qq():
    assert equity(cards("As", "Ks"), opp_hole=cards("Qh", "Qd"),
                  n_samples=N, seed=1) == pytest.approx(0.46, abs=TOL)


def test_72o_vs_aa():
    assert equity(cards("7c", "2d"), opp_hole=cards("As", "Ah"),
                  n_samples=N, seed=1) == pytest.approx(0.12, abs=TOL)


def test_aa_vs_random():
    assert equity(cards("As", "Ah"), n_samples=N, seed=1) == pytest.approx(0.852, abs=TOL)


# --- Logical properties ---

def test_symmetry():
    """My equity + your equity should be ~1."""
    a, b = cards("Jh", "Th"), cards("8s", "8d")
    total = (equity(a, opp_hole=b, n_samples=N, seed=1)
             + equity(b, opp_hole=a, n_samples=N, seed=2))
    assert total == pytest.approx(1.0, abs=TOL)


def test_same_seed_same_result():
    hand = cards("Qs", "Jd")
    assert equity(hand, n_samples=500, seed=7) == equity(hand, n_samples=500, seed=7)


def test_river_is_exact():
    """No cards left to come, so the result is certain."""
    board = cards("2c", "7d", "9h", "Js", "3c")
    win = equity(cards("Ah", "Ad"), board=board, opp_hole=cards("Kh", "Kd"), n_samples=50)
    assert win == 1.0


def test_split_pot():
    """Board is a royal flush, so both players play the board and tie."""
    board = cards("As", "Ks", "Qs", "Js", "Ts")
    tie = equity(cards("2c", "3d"), board=board, opp_hole=cards("4h", "5h"), n_samples=50)
    assert tie == 0.5


def test_known_cards_removed_from_deck():
    hero, opp = cards("As", "Ah"), cards("Ks", "Kd")
    left = remaining_cards(hero + opp)
    assert len(left) == 48
    assert not set(hero + opp) & set(left)   # no overlap