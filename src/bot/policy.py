import random
from treys import Card as TreysCard
from bot.equity import equity
from bot.preflop import preflop_equity
from engine import Street, ActionType, Decision

BET_EQUITY = 0.6 # bet / raise when nobody has bet and equity is at least this
RAISE_EQUITY = 0.7 # raise when facing a bet an equity is at least this

def to_treys(cards):
    """ convert engine cards (e.g. card(rank=14, suit='s')) to treys cards """
    return [TreysCard.new(str(c)) for c in cards]

def estimate_equity(obs, n_samples, rng):
    """ bot's equity vs a random hand """
    hole = to_treys(obs.hole_cards)
    if obs.street is Street.PREFLOP:
        return preflop_equity(hole)
    board = to_treys(obs.board)
    return equity(hole, board=board, n_samples=n_samples, seed=rng.getrandbits(32)) # each equity call gets a fresh random number as its seed

def pot_odds(to_call, pot):
    ''' share of the final pot that player is paying to call '''
    if to_call == 0:
        return 0.0
    return to_call / (pot + to_call)

def choose_action(eq, to_call, pot, legal, bet_equity=BET_EQUITY, raise_equity=RAISE_EQUITY):
    """ pick fold / check / call / bet / raise from equity and pot odds"""
    # the 'aggressive' action is called BET if nobody has bet yet, otherwise RAISE
    aggressive = ActionType.BET if ActionType.BET in legal else ActionType.RAISE

    if to_call == 0:
        if eq >= bet_equity and aggressive in legal:
            return aggressive
        return ActionType.CHECK
    
    if eq >= raise_equity and ActionType.RAISE in legal:
        return ActionType.RAISE
    if eq >= pot_odds(to_call, pot):
        return ActionType.CALL
    return ActionType.FOLD

class BotV0:
    ''' naive bot: equity vs pot odds, constant decision time '''
    version = "bot_v0"

    def __init__(self, seed=None, n_samples=300, think_ms=150.0):
        self.rng = random.Random(seed)
        self.n_samples = n_samples
        self.think_ms = think_ms

    def act(self, obs, legal):
        eq = estimate_equity(obs, self.n_samples, self.rng)
        action = choose_action(eq, obs.to_call, obs.pot, legal)
        return Decision(action, self.think_ms)

if __name__ == "__main__":
    import time
    from engine import Table

    class RandomPlayer:
        def __init__(self, seed=None):
            self.rng = random.Random(seed)

        def act(self, obs, legal):
            return Decision(self.rng.choice(legal), 1000.0)

    table = Table([BotV0(seed=1), RandomPlayer(seed=2)], seed=7)
    bb = table.config.big_blind

    start = time.perf_counter()
    net = 0
    for hand in table.play(1000):
        net += hand.net[0] # seat 0 is the bot
    secs = time.perf_counter() - start

    print(f"bot net: {net} chips = {net / bb / 1000 * 100:.1f} bb/100  ({secs:.1f}s)")