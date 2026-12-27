# Research Hub static website

Public domain: https://research.systemfriction.org/. This is the public research
surface of **System Friction Institute Method Lab**, not a second institution.
It is independent of the institutional application and does not write to Method Lab.

## Build and verify

From the repository root (Python 3.10+ standard library; no packages or API credentials):

```sh
python3 scripts/test_research_site.py
python3 scripts/sync_research_hub.py --check
python3 scripts/build_research_site.py
python3 -m http.server --directory dist 8000
```

Vercel static project settings: Framework preset **Other**, root directory repository
root, build command `python3 scripts/build_research_site.py`, output directory
`dist`, no runtime credential requirements. `vercel.json` records the build and
static response headers. The production domain is separately attached to this
Hub project, never the SFI operational project.

The generator reads the exact `00_REGISTRY/PUBLIC_RESEARCH_CATALOGUE.json` and
`HYPOTHESIS_LEDGER.csv` at build time. Build output has distinct crawlable routes:
`/`, `/methodology/`, `/program/`, `/publications/`, `/hypotheses/`,
`/evidence/`, `/archive/`, `/citation/`, `/agents/`, exact object IDs in
`/objects/{id}/`, evidence and editorial IDs under their corresponding sections,
and the published Reality Chain HTML reader, `/publications/reality-chain/`.
`/data/public-research-catalogue.json` preserves exact catalogue bytes;
`/ai-index.json`, `/llms.txt`, `/sitemap.xml` and `/robots.txt` support discovery.
The public archive reads searchable current source text and pinned source references.

Only scoped existing public scholarly directories and explicitly catalogued public
PDF files are generated. The already public Reality Chain PDF is retained.
Documents listed under `public_documents` must match exact bytes/SHA-256.
If a PDF uses explicitly declared ordered `.part01`, `.part02` transport, the
builder verifies each part and the final full PDF, and serves the original
reconstructed bytes only. No unrelated PDF or raw private ledger is included.
Institutional authorities and prior public provenance remain separate; a catalogue
or Method Lab registration is not proof of empirical validation or publication.

The approved dark/gold/ivory design is in `assets/hub.css`; local Noto Serif
Display, IBM Plex Sans and DM Mono font renditions retain their accompanying
OFL license notices. Article transcripts and contextual notes are separate
from exact deposited PDF bytes.

The generated `dist/` is intentionally ignored. Commit only source, templates,
public registry and authorized document artifacts. The build replaces its own
generated output only; an unrelated non-empty output directory is rejected.

## Institutional mark

The header and favicon reuse the exact SFI public `icon.svg` from [system-friction](https://github.com/Aptymok/system-friction/blob/d72a6d9ae34579f61299c4c742ab2a4676a8fb2b/public/icon.svg), SHA-256 `444c8798813c54c9ee4b4d259480b9fb93890cc3754d2640b79336fbd16f5e12`. No visual redesign of the mark.

## Authorized Method Lab publication intake

Versioned publications originate only from the authenticated SFI ROOT-authorized
`operateSfiLab export_hub_package` envelope. Do not create authorization
receipts locally or accept them from a public request. Repository write access
is a controlled transport boundary; the receipt binds to the SFI ledger but is
not a detached independent cryptographic signature.

The existing package synchronizer supports exact 1.1 authorized version
packages as well as preserved historical 1.0 packages:

```sh
python3 scripts/sync_research_hub.py --ingest /path/to/authorized-envelope.json
python3 scripts/test_authorized_publication.py
python3 scripts/sync_research_hub.py --check
python3 scripts/build_research_site.py
```

Intake writes only the immutable version directory and existing derived package
inventory, checks exact file and receipt bytes, and refuses collisions or
unapproved version directories. An authorized executor must then commit
exactly those files to the Hub's controlled main, without overwriting earlier
versions. Deployment remains the existing Git-linked Hub build. The static
builder retains the shared canonical catalogue byte-for-byte and projects
authorized package history onto one stable `/objects/{objectId}/` page;
explicit public protocol, hypothesis, dataset, state, negative results and
Passport artifacts are retained, and missing fields are labeled missing.
`/data/authorized-publication-index.json` provides build-verified receipt
identities for SFI to verify live publication. It creates neither a scientific
adjudication nor a new entry in the frozen hypothesis ledger.

A matching GitHub commit is transport, not yet published delivery. The
authenticated SFI `verify_hub_delivery` operation independently checks public
repository bytes and the deployed index/object page before recording the
observed delivery. It does not infer a scientific RETURN.
