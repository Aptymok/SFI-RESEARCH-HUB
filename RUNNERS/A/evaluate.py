from __future__ import annotations
from pathlib import Path
import numpy as np
import tifffile
from features import frame_map

def majority_gt_id(pred_mask: np.ndarray, gt_mask: np.ndarray, pred_label: int) -> int | None:
    pixels=gt_mask[pred_mask==pred_label]
    pixels=pixels[pixels>0]
    if not pixels.size: return None
    ids,counts=np.unique(pixels,return_counts=True)
    return int(ids[np.argmax(counts)])

def evaluate_links(err_prev: Path, err_cur: Path, gt_prev: Path, gt_cur: Path, links: list[tuple[int,int,float]]) -> dict:
    ep=tifffile.imread(err_prev); ec=tifffile.imread(err_cur)
    gp=tifffile.imread(gt_prev); gc=tifffile.imread(gt_cur)
    if ep.shape!=gp.shape or ec.shape!=gc.shape:
        raise ValueError("Gold/prediction shape mismatch")
    if len({p for p,c,s in links})!=len(links) or len({c for p,c,s in links})!=len(links): raise ValueError("Non-unique assignments")
    correct=evaluable=unmapped=0
    for p,c,_ in links:
        pgt=majority_gt_id(ep,gp,p); cgt=majority_gt_id(ec,gc,c)
        if pgt is None or cgt is None: unmapped+=1; continue
        evaluable+=1
        correct+=pgt==cgt
    return {"links":len(links),"evaluable":evaluable,"correct":correct,"accuracy":correct/evaluable if evaluable else None,"unmapped":unmapped}

def discover_gt(root: Path, seq: str):
    return frame_map(root/f"{seq}_GT"/"TRA","man_track")
