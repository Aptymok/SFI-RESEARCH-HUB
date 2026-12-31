from __future__ import annotations
import re
from pathlib import Path
import numpy as np
import tifffile
from skimage.measure import regionprops
from linking import ObjectState

def frame_map(directory: Path, prefix: str):
    if not directory.is_dir(): raise FileNotFoundError(directory)
    result={}
    for p in directory.glob("*.tif"):
        match=re.fullmatch(re.escape(prefix)+r"(\d+)\.tif",p.name)
        if not match: raise ValueError(f"Unexpected TIFF name: {p.name}")
        i=int(match.group(1))
        if i in result: raise ValueError(f"Duplicate frame {i}: {p}")
        result[i]=p
    if not result: raise ValueError(f"No frames: {directory}")
    return result

def match_frames(*maps):
    keys=set(maps[0])
    if not keys or any(set(m)!=keys for m in maps[1:]):
        raise ValueError("Missing or unmatched frame IDs")
    frames=sorted(keys)
    if frames!=list(range(frames[0],frames[-1]+1)): raise ValueError("Nonconsecutive frames")
    return [(i,*(m[i] for m in maps)) for i in frames]

def load_states(mask_path: Path, image_path: Path, frame: int) -> list[ObjectState]:
    mask=tifffile.imread(mask_path)
    image=tifffile.imread(image_path)
    if mask.ndim!=2 or mask.shape!=image.shape or not np.issubdtype(mask.dtype,np.integer): raise ValueError("Invalid image/mask shape or type")
    return [ObjectState(frame=frame,label=int(r.label),y=float(r.centroid[0]),x=float(r.centroid[1]),area=float(r.area),mean_intensity=float(r.mean_intensity)) for r in regionprops(mask.astype(np.int32), intensity_image=image.astype(float))]

def discover_sequence(root: Path, seq: str):
    return match_frames(frame_map(root/seq,"t"),frame_map(root/f"{seq}_ERR_SEG","mask"))
