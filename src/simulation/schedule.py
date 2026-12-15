""" decides who plays whom - pairs accounts into sessions """

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Session:
    match_id: str
    seat0: object
    seat1: object
    n_hands: int
    seed: int


def make_schedule(config, accounts):
    """ each 'wave', shuffle everyone and pair them off, so every account plays
    sessions_per_player sessions (one sits out per wave if the count is odd) """
    rng = random.Random(f"{config.seed}-schedule")
    sessions = []
    for _ in range(config.sessions_per_player):
        order = accounts[:]
        rng.shuffle(order)
        for a, b in zip(order[0::2], order[1::2]):
            n_hands = config.hands_per_session + rng.randint(-config.hands_jitter,
                                                             config.hands_jitter)
            match_id = f"r{config.round_num}_m{len(sessions):04d}"
            sessions.append(Session(match_id, a, b, n_hands, rng.getrandbits(32)))
    return sessions