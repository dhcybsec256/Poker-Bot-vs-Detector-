# Poker: Bot vs Detector

## Project Overview

Poker: Bot vs Detector is a code-vs-code arms race in a simplified poker game.

Over several rounds, a poker bot attempts to improve its performance while avoiding detection by a separate bot detector. The detector also improves over time to identify suspicious bot behaviour.

The project aims to investigate the trade-off between winning performance and remaining undetected.

## Project Structure

```text
poker-bot-vs-detector/
│
├── README.md
├── .gitignore
│
├── src/
│   ├── engine/       # Poker game engine
│   ├── bot/          # Poker bot
│   ├── detector/     # Bot detection system
│   └── simulation/  # Bot vs detector simulations
│
├── tests/            # Project tests
├── logs/             # Simulation logs and results
└── docs/             # Documentation
```

## Evaluation

The project will investigate:
- Poker bot winning performance.
- Bot detection performance.
- Changes in performance across successive arms-race rounds.
- The trade-off between winning and avoiding detection.

## Development

The project is intended to use a simplified, controlled poker simulation environment.

Implementation details, dependencies and instructions for running the simulation will be added as development progresses.

## Repository Status

**Current stage:** Initial repository setup.

No poker engine, bot or detector implementation has been added yet.
