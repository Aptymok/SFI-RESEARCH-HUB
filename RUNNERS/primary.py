"""Primary tracks only. Never convert design/scaffold output into empirical claims."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

A_MISSING = [
    'actual Tier-1 agent runtime and frozen model/tool/policy/memory/environment manifests',
    'executed response probes and their trace evidence',
    'prospectively frozen purpose-specific boundary, scenario split, features, B0-B6 and SFI-A',
    'frozen metrics, minimum effect, exclusions and reliability threshold',
    'blinded independent adjudications (minimum 3 per held-out pair, not scorer-generated)',
    'confirmatory execution and preserved null/negative results',
]
B_MISSING = [
    'governance-only G0, minimal G1, canonical lineage G2 and information-volume-matched control',
    'prospectively frozen episode selection, evaluator instructions, equivalence bounds, scoring rubric, analysis SHA',
    'independent blinded reconstruction evaluations, with TRA, UG, TC, PC and RT',
]

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('track', choices=['a-ai', 'b-emp-001'])
    p.add_argument('--mode', choices=['status', 'confirmatory', 'descriptive'], default='status')
    p.add_argument('--archive', type=Path, help='local publisher ZIP for B Stage 1')
    p.add_argument('--output', type=Path, help='optional receipt path')
    args = p.parse_args(argv)
    missing = A_MISSING if args.track == 'a-ai' else B_MISSING
    receipt = {'track': args.track, 'mode': args.mode, 'status': 'BLOCKED',
               'confirmatory': False, 'hypothesis_decision': None, 'missing_confirmatory_evidence': missing}
    if args.track == 'b-emp-001':
        from B.stage1 import SOURCE
        receipt['source'] = SOURCE
    code = 2
    if args.mode == 'status':
        code = 0
    elif args.mode == 'descriptive' and args.track == 'b-emp-001':
        from B.stage1 import inspect_archive, DEFAULT_ARCHIVE
        try:
            receipt.update(inspect_archive(args.archive or DEFAULT_ARCHIVE))
            code = 0
        except (OSError, ValueError) as e:
            receipt['error'] = str(e)
    rendered = json.dumps(receipt, indent=2, sort_keys=True) + '\n'
    print(rendered, end='')
    if args.output:
        args.output.write_text(rendered, encoding='utf-8')
    return code

if __name__ == '__main__':
    sys.exit(main())
