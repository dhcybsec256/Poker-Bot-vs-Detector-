''' settings for one simulation, loaded from a json file '''

import json
from dataclasses import dataclass

@dataclass(frozen=True)
class SimConfig:
    name: str
    seed: int
    round_num: int = 0 # arms race round
    n_players: int = 100 # accounts in population
    bot_share: float = 0.10 # fraction of players that are bots
    sessions_per_player: int = 10 
    hands_per_session: int = 200
    hands_jitter: int = 50 # session lengths can vary by up to +/- this
    out_dir: str = "logs"

    def __post_init__(self):
        if not 0 <= self.bot_share <= 1:
            raise ValueError("bot_share must be between 0 and 1")
        if self.n_players < 2:
            raise ValueError("need at least 2 players")
        if not 0 <= self.hands_jitter < self.hands_per_session:
            raise ValueError("hands_jitter must be smaller than hands_per_session")
        
    @property
    def n_bots(self):
        return round(self.n_players * self.bot_share)
    
def load_config(path):
    """ read a json config file into sim config"""
    with open(path) as f:
        return SimConfig(**json.load(f))
    
