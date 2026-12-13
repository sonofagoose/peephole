PYTHON ?= python3
PLAYERS ?= 5
ARGS ?=

export PYTHONPATH := src

.PHONY: help validate cards deal legacy

help:
	@printf '%s\n' \
	  'make validate                         Load and structurally validate data/v3' \
	  'make cards [PLAYERS=5]                Generate a player-count card sheet' \
	  'make deal ARGS="--players 5 --seed 42 [--player 2]" Create a reproducible deal or handout' \
	  'make legacy                           Run the archived v2 and v3 scripts'

validate:
	$(PYTHON) -m quorum validate

cards:
	$(PYTHON) -m quorum cards --players $(PLAYERS) --output playtests/kit/cards-v3.md

deal:
	$(PYTHON) -m quorum deal $(ARGS)

legacy:
	$(PYTHON) archive/source/quorum_sim.py
	$(PYTHON) archive/source/quorum_v3_verify.py
