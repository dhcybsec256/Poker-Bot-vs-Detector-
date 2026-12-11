"""
The betting rules: whose turn it is, legal actions, the big blind's option to raise, dealing, showdown, split pots and odd chips
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .actions import ActionType, IllegalActionError, Street
from .cards import Card, Deck
from .config import GameConfig
from .evaluator import evaluate, hand_name
from .events import (
    ActionTaken,
    BlindPosted,
    BoardDealt,
    Event,
    HandEnded,
    HandStarted,
    ShowdownReached,
)

@dataclass(frozen=True)
class Observation:
    hand_id: int
    seat: int
    num_players: int
    button: int
    hole_cards: tuple[Card, ...]
    board: tuple[Card, ...]
    street: Street
    pot: int
    to_call: int
    bet_size: int
    bets_this_round: int
    max_bets_per_round: int
    stacks: tuple[int, ...]
    folded: tuple[bool, ...]
    history: tuple[Event, ...]  

@dataclass(frozen=True)
class HandResult:
    hand_id: int
    seed: int | None
    button: int
    winners: tuple[int, ...]
    pot: int
    net: tuple[int, ...]
    events: tuple[Event, ...]  

class HandState:
    def __init__(
        self,
        num_players: int,
        button: int,
        config: GameConfig,
        rng: random.Random,
        hand_id: int = 0,
        seed: int | None = None,
    ) -> None:
        if not 2 <= num_players <= 10:
            raise ValueError("need 2-10 players")
        if not 0 <= button < num_players:
            raise ValueError("button must be a seat number")

        self.n = num_players
        self.button = button
        self.config = config
        self.hand_id = hand_id
        self.seed = seed

        self.deck = Deck(rng)
        self.hole: list[tuple[Card, ...]] = [tuple(self.deck.deal(2)) for _ in range(self.n)]
        self.board: list[Card] = []
        self.street = Street.PREFLOP
        self.folded = [False] * self.n
        self.contributed = [0] * self.n 
        self.round_committed = [0] * self.n 
        self.current_bet = 0
        self.bets_this_round = 0
        self.needs_to_act: set[int] = set()
        self.to_act: int | None = None
        self.is_over = False
        self.result: HandResult | None = None
        self.events: list[Event] = [
            HandStarted(hand_id, seed, button, self.n, tuple(self.hole))
        ]

        if self.n == 2:
            sb, bb = button, (button + 1) % self.n
        else:
            sb, bb = (button + 1) % self.n, (button + 2) % self.n
        self._post_blind(sb, config.small_blind)
        self._post_blind(bb, config.big_blind)
        self.current_bet = config.big_blind
        self.bets_this_round = 1 
        self.needs_to_act = set(range(self.n)) 
        self.to_act = self._next_needing_action(bb)

    @property
    def pot(self) -> int:
        return sum(self.contributed)

    @property
    def active_seats(self) -> list[int]:
        return [s for s in range(self.n) if not self.folded[s]]

    def stacks(self) -> tuple[int, ...]:
        return tuple(self.config.starting_stack - c for c in self.contributed)

    def to_call(self, seat: int) -> int:
        return self.current_bet - self.round_committed[seat]

    def legal_actions(self) -> list[ActionType]:
        if self.is_over or self.to_act is None:
            return []
        can_raise = self.bets_this_round < self.config.max_bets_per_round
        if self.to_call(self.to_act) > 0:
            actions = [ActionType.FOLD, ActionType.CALL]
            if can_raise:
                actions.append(ActionType.RAISE)
        else:
            actions = [ActionType.CHECK]
            if can_raise:
                actions.append(ActionType.BET if self.current_bet == 0 else ActionType.RAISE)
        return actions

    def observation(self, seat: int) -> Observation:
        return Observation(
            hand_id=self.hand_id,
            seat=seat,
            num_players=self.n,
            button=self.button,
            hole_cards=self.hole[seat],
            board=tuple(self.board),
            street=self.street,
            pot=self.pot,
            to_call=self.to_call(seat),
            bet_size=self.config.bet_size(self.street),
            bets_this_round=self.bets_this_round,
            max_bets_per_round=self.config.max_bets_per_round,
            stacks=self.stacks(),
            folded=tuple(self.folded),
            history=tuple(e for e in self.events if e.public),
        )

    def apply(self, action: ActionType, think_ms: float = 0.0) -> None:
        if self.is_over or self.to_act is None:
            raise IllegalActionError("hand is over")
        action = ActionType(action)
        if action not in self.legal_actions():
            raise IllegalActionError(
                f"seat {self.to_act} cannot {action.value}; legal: "
                f"{[a.value for a in self.legal_actions()]}"
            )

        seat = self.to_act
        pot_before = self.pot
        amount = 0

        if action is ActionType.FOLD:
            self.folded[seat] = True
        elif action is ActionType.CALL:
            amount = self.to_call(seat)
        elif action in (ActionType.BET, ActionType.RAISE):
            self.current_bet += self.config.bet_size(self.street)
            amount = self.to_call(seat)
            self.bets_this_round += 1
            self.needs_to_act = set(self.active_seats)

        self._put_in(seat, amount)
        self.needs_to_act.discard(seat)
        self.events.append(
            ActionTaken(self.street, seat, action, amount, pot_before, think_ms)
        )

        active = self.active_seats
        if len(active) == 1:
            self._finish(active)
        elif not self.needs_to_act:
            self._end_betting_round()
        else:
            self.to_act = self._next_needing_action(seat)

    def _post_blind(self, seat: int, amount: int) -> None:
        self._put_in(seat, amount)
        self.events.append(BlindPosted(seat, amount))

    def _put_in(self, seat: int, amount: int) -> None:
        self.contributed[seat] += amount
        self.round_committed[seat] += amount

    def _next_needing_action(self, after: int) -> int:
        for step in range(1, self.n + 1):
            seat = (after + step) % self.n
            if seat in self.needs_to_act:
                return seat
        raise RuntimeError("no player needs to act")

    def _end_betting_round(self) -> None:
        if self.street is Street.RIVER:
            self._showdown()
            return

        self.street = Street(self.street + 1)
        self.deck.deal(1)  
        new_cards = self.deck.deal(3 if self.street is Street.FLOP else 1)
        self.board.extend(new_cards)
        self.events.append(BoardDealt(self.street, tuple(new_cards)))

        self.round_committed = [0] * self.n
        self.current_bet = 0
        self.bets_this_round = 0
        self.needs_to_act = set(self.active_seats)
        self.to_act = self._next_needing_action(self.button)

    def _showdown(self) -> None:
        ranks = {s: evaluate(self.hole[s] + tuple(self.board)) for s in self.active_seats}
        best = max(ranks.values())
        self.events.append(
            ShowdownReached({s: (self.hole[s], hand_name(r)) for s, r in ranks.items()})
        )
        self._finish([s for s, r in ranks.items() if r == best])

    def _finish(self, winners: list[int]) -> None:
        pot = self.pot
        share, odd_chips = divmod(pot, len(winners))
        order = sorted(winners, key=lambda s: (s - self.button - 1) % self.n)
        payout = {s: share for s in winners}
        for s in order[:odd_chips]:
            payout[s] += 1
        net = tuple(payout.get(s, 0) - self.contributed[s] for s in range(self.n))

        self.events.append(HandEnded(tuple(order), pot, net))
        self.is_over = True
        self.to_act = None
        self.needs_to_act = set()
        self.result = HandResult(
            hand_id=self.hand_id,
            seed=self.seed,
            button=self.button,
            winners=tuple(order),
            pot=pot,
            net=net,
            events=tuple(self.events),
        )
