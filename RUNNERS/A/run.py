"""Local candidate runner; historical primary algorithm retained, diagnostics exploratory."""
from __future__ import annotations
import json, statistics, sys, random, hashlib, platform
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import scipy
import skimage
import tifffile
from acquire import acquire, sha256, EXTRACT, MANIFEST
from features import discover_sequence, load_states, match_frames
from linking import instantaneous_links, persistence_links, nearest_state_links, matched_state_links, boundary_links
from evaluate import discover_gt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/"local_results"/"A-EMP-001"

def gold_mapping(mask_path, gt_path):
    mask=tifffile.imread(mask_path); gt=tifffile.imread(gt_path)
    if mask.shape!=gt.shape or mask.ndim!=2: raise ValueError("Gold mask shape mismatch")
    # Gold masks are often sparse tracking-reference regions; preserve original overlap semantics.
    valid=(mask>0)&(gt>0)
    width=int(gt.max())+1
    codes,counts=np.unique(mask[valid].astype(np.int64)*width+gt[valid],return_counts=True)
    best={}
    for code,n in zip(codes,counts):
        p,g=divmod(int(code),width); n=int(n)
        if p not in best or n>best[p][1]: best[p]=(g,n)
    return {p:g for p,(g,n) in best.items()}

def score(p,c,links):
    if len({a for a,b,s in links})!=len(links) or len({b for a,b,s in links})!=len(links): raise ValueError("Non-unique assignments")
    evaluable=sum(a in p and b in c for a,b,s in links)
    correct=sum(a in p and b in c and p[a]==c[b] for a,b,s in links)
    return {"links":len(links),"evaluable":evaluable,"correct":correct,"accuracy":correct/evaluable if evaluable else None,"unmapped":len(links)-evaluable}

def summarize(rows):
    acc=[r["accuracy"] for r in rows if r["accuracy"] is not None]
    n=sum(r["evaluable"] for r in rows); c=sum(r["correct"] for r in rows); links=sum(r["links"] for r in rows)
    return {"macro_accuracy":statistics.mean(acc) if acc else None,"micro_accuracy":c/n if n else None,
            "links":links,"evaluable":n,"correct":c,"unmapped":links-n,"coverage":n/links if links else None,"scored_transitions":len(acc)}

def predict(root, seq):
    frames=discover_sequence(root,seq)
    states=[load_states(mask,img,i) for i,img,mask in frames]
    predictions=[]
    prior={}; rng=random.Random(20260820)
    for i in range(1,len(frames)):
        prev,cur=states[i-1:i+1]
        inst=instantaneous_links(prev,cur)
        pers=persistence_links(states[i-2],prev,cur,prior) if i>=2 else inst
        # Permute historical object states (retain labels) without any reference annotations.
        if i>=2:
            h=states[i-2]; perm=list(h); rng.shuffle(perm)
            shuffled=[replace(o,label=label.label) for o,label in zip(perm,h)]
            permuted=persistence_links(shuffled,prev,cur,prior)
        else: permuted=inst
        # Fixed exploratory cutoff sensitivity, not selection; history ablation == instantaneous.
        methods={"instantaneous":inst,"persistence":pers,"nearest_state":nearest_state_links(prev,cur),
                 "static_boundary":boundary_links(prev,cur,tifffile.imread(frames[i-1][2]),tifffile.imread(frames[i][2])),
                 "history_ablation":inst,"historical_state_permutation":permuted,
                 "two_frame_time_reversal":persistence_links(states[i-2],prev,cur,prior,reverse_time=True) if i>=2 else inst,
                 "matched_complexity_state":matched_state_links(prev,cur)}
        for cutoff in (.5,1.,2.):
            for k,links in (("instantaneous",inst),("persistence",pers)):
                methods[f"{k}_cutoff_{cutoff}"]=[x for x in links if x[2]<=cutoff]
        predictions.append({"from":frames[i-1][0],"to":frames[i][0],"methods":methods})
        prior={p:c for p,c,_ in pers}
    return frames,predictions

def evaluate(root,seq,frames,pred):
    gt=discover_gt(root,seq)
    match_frames({i:mask for i,img,mask in frames},gt)
    mappings={i:gold_mapping(mask,gt[i]) for i,img,mask in frames}
    rows={}
    for item in pred:
        for k,links in item["methods"].items():
            rows.setdefault(k,[]).append({"from":item["from"],"to":item["to"],**score(mappings[item["from"]],mappings[item["to"]],links)})
    return {"sequence":seq,"frames":len(frames),"first_frame":frames[0][0],"last_frame":frames[-1][0],
            "transitions":len(pred),"method_summaries":{k:summarize(v) for k,v in rows.items()},"transition_results":rows}

def main():
    m=acquire(); root=EXTRACT/"Fluo-N2DL-HeLa"
    if not root.is_dir(): raise ValueError("Unexpected official archive layout")
    # Both partitions' predictions are written and hashed before any GT masks are loaded.
    out=OUT/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"); out.mkdir(parents=True)
    runs={}; digests={}
    for seq in ("01","02"):
        frames,pred=predict(root,seq); runs[seq]=(frames,pred)
        path=out/f"predictions_{seq}.json"
        with path.open("x") as f: json.dump(pred,f,sort_keys=True)
        digests[seq]=sha256(path)
        print("PREDICTIONS_SEALED",seq,len(frames),digests[seq],flush=True)
    results={seq:evaluate(root,seq,*runs[seq]) for seq in ("01","02")}
    h=results["02"]["method_summaries"]; i=h["instantaneous"]["macro_accuracy"]; p=h["persistence"]["macro_accuracy"]
    direction="INCONCLUSIVE" if i is None or p is None else "POSITIVE" if p>i else "NONPOSITIVE"
    result={"experiment_id":"A-EMP-001","classification":"A-TRANSFER-BIO","status":"EXPLORATORY_REAL_DATA_EXECUTED",
            "historical_primary_direction":direction,"archive_sha256":m["archive_sha256"],"manifest_sha256":sha256(MANIFEST),
            "prediction_sha256":digests,"code_sha256":{p.name:sha256(p) for p in sorted(HERE.glob("*.py"))},
            "config_sha256":sha256(HERE/"config.yaml"),"environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"skimage":skimage.__version__,"tifffile":tifffile.__version__},
            "development":results["01"],"heldout":results["02"],
            "boundary":"Exploratory candidate, no hypothesis ledger changes. Historical directional macro precision over evaluable one-to-one continuations; not lineage, division, recall, causality, or universal SFT validation. Different link coverage across methods matters. Diagnostics are specified here, not historical frozen rules."}
    with (out/"result.json").open("x") as f: json.dump(result,f,indent=2,sort_keys=True)
    lines=["# A-TRANSFER-BIO / A-EMP-001: exploratory candidate","",result["boundary"],"",f"Archive SHA-256: {m['archive_sha256']}","",f"Historical direction: {direction}","","| Partition | Method | Macro | Micro | Correct/evaluable | Links |","|---|---|---:|---:|---:|---:|"]
    for seq,r in results.items():
        for k,v in r["method_summaries"].items(): lines.append(f"| {seq} | {k} | {v['macro_accuracy']} | {v['micro_accuracy']} | {v['correct']}/{v['evaluable']} | {v['links']} |")
    (out/"RESULT.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines)); print("RESULT_PATH",out,flush=True)
    return 0

if __name__=="__main__": raise SystemExit(main())
