# A-TRANSFER-BIO Runner — Cell lineage transfer benchmark

Status: retained / reclassified by ADR-004.

This runner was initially built while SFI-A was temporarily narrowed toward biological cell tracking. That narrowing has been corrected. The runner is preserved as an external transfer/falsification domain, not as the primary empirical object of SFI-A.

## Scientific role
The runner asks whether continuity variables used by the SFI-A operational individuation framework retain reconstructive value in a biological lineage domain with independent reference annotations.

It does **not** define the canonical SFI-A problem, and success here does not validate a universal individuation metric or System Friction Theory.

## Human gate
The required pre-execution human action is obtaining/recording the lawful permission basis for public non-CTC scientific use of Fluo-N2DL-HeLa. The raw dataset and permission receipt remain local and are ignored by Git.

## Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r RUNNERS/A/requirements.txt
```

Place the real permission record locally at:
`local_permissions/CTC_PERMISSION_GRANTED.txt`

## Execute
```bash
python RUNNERS/A/run.py
```

The runner:
1. verifies the permission gate;
2. downloads the official CTC training archive if absent;
3. computes SHA-256 and provenance metadata;
4. discovers image and imperfect-segmentation sequences;
5. predicts links using instantaneous and history/persistence variants;
6. loads gold tracking masks only in evaluation;
7. evaluates development and held-out sequences;
8. writes local results;
9. returns a domain-bounded support state.

## Interpretation boundary
A positive result means only that the tested continuity variables survived this external biological transfer domain under the declared implementation. A negative result constrains transfer claims. Neither result validates or falsifies SFT by itself.

See `00_REGISTRY/ADR-004_RESTORE_SFI_A_SCOPE.md`.
## Local repair candidate (2026-12-31)

The historical config.yaml and historical primary assignment costs are unchanged.
The official archive is nested under its dataset directory; the runner rejects mismatched, duplicate, or gapped frame IDs instead of truncating to a common length. Permission receipt now requires a private structured JSON record of operator-reviewed original grant and scope. The receipt hash, original archive hash and all extracted-file hashes are checked on every run without rewriting acquisition provenance. If the archive or receipt changes, stop and preserve the existing evidence; do not silently reacquire.

A run generates predictions for both sequences 01 and 02 before decoding any gold tracking mask; the prediction JSON is kept privately and hashed. Reports include original directional transition-macro accuracy, micro accuracy, unmapped links and coverage. These are precision-like continuation measures, not full lineage or CTC TRA scores. Division detection, missed-link recall, official leaderboard comparison, and independent generalization are not established. The extra state-only, static-overlap, temporally labelled history-object permutation, ablation, and fixed cutoff controls are exploratory extensions; they are not preregistered results. A two-frame temporal-order reversal is also an exploratory diagnostic; a full independent permutation test remains separate. Never update the hypothesis ledger on this basis without review. The prior incomplete runner and frozen historical config are retained in Git history. Raw data, reference masks, predictions and source permission receipt are local only.

Data source: Cell Tracking Challenge, [Fluo-N2DL-HeLa](https://celltrackingchallenge.net/2d-datasets/); [conditions of use](https://celltrackingchallenge.net/datasets/). Required paper [Nature Methods](https://doi.org/10.1038/s41592-023-01879-y); requested additional [Nature data-provider credit](https://doi.org/10.1038/nature08869).

Run tests (fixtures are not research): `python -m pytest -q RUNNERS/A`.
