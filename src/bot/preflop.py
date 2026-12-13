from treys import Card
import json
from pathlib import Path
from bot.equity import equity

RANKS = "23456789TJQKA"
TABLE_PATH = Path(__file__).parent / "preflop_equity.json"

def hand_key(hole):
    """ turn two hole cards into their hand type, e.g. 'AKs', 'AKo', '77' """
    
    c1, c2 = hole
    r1, r2 = Card.get_rank_int(c1), Card.get_rank_int(c2)

    # put the higher ranked card first so identical hands get the same key
    if r1 < r2:
        r1, r2 = r2, r1
        c1, c2 = c2, c1

    high, low = RANKS[r1], RANKS[r2]

    if r1 == r2:
        return high + low # pairs like '77'
    
    suited = Card.get_suit_int(c1) == Card.get_suit_int(c2)
    return high + low + ("s" if suited else "o") # show whether cards are suited off suit

def all_hand_keys():
    """ return all hand types, strongest hands rank first """
    keys = []

    for i in range(12, -1, -1): # h ighest card: A (12) down to 2 (0)
        for j in range(i, -1, -1): # low cards have the same rank or lower
            high, low = RANKS[i], RANKS[j]
            if i == j:
                keys.append(high + low)
            else:
                keys.append(high + low + "s") # suited
                keys.append(high + low + "o") # offsuit
    return keys

def example_hole(key):
    """ return one concrete hand for a type e.g. 'AKs' -> ['As', 'Ks'] """
    high, low = key[0], key[1]

    if len(key) == 2: # pair
        return [Card.new(high + "s"), Card.new(low + "h")]
    if key[2] == "s": # suited
        return [Card.new(high + "s"), Card.new(low + "s")]
    return [Card.new(high + "s"), Card.new(low + "h")] # offsuit

def build_table(n_samples=50000, seed=0):
    """ compute preflop equity vs a random hand for all 169 types """
    table = {}
    keys = all_hand_keys()
    for i, key in enumerate(keys):
        table[key] = round(equity(example_hole(key), n_samples=n_samples, seed=seed + i), 4)
        print(f"{i + 1}/{len(keys)} {key}: {table[key]}")
    return table

def save_table(table, path=TABLE_PATH):
    with open(path, "w") as f:
        json.dump(table, f, indent=2)

_TABLE = None

def load_table(path=TABLE_PATH):
    with open(path) as f:
        return json.load(f)
    
def preflop_equity(hole):
    """ instant preflop equity vs a random hand, from the precomputed table """
    global _TABLE
    if _TABLE is None: # load the file for the first time
        _TABLE = load_table()
    return _TABLE[hand_key(hole)]

if __name__ == "__main__":
    # rebuild the preflop table. run form the repo root:
    # PYTHONPATH=src python src/bot/preflop.py
    table = build_table()
    save_table(table)
    print("saved to", TABLE_PATH)