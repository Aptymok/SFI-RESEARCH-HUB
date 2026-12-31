# B-EMP-001 acquisition gate

This is Stage 1 intake, **not** the Stage 1 adaptation analysis or the Stage 2 governance-vs-observability trial. The parser admits only exact publisher V1 bytes; there is no synthetic fallback.

- Citation: Chong, Leah; Zhang, Guanglu; Goucher-Lambert, Kosa; Kotovsky, Kenneth; Cagan, Jonathan (2022). *Experimental data on trial-by-trial AI assistance, feedback, human confidence and decisions during an AI-assisted decision-making chess puzzle task*. Mendeley Data V1. https://doi.org/10.17632/ng33vg479n.1.
- License: CC BY 4.0 (publisher landing page).
- Associated data article: https://doi.org/10.1016/j.dib.2023.108884.
- Publisher metadata returned the file IDs, size and SHA-256 pinned in stage1.py. The payload URL returned HTTP 403 with a Cloudflare access challenge on 2026-12-31 UTC. No payload was obtained and no participant-level result was calculated.
- Acquire the ZIP via the publisher's ordinary download workflow, save it unmodified to ignored local_data/B_EMP_001/Data.zip, and run:

      python RUNNERS/primary.py b-emp-001 --mode descriptive

  Successful execution verifies bytes, ZIP member integrity and the published inventory of 100 CSVs. It does not expose participant records or produce a hypothesis decision. Until a file is available only the refusal path can be tested.

Before any Stage 1 analysis, inspect the verified CSV schema against the data article, independently preserve the source-derived pre-move, advice and post-move/feedback sequence, document absent/missing transitions and order constraints, and separate exploratory observations from any prospectively locked contrast. The source's repeated trials do not themselves provide G0/G1/G2 conditions or blinded reconstruction labels.

Stage 2 remains blocked by PROTOCOL-B-001. In particular it requires a distinct information-volume-matched control, externally evaluated reconstruction, and prospective freeze; the source license and checksum do not satisfy those scientific gates.
