"""The game loop: seats players, plays hands and moves the button."""

from __future__ import annotations

import random
from typing import Iterator, Protocol, Sequence

from .actions import ActionType, Decision
from .config import GameConfig
from .state import HandResult, HandState, Observation

class Player(Protocol):
    def act(self, obs: Observation, legal: Sequence[ActionType]) -> Decision | ActionType: ...

def play_hand(
    players: Sequence[Player],
    config: GameConfig | None = None,
    button: int = 0,
    seed: int | None = None,
    hand_id: int = 0,
) -> HandResult:
    state = HandState(
        num_players=len(players),
        button=button,
        config=config or GameConfig(),
        rng=random.Random(seed),
        hand_id=hand_id,
        seed=seed,
    )
    while not state.is_over:
        seat = state.to_act
        decision = players[seat].act(state.observation(seat), state.legal_actions())
        if not isinstance(decision, Decision):
            decision = Decision(ActionType(decision))
        state.apply(decision.action, decision.think_ms)
    assert state.result is not None
    for seat, player in enumerate(players):
        hand_over = getattr(player, "hand_over", None)
        if hand_over is not None:
            hand_over(state.observation(seat))
    return state.result

class Table:
    def __init__(
        self,
        players: Sequence[Player],
        config: GameConfig | None = None,
        seed: int | None = None,
    ) -> None:
        if not 2 <= len(players) <= 10:
            raise ValueError("need 2-10 players")
        self.players = list(players)
        self.config = config or GameConfig()
        self.seed = seed
        self._rng = random.Random(seed)
        self.button = 0
        self.hands_played = 0

    def play_hand(self) -> HandResult:
        result = play_hand(
            self.players,
            self.config,
            button=self.button,
            seed=self._rng.getrandbits(64),
            hand_id=self.hands_played,
        )
        self.button = (self.button + 1) % len(self.players)
        self.hands_played += 1
        return result

    def play(self, num_hands: int) -> Iterator[HandResult]:
        for _ in range(num_hands):
            yield self.play_hand()
