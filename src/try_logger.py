import random
from engine import Decision, Table
from engine.hand_log import MatchLog, PlayerLabel, new_player_id, read_hands, read_labels

class RandomPlayer:
    def __init__(self, seed): self.rng = random.Random(seed)
    def act(self, obs, legal):
        return Decision(self.rng.choice(legal), self.rng.uniform(300, 3000))

path = "data/round_0/match_0001.jsonl"
players = [PlayerLabel(new_player_id(), "bot", "bot_v0"),
           PlayerLabel(new_player_id(), "human_sim", "human_v0")]

with MatchLog(path, "r0_m0001", 0, players) as log:
    for result in Table([RandomPlayer(1), RandomPlayer(2)], seed=42).play(100):
        log.write(result)

hands = list(read_hands(path))
print("hands written:", len(hands))
print("first hand:", hands[0])
print("private hidden:", all("private" not in h for h in hands))
print("labels:", read_labels(path))