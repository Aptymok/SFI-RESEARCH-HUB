# Primary-track entry point

This is a conservative execution boundary, not a completed research pipeline. Use `python RUNNERS/primary.py a-ai` or `python RUNNERS/primary.py b-emp-001` to report the open confirmatory gate. The `--mode confirmatory` path deliberately exits nonzero for both protocols because the required independently grounded, frozen execution does not exist. No status change, data fabrication, scoring, or implied freeze occurs.

A-AI currently provides a Tier-0 synthetic configuration scaffold and deterministic manifests. Its legacy `RUNNERS/A_AI/run.py` produces 11 synthetic scenarios with provisional heuristic predictions; its Tier-1 smoke script makes 14 deterministic configuration manifests and a simulated world snapshot. Neither invokes an actual local model. Formal confirmation requires the actual frozen agent stack, executed purpose-conditioned response probes, a real locked held-out split, B0–B6, adjudication by independent blinded readers and a frozen scoring/uncertainty plan. ADR-004 makes the cell-tracking benchmark a separate transfer track, not a substitute for these requirements.

For B source intake see [B/README.md](B/README.md). Existing B-SYN-001 is explicitly synthetic and not executed by this gate. The new entry point provides source identity verification only, not B Stage 1 reconstruction or Stage 2 evaluation.

Tests: `python -m unittest discover -s RUNNERS -p test_primary.py -v`.
