import time
from treys import Card
from bot.equity import equity

hand = [Card.new("As"), Card.new("Kd")]
flop = [Card.new("7c"), Card.new("8d"), Card.new("2h")]

for n in (200, 500):
    for label, board in (("preflop", None), ("flop", flop)):
        start = time.perf_counter()
        for i in range(20):
            equity(hand, board=board, n_samples=n, seed=i)
        ms = (time.perf_counter() - start) / 20 * 1000
        print(f"{label:8s} n={n}: {ms:.1f} ms per call")