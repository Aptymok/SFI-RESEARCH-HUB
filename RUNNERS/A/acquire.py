"""Private one-time CTC acquisition and immutable, fail-closed integrity gate."""
from __future__ import annotations
import hashlib, json, os, shutil, stat, tempfile, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
PERMISSION = ROOT / "local_permissions" / "CTC_PERMISSION_GRANTED.txt"
ARCHIVE = ROOT / "local_data" / "Fluo-N2DL-HeLa.zip"
EXTRACT = ROOT / "local_data" / "Fluo-N2DL-HeLa"
MANIFEST = ROOT / "local_data" / "Fluo-N2DL-HeLa.provenance.json"
URL = "https://data.celltrackingchallenge.net/training-datasets/Fluo-N2DL-HeLa.zip"

def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def permission_digest():
    p = json.loads(PERMISSION.read_text())
    expected={"schema":"ctc-permission-v1","dataset":"Fluo-N2DL-HeLa",
        "scope":"non-commercial research outside direct CTC competition","raw_redistribution":False,
        "gt_evaluation_only":True,"citation_required":True}
    if any(p.get(k)!=v for k,v in expected.items()) or not all(p.get(k) for k in
           ("issuer","granted_at_utc","source_message_id","source_message","verification")):
        raise ValueError("BLOCKED_PERMISSION: requires locally reviewed source permission and scope")
    return sha256(PERMISSION)

def inventory(root):
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Missing or invalid extraction")
    result={}
    for p in sorted(root.rglob("*")):
        if p.is_symlink(): raise ValueError("Unexpected symlink")
        if p.is_file(): result[p.relative_to(root).as_posix()]=sha256(p)
    return result

def verified():
    digest=permission_digest()
    m=json.loads(MANIFEST.read_text())
    if (m["source_url"]!=URL or m["dataset"]!="Fluo-N2DL-HeLa" or
        m["permission_sha256"]!=digest or ARCHIVE.is_symlink() or
        ARCHIVE.stat().st_size!=m["archive_bytes"] or sha256(ARCHIVE)!=m["archive_sha256"] or
        inventory(EXTRACT)!=m["files_sha256"]):
        raise ValueError("INTEGRITY_FAILURE: archive, receipt, or extracted bytes changed")
    return m

def safe_extract(archive, target):
    with zipfile.ZipFile(archive) as z:
        seen=set()
        for item in z.infolist():
            p=PurePosixPath(item.filename)
            if (p.is_absolute() or ".." in p.parts or "\\" in item.filename or
                stat.S_ISLNK(item.external_attr >> 16) or p.as_posix() in seen):
                raise ValueError("Unsafe or duplicate archive path")
            seen.add(p.as_posix())
            if item.is_dir(): continue
            dest=target.joinpath(*p.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as src, dest.open("xb") as dst: shutil.copyfileobj(src,dst)

def acquire(*, observed_download=False):
    os.umask(0o077)
    digest=permission_digest()
    if MANIFEST.exists(): return verified()
    if EXTRACT.exists(): raise ValueError("Unmanifested extraction; do not overwrite")
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    if ARCHIVE.exists():
        if not observed_download: raise ValueError("Unmanifested archive; do not silently adopt")
        # One-time operator-reviewed migration of a download witnessed during this execution.
        retrieved=datetime.fromtimestamp(ARCHIVE.stat().st_mtime,timezone.utc).isoformat()
        method="operator-observed official HTTPS download; local completed-file mtime"
    else:
        if observed_download: raise ValueError("No observed download to adopt")
        with tempfile.NamedTemporaryFile(dir=ARCHIVE.parent,delete=False) as f:
            p=Path(f.name)
            try:
                with urllib.request.urlopen(URL,timeout=120) as r:
                    if r.geturl()!=URL: raise ValueError("Unexpected redirect")
                    shutil.copyfileobj(r,f)
                retrieved=datetime.now(timezone.utc).isoformat()
                method="official HTTPS retrieval completed by runner"
            except BaseException:
                p.unlink(missing_ok=True)
                raise
        try:
            os.link(p,ARCHIVE)
        finally:
            p.unlink()
    staging=Path(tempfile.mkdtemp(dir=ARCHIVE.parent))
    try:
        safe_extract(ARCHIVE,staging)
        m={"experiment_id":"A-EMP-001","classification":"A-TRANSFER-BIO",
           "dataset":"Fluo-N2DL-HeLa","source_url":URL,"retrieved_at_utc":retrieved,
           "retrieval_method":method,"archive_sha256":sha256(ARCHIVE),
           "archive_bytes":ARCHIVE.stat().st_size,"permission_sha256":digest,
           "files_sha256":inventory(staging),"raw_data_publication":"PROHIBITED"}
        # Exclusive creation; never overwrite an existing receipt.
        staging.rename(EXTRACT)
        with MANIFEST.open("x") as f: json.dump(m,f,indent=2,sort_keys=True)
    finally:
        if staging.exists(): shutil.rmtree(staging)
    return verified()

def main():
    try:
        m=acquire()
        print("DATA_VALIDATED",m["archive_sha256"],m["archive_bytes"],len(m["files_sha256"]))
        return 0
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:
        print("BLOCKED:",e)
        return 2

if __name__=="__main__": raise SystemExit(main())
