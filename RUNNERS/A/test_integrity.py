"""Deterministic fixtures only; not evidence of biological performance."""
import json, zipfile
from pathlib import Path
import pytest
import acquire
from features import frame_map, match_frames
from run import score

def test_exact_frame_alignment(tmp_path):
    for name in ("t0.tif","t2.tif"): (tmp_path/name).touch()
    a=frame_map(tmp_path,"t")
    with pytest.raises(ValueError,match="unmatched"): match_frames(a,{0:Path("x"),1:Path("y")})
    with pytest.raises(ValueError,match="Nonconsecutive"): match_frames(a,a)
    (tmp_path/"t00.tif").touch()
    with pytest.raises(ValueError,match="Duplicate"): frame_map(tmp_path,"t")

def test_unsafe_archive(tmp_path):
    archive=tmp_path/"bad.zip"
    with zipfile.ZipFile(archive,"w") as z: z.writestr("../escaped","oops")
    with pytest.raises(ValueError,match="Unsafe"): acquire.safe_extract(archive,tmp_path/"extract")
    assert not (tmp_path.parent/"escaped").exists()

def test_verify_idempotence_and_tamper(tmp_path,monkeypatch):
    for k,p in {"PERMISSION":"permission.json","ARCHIVE":"data.zip","EXTRACT":"data","MANIFEST":"manifest.json"}.items(): monkeypatch.setattr(acquire,k,tmp_path/p)
    with pytest.raises(FileNotFoundError): acquire.permission_digest()
    acquire.PERMISSION.write_text(json.dumps({"schema":"ctc-permission-v1","dataset":"Fluo-N2DL-HeLa","scope":"non-commercial research outside direct CTC competition","raw_redistribution":False,"gt_evaluation_only":True,"citation_required":True,"issuer":"fixture","granted_at_utc":"fixture","source_message_id":"fixture","source_message":"fixture","verification":"fixture"}))
    with zipfile.ZipFile(acquire.ARCHIVE,"w") as z: z.writestr("fixture/file","fixture")
    with pytest.raises(ValueError,match="Unmanifested"): acquire.acquire()
    m=acquire.acquire(observed_download=True); snapshot=acquire.MANIFEST.read_bytes()
    assert m==acquire.acquire() and snapshot==acquire.MANIFEST.read_bytes()
    (acquire.EXTRACT/"fixture/file").write_text("changed")
    with pytest.raises(ValueError,match="INTEGRITY_FAILURE"): acquire.acquire()

def test_score_reports_denominator():
    assert score({1:11,2:22},{3:11},[(1,3,0),(2,4,0)])=={"links":2,"evaluable":1,"correct":1,"accuracy":1,"unmapped":1}
    with pytest.raises(ValueError,match="Non-unique"): score({},{},[(1,3,0),(1,4,0)])
