PYTHON ?= python3
PLAYERS ?= 5
ARGS ?=

export PYTHONPATH := src

.PHONY: help validate cards deal legacy test verify simulate benchmark

help:
	@printf '%s\n' \
	  'make validate                         Load and structurally validate data/v3' \
	  'make cards [PLAYERS=5]                Generate a player-count card sheet' \
	  'make deal ARGS="--players 5 --seed 42 [--player 2]" Create a reproducible deal (2-20+p)' \
	  'make legacy                           Run the archived v2 and v3 scripts' \
	  'make test                             Run the standard-library unit tests' \
	  'make verify                           Exhaustively check fractal rule invariants' \
	  'make simulate [PLAYERS=5 ARGS="--games 1000 --seed 42"] Simulate any mode (2-20+p)' \
	  'make benchmark [ARGS="--quick"]       Run the full 2-20p Gate-2 A/B KPI benchmark'

validate:
	$(PYTHON) -m quorum validate

cards:
	$(PYTHON) -m quorum cards --players $(PLAYERS) --output playtests/kit/cards-v3.md

deal:
	$(PYTHON) -m quorum deal $(ARGS)

legacy:
	$(PYTHON) archive/source/quorum_sim.py
	$(PYTHON) archive/source/quorum_v3_verify.py

test:
	$(PYTHON) -m unittest discover -s tests -v

verify:
	$(PYTHON) -m quorum verify

simulate:
	$(PYTHON) -m quorum simulate --players $(PLAYERS) $(ARGS)

benchmark:
	$(PYTHON) -m quorum benchmark $(ARGS)
