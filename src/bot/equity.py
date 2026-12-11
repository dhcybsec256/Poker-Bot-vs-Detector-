import random
from treys import Card, Evaluator

RANKS = "23456789TJQKA"
SUITS = "shdc"
EVALUATOR = Evaluator()

# deck helper functions

def make_deck():
    """ return all 52 cards as treys integers """
    return [Card.new(r + s) for r in RANKS for s in SUITS]

def remaining_cards(known):
    """ return the deck minus any cards in 'known' """
    known_set = set(known)
    return [c for c in make_deck() if c not in known_set]

# not used anymore
def deal(cards, k, rng):
    """ draw k distinct random cards from 'cards' """
    return rng.sample(cards, k)

# game simulation

def simulate_once(hero, board, left, rng, opp_hole=None):
    """ play out one random completion, return 1 (win), 0.5 (tie), or 0 (loss)"""
    
    n_board_needed =  5 - len(board) # numnbers of cards that still need to come
    
    if opp_hole is None: #simulate a random hand for the opponent
        draw = rng.sample(left, 2 + n_board_needed)
        opp = draw[:2]
        full_board = board + draw[2:]

    else:
        opp = opp_hole # testing known cards
        full_board = board + rng.sample(left, n_board_needed)

    hero_score = EVALUATOR.evaluate(full_board, hero)
    opp_score = EVALUATOR.evaluate(full_board, opp)

    if hero_score < opp_score: # lower score = stronger hand
        return 1
    elif hero_score == opp_score:
        return 0.5
    else:
        return 0

# equity calculation

def equity(hero, board=None, n_samples=500, seed=None, opp_hole=None):
    """ estimate hero's probability of winning vs one random opponent hand """
    board = board or [] # calculations can use current board or preflop (empty board)
    rng = random.Random(seed)
    known = hero + board + (opp_hole or [])
    left = remaining_cards(known)

    total = 0.0
    for _ in range(n_samples):
        total += simulate_once(hero, board, left, rng, opp_hole)
    return total / n_samples # win probability / equity


if __name__ == "__main__":
    aa = [Card.new("As"), Card.new("Ah")]
    kk = [Card.new("Ks"), Card.new("Kd")]
    print("AA vs KK:", equity(aa, opp_hole=kk, n_samples=20000, seed=1))