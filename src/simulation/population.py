""" builds the population of accounts (bots and simulated humans) for a run """

import random
from dataclasses import dataclass

from bot.policy import BotV0, choose_action, estimate_equity
from engine import Decision
from engine.hand_log import PlayerLabel, new_player_id

class PlaceholderHuman:
    """ stand-in until simulated humans are ready
     same equity logic as the bot, but with its own thresholds and random think times """
    
    version = "placeholder_v0"

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.bet_equity = self.rng.uniform(0.50, 0.75) # each human plays a bit differently
        self.raise_equity = self.rng.uniform(0.60, 0.85)
        self.speed_ms = self.rng.uniform(800, 2500) # think time for simulated humans

    def act(self, obs, legal):
        eq = estimate_equity(obs, 100, self.rng)
        action = choose_action(eq, obs.to_call, obs.pot, legal, self.bet_equity, self.raise_equity)
        think_ms = self.speed_ms * self.rng.lognormvariate(0, 0.5)
        return Decision(action, think_ms)
    
# swap these when new versions exist
BOT_CLASS = BotV0
HUMAN_CLASS = PlaceholderHuman

@dataclass
class Account:
    player_id: str
    is_bot: bool
    player: object

    @property
    def label(self):
        kind = "bot" if self.is_bot else "human_sim"
        return PlayerLabel(self.player_id, kind, self.player.version)
    
def make_population(config):
    """ create config.n_players accounts, config.n_bots of them bots, fully seeded """
    rng = random.Random(config.seed)
    bot_slots = set(rng.sample(range(config.n_players), config.n_bots))

    accounts, used_ids = [], set()
    for i in range(config.n_players):
        player_id = new_player_id(rng)
        while player_id in used_ids:
            player_id = new_player_id(rng)
        used_ids.add(player_id)

        is_bot = i in bot_slots
        cls = BOT_CLASS if is_bot else HUMAN_CLASS
        accounts.append(Account(player_id, is_bot, cls(seed=rng.getrandbits(32))))
    return accounts