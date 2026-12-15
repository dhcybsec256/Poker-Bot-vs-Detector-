""" runs a whole simulation from a config file and writes the dataset to disk """

import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

from engine import Table
from engine.hand_log import MatchLog
from simulation.config import load_config
from simulation.population import make_population
from simulation.schedule import make_schedule


def run_session(session, out_dir, round_num):
    """ play one session through the engine and write its log + labels files """
    table = Table([session.seat0.player, session.seat1.player], seed=session.seed)
    labels = [session.seat0.label, session.seat1.label]
    path = Path(out_dir) / f"{session.match_id}.jsonl"
    with MatchLog(path, session.match_id, round_num, labels) as log:
        for hand in table.play(session.n_hands):
            log.write(hand)


def run_simulation(config):
    """ build the population and schedule, play every session, write everything """
    out_dir = Path(config.out_dir) / config.name
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(asdict(config), indent=2) + "\n")

    accounts = make_population(config)
    sessions = make_schedule(config, accounts)

    start = time.perf_counter()
    for i, session in enumerate(sessions, 1):
        run_session(session, out_dir, config.round_num)
        if i % 10 == 0 or i == len(sessions):
            mins = (time.perf_counter() - start) / 60
            print(f"{i}/{len(sessions)} sessions  ({mins:.1f} min)")
    return out_dir


if __name__ == "__main__":
    cfg = load_config(sys.argv[1])
    print("wrote", run_simulation(cfg))