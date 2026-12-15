import random
from engine import *

class RandomPlayer:
    def __init__(self, seed): self.rng = random.Random(seed)
    def act(self, obs, legal):
        return Decision(self.rng.choice(legal), self.rng.uniform(300, 3000))

result = play_hand([RandomPlayer(10), RandomPlayer(1010)], seed=7)
for event in result.events:
    print(event)
print("net chips:", result.net)
