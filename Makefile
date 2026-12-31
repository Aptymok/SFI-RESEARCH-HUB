.PHONY: experiment-a experiment-b experiment-a-ai check-research-runners
# A is the retained biological transfer runner, not the primary A-AI protocol.
experiment-a:
	python RUNNERS/A/run.py

# Fail closed until the real B source and confirmatory requirements are fulfilled.
experiment-b:
	python RUNNERS/primary.py b-emp-001 --mode confirmatory

experiment-a-ai:
	python RUNNERS/primary.py a-ai --mode confirmatory

check-research-runners:
	python -m unittest discover -s RUNNERS -p test_primary.py -v
	python -m pytest -q RUNNERS/A
