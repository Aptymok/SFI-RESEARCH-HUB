#!/usr/bin/env python3
"""Refresh public, derived Research Hub projections from committed Method Lab manifests.
This cannot alter Method Lab, the manually governed research registry, frozen hypotheses,\napprove promotion, mint a RETURN, or publish a DOI.
"""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "REPORTING" / "OBJECT_INDEX.md"
REQUIRED = ("README.md", "FINDINGS.md", "PUBLIC_TRACE.md", "METRICS.json",
            "PROVENANCE.md", "THREATS_TO_VALIDITY.md", "manifest.json")

# The existing transfer inventory also owns exact authorized version intake.
# Receipt integrity binds bytes to an SFI ledger authorization; it is not a
# detached independent signature. The authorized executor must obtain the
# envelope from the authenticated SFI ROOT export operation, not from a client
# form or self-created JSON. Main remains the controlled deployment boundary.
PUBLICATION_RECEIPT = 'PUBLICATION_RECEIPT.json'
EDITORIAL_FILE = 'REALITY_PASSPORT.html'
REQUIRED_11 = (*REQUIRED[:-1], EDITORIAL_FILE, 'manifest.json')
HEX = re.compile(r'^[a-f0-9]{64}$')
SEGMENT = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$')
RECEIPT_KEYS = {'contract','authority','explicitPublicationAuthorization','scope','rawDataIncluded','objectId','objectClass','version','packageHash','target','proposalHash','decisionEventHash','authorizationEventHash','authorizedAt','files','authorityVerification','publicationClaim','receiptHash'}
OBJECT_KEYS = {'objectId','objectClass','title','method','state','epistemicState','returnState','publicationState','summary','confidence','findings','metrics','limitations','lineage','version','experiment'}
MANIFEST_KEYS = {'schema','editorialContract','generatedAt','sourceOfTruth','promotionRequired','rawDataIncluded','object'}
def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode('utf-8')).hexdigest()
def require(condition,message):
    if not condition: raise ValueError(message)
def publication_target(obj):
    oid,version,kind=obj.get('objectId'),obj.get('version'),obj.get('objectClass')
    require(isinstance(oid,str) and SEGMENT.fullmatch(oid) and oid!='SFI-AUDIT-0001','Invalid/restricted public object identity')
    require(isinstance(version,str) and SEGMENT.fullmatch(version),'Unsafe version')
    require(kind in {'AUDIT','RESEARCH','SPECIFICATION','DERIVATIVE','CASE'},'Invalid object class')
    return ('05_AUDITS' if kind=='AUDIT' else '05_RESEARCH_OBJECTS')+'/'+oid+'/versions/'+version
class StaticPassport(HTMLParser):
    # Only the established escaped editorial document format is accepted. No
    # scripts, remote resources, event handlers, iframes or form actions.
    TAGS={'html','head','meta','title','style','body','header','span','div','h1','p','br','aside','h2','table','thead','tbody','tr','th','td','ul','li','footer','small','a'}
    ATTRS={'lang','charset','name','content','class','style','scope','href'}
    inside_style=False
    def handle_starttag(self,tag,attrs):
        require(tag in self.TAGS,'Active/non-editorial Passport HTML tag')
        if tag=='style':self.inside_style=True
        for key,value in attrs:
            require(key in self.ATTRS,'Active/non-editorial Passport HTML attribute')
            if key=='href':
                url=urlsplit(value or '')
                require(url.scheme=='https' and not url.username and not url.password,'Unsafe Passport hyperlink')
            if key=='style':
                require(not re.search(r'url\s*\(|expression\s*\(|@import',value or '',re.I),'Active Passport stylesheet')
    def handle_endtag(self,tag):
        if tag=='style':self.inside_style=False
    def handle_data(self,data):
        if not self.inside_style:return
        require(not re.search(r'@import|url\s*\(|expression\s*\(',data,re.I),'Active Passport stylesheet')
def verify_envelope(envelope):
    require(isinstance(envelope,dict) and set(envelope)=={'schema','receipt','files'} and envelope['schema']=='SFI-RESEARCH-HUB-TRANSPORT-1.0','Unrecognized authenticated transport envelope')
    r=envelope['receipt'];files=envelope['files']
    require(isinstance(r,dict) and set(r)==RECEIPT_KEYS,'Public receipt contains missing/unexpected fields')
    require(r['contract']=='SFI-RESEARCH-HUB-PUBLICATION-AUTHORIZATION-1.0' and r['authority']=='ROOT' and r['explicitPublicationAuthorization'] is True and r['scope']=='EXACT_PUBLIC_DERIVATIVE_ONLY' and r['rawDataIncluded'] is False,'Explicit ROOT exact disclosure authorization required')
    require(r['authorityVerification']=='SFI_LEDGER_BOUND_RECEIPT_NOT_INDEPENDENT_SIGNATURE' and r['publicationClaim']=='AUTHORIZED_FOR_EXACT_TRANSPORT_NOT_YET_READ_BACK','Invalid authority/publication boundary')
    require(all(isinstance(r[k],str) and HEX.fullmatch(r[k]) for k in ['packageHash','proposalHash','decisionEventHash','authorizationEventHash','receiptHash']),'Receipt digest missing/invalid')
    require(canonical_hash({k:v for k,v in r.items() if k!='receiptHash'})==r['receiptHash'],'Authorization receipt digest mismatch')
    try: instant=datetime.fromisoformat(r['authorizedAt'].replace('Z','+00:00'))
    except (AttributeError,ValueError):raise ValueError('Authorization clock missing/invalid')
    require(instant.tzinfo is not None,'Authorization clock must be timezone-aware')
    require(publication_target(r)==r['target'],'Version target mismatch')
    require(isinstance(files,list) and len(files)==len(REQUIRED_11) and all(isinstance(f,dict) and set(f)=={'path','content','sha256'} for f in files),'Unexpected package file set')
    names=[f['path'] for f in files];require(tuple(names)==REQUIRED_11,'Package file order/identity mismatch')
    records=[]
    for f in files:
        require(isinstance(f['content'],str) and canonical_hash(f['content'])==f['sha256'],'Package file identity mismatch')
        raw=f['content'].encode('utf-8')
        records.append({'path':f['path'],'sha256':f['sha256'],'byteSha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    require(records==r['files'],'Receipt file byte identity mismatch')
    require(canonical_hash([{'path':f['path'],'sha256':f['sha256']} for f in files])==r['packageHash'],'Package aggregate hash mismatch')
    StaticPassport().feed(files[-2]['content'])
    manifest=json.loads(files[-1]['content'])
    require(isinstance(manifest,dict) and set(manifest)==MANIFEST_KEYS and manifest['schema']=='SFI-METHOD-LAB-RESEARCH-PACKAGE-1.1' and manifest['editorialContract']=='SFI-RESEARCH-EDITORIAL-1.0' and manifest['sourceOfTruth']=='METHOD_LAB_EVENT_LEDGER' and manifest['promotionRequired'] is True and manifest['rawDataIncluded'] is False,'Manifest public boundary invalid')
    obj=manifest['object']
    require(isinstance(obj,dict) and set(obj)<=OBJECT_KEYS and OBJECT_KEYS-{'experiment'}<=set(obj),'Manifest object has unexpected or missing public fields')
    require(all(obj.get(k)==r[k] for k in ('objectId','objectClass','version')) and obj['publicationState']=='PUBLIC_DERIVATIVE_READY','Manifest/receipt identity or public state mismatch')
    require(obj['epistemicState'] in {'OBSERVED','DERIVED','MIXED','NOT_TESTED','FROZEN_CANDIDATE','WITHHELD'} and obj['returnState'] in {'NOT_APPLICABLE','PENDING','OBSERVED','VERIFIED'},'Unknown epistemic/return state')
    require(not(obj['epistemicState']=='NOT_TESTED' and obj['returnState']=='VERIFIED'),'Untested result cannot claim verified RETURN')
    require(isinstance(obj['findings'],list) and all(isinstance(f,dict) and set(f)=={'id','title','state','summary'} and f['state'] in {'OBSERVED','DERIVED','INFERRED','UNVERIFIED','CONTRADICTED'} for f in obj['findings']),'Unexpected/private finding fields')
    require(isinstance(obj['lineage'],list) and all(isinstance(x,str) and re.fullmatch(r'sha256:[a-f0-9]{64}',x) for x in obj['lineage']),'Private or invalid lineage reference')
    require(isinstance(obj['metrics'],dict) and all(v is None or isinstance(v,(str,int,float,bool)) for v in obj['metrics'].values()),'Unexpected metric shape')
    require(isinstance(obj['limitations'],list) and all(isinstance(v,str) for v in obj['limitations']),'Unexpected limitations')
    if 'experiment' in obj:
        exp=obj['experiment'];require(isinstance(exp,dict) and set(exp)=={'protocol','hypotheses','datasets'} and isinstance(exp['protocol'],str) and isinstance(exp['hypotheses'],list) and isinstance(exp['datasets'],list),'Invalid explicitly public experiment fields')
        require(all(isinstance(h,dict) and set(h)=={'id','statement','falsifier'} and all(isinstance(v,str) for v in h.values()) for h in exp['hypotheses']),'Invalid public hypothesis fields')
        require(all(isinstance(d,dict) and set(d)=={'title','identity','sourceUrl','scope'} and all(isinstance(v,str) for v in d.values()) for d in exp['datasets']),'Invalid public dataset fields')
        for d in exp['datasets']:
            u=urlsplit(d['sourceUrl']);require(u.scheme=='https' and u.hostname and not u.username and not u.password and not u.query and not u.fragment,'Unsafe public dataset URL')
    return manifest
def verify_version_directory(directory,root):
    require(directory.is_dir() and not directory.is_symlink(),'Invalid publication directory')
    require(set(x.name for x in directory.iterdir())==set(REQUIRED_11)|{PUBLICATION_RECEIPT},'Unapproved/missing file in authorized version directory')
    require(all(x.is_file() and not x.is_symlink() for x in directory.iterdir()),'Non-file/symlink publication entry')
    receipt=json.loads((directory/PUBLICATION_RECEIPT).read_text(encoding='utf-8'))
    declared=receipt.get('files',[])
    require(isinstance(declared,list) and len(declared)==len(REQUIRED_11),'Receipt file identities required')
    require([x.get('path') for x in declared]==list(REQUIRED_11),'Receipt path order unsuitable for readback')
    # Read exact bytes; decode UTF-8 without universal-newline conversion.
    files=[{'path':x['path'],'content':(directory/x['path']).read_bytes().decode('utf-8'),'sha256':x['sha256']} for x in declared]
    envelope={'schema':'SFI-RESEARCH-HUB-TRANSPORT-1.0','receipt':receipt,'files':files}
    manifest=verify_envelope(envelope)
    require(directory.resolve().is_relative_to(root.resolve()) and directory.relative_to(root).as_posix()==receipt['target'],'Authorized version stored at wrong path')
    return manifest,receipt
def claim_identity(obj,classes,identities):
    publication_target(obj)
    oid,kind,version=obj['objectId'],obj['objectClass'],obj['version']
    require(classes.get(oid,kind)==kind,'Immutable object class collision')
    require((oid,version) not in identities,'Duplicate object/version identity')
    classes[oid]=kind
    identities.add((oid,version))

def legacy_identities(root):
    classes={};identities=set()
    for prefix in ('05_RESEARCH_OBJECTS','05_AUDITS'):
        for path in sorted((root/prefix).glob('*/manifest.json')):
            manifest=json.loads(path.read_text(encoding='utf-8'))
            obj=manifest.get('object')
            require(manifest.get('schema')=='SFI-METHOD-LAB-RESEARCH-PACKAGE-1.0' and isinstance(obj,dict),'Invalid legacy manifest identity')
            require(obj.get('objectId')==path.parent.name and (obj.get('objectClass')=='AUDIT')==(prefix=='05_AUDITS'),'Legacy manifest path/class mismatch')
            claim_identity(obj,classes,identities)
    return classes,identities

def authorized_versions(root=ROOT):
    root=Path(root)
    classes,identities=legacy_identities(root)
    versions=[]
    for prefix in ('05_RESEARCH_OBJECTS','05_AUDITS'):
        for version_parent in sorted((root/prefix).glob('*/versions')):
            require(version_parent.is_dir() and not version_parent.is_symlink() and not version_parent.parent.is_symlink(),'Unsafe version parent')
            for directory in sorted(version_parent.iterdir()):
                manifest,receipt=verify_version_directory(directory,root)
                claim_identity(manifest['object'],classes,identities)
                versions.append((directory.relative_to(root).as_posix(),manifest,receipt))
    return sorted(versions,key=lambda x:(x[1]['object']['objectId'],x[2]['authorizedAt'],x[1]['object']['version']))
def ingest_authorized_package(envelope,root=ROOT):
    manifest=verify_envelope(envelope);receipt=envelope['receipt'];root=Path(root)
    target=root/receipt['target']
    require(target.resolve().is_relative_to(root.resolve()) and all(not p.is_symlink() for p in (target,*target.parents) if p!=root and p.is_relative_to(root)),'Unsafe publication path')
    versions=authorized_versions(root)
    if target.exists():
        existing,old=verify_version_directory(target,root)
        require(old==receipt,'Immutable version collision: refuse overwrite')
        return {'idempotent':True,'target':receipt['target'],'packageHash':receipt['packageHash'],'readback':'EXACT_LOCAL_BYTES_VERIFIED'}
    classes,identities=legacy_identities(root)
    for _,existing,_ in versions:claim_identity(existing['object'],classes,identities)
    claim_identity(manifest['object'],classes,identities)
    # Exclusive creation prevents overwriting an existing version even on a
    # concurrent attempted ingest. Only our own incomplete directory is removed
    # on failure. An actual Git main commit remains a separate transport action.
    target.parent.mkdir(parents=True,exist_ok=True)
    try:target.mkdir(exist_ok=False)
    except FileExistsError:
        existing,old=verify_version_directory(target,root)
        require(old==receipt,'Immutable version collision: refuse overwrite')
        return {'idempotent':True,'target':receipt['target'],'packageHash':receipt['packageHash'],'readback':'EXACT_LOCAL_BYTES_VERIFIED'}
    try:
        for f in envelope['files']:(target/f['path']).write_bytes(f['content'].encode('utf-8'))
        (target/PUBLICATION_RECEIPT).write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        readback,confirmed=verify_version_directory(target,root)
        require(readback==manifest and confirmed==receipt,'Version readback identity mismatch')
        authorized_versions(root)
    except BaseException:
        shutil.rmtree(target)
        raise
    return {'idempotent':False,'target':receipt['target'],'packageHash':receipt['packageHash'],'readback':'EXACT_LOCAL_BYTES_VERIFIED'}

def packages():
    items = []
    for directory in ("05_RESEARCH_OBJECTS", "05_AUDITS"):
        for manifest_path in sorted((ROOT / directory).glob("*/manifest.json")):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            obj = manifest.get("object")
            if manifest.get("schema") != "SFI-METHOD-LAB-RESEARCH-PACKAGE-1.0" or not isinstance(obj, dict):
                raise ValueError(f"Unrecognized package schema: {manifest_path}")
            if obj.get("objectId") != manifest_path.parent.name:
                raise ValueError(f"Package identity/path mismatch: {manifest_path}")
            for filename in REQUIRED:
                if not (manifest_path.parent / filename).is_file():
                    raise ValueError(f"Incomplete public derivative: {manifest_path.parent / filename}")
            items.append((manifest_path.relative_to(ROOT).parent.as_posix(), manifest, obj))
    for directory,manifest,receipt in authorized_versions():
        items.append((directory,manifest,manifest["object"]))
    return sorted(items, key=lambda entry: (entry[2]["objectId"],entry[0]))

def md(value):
    return str(value if value is not None else "UNKNOWN").replace("|", r"\|").replace("\n", " ").strip()

def render_index(items):
    lines = [
        "# SFI Research Hub — transferred research objects",
        "",
        "Generated deterministically from public Method Lab package manifests committed to this repository.",
        "This is a **repository inventory**, not a scientific evaluation, promotion decision, external",
        "execution RETURN, GitHub Release, or Zenodo/DOI publication receipt.",
        "",
        "| Object | Version | Epistemic state | Source publication state | Public package | RETURN | Source snapshot |",
        "|---|---|---|---|---|---|---|",
    ]
    for directory, manifest, obj in items:
        title = md(obj.get("title", obj["objectId"]))
        link = f"../{directory}/README.md"
        lines.append(
            f"| [{title}]({link}) | {md(obj.get('version'))} | {md(obj.get('epistemicState'))} "
            f"| {md(obj.get('publicationState'))} | PRESENT_IN_GITHUB | {md(obj.get('returnState'))} "
            f"| {md(manifest.get('generatedAt'))} |"
        )
    if not items:
        lines.append("| No transferred public packages | — | — | — | — | — | — |")
    lines.extend([
        "",
        "### Authority and update boundaries",
        "",
        "- Package presence proves only that the public files are present in this repository.",
        "- Publication state is **reported by the frozen manifest**, not a live reread of Method Lab.",
        "- Later Method Lab changes require a separately authorized, exact-version/package-hash transport.",
        "- Only an authorized observation and contrast may upgrade an empirical claim or RETURN.",
        "- Hypotheses, frozen specifications, citation metadata, release notes and DOI metadata are",
        "  **not** rewritten by this inventory. Their own evidence, review and authority gates apply.",
        "- The original research-program assessment remains in STATUS.md with its historical date.",
        "",
    ])
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if projections have drifted.")
    parser.add_argument("--ingest", type=Path, help="Verified exact public envelope obtained from authorized SFI export; local checkout only.")
    args = parser.parse_args()
    if args.ingest:
        require(not args.check,"Choose --ingest or --check")
        result=ingest_authorized_package(json.loads(args.ingest.read_text(encoding="utf-8")))
        print(json.dumps(result))
    items = packages()
    expected = {INDEX: render_index(items)}
    drift = [p for p, content in expected.items() if not p.exists() or p.read_text(encoding="utf-8") != content]
    if args.check:
        if drift:
            raise SystemExit("Stale Hub projections: " + ", ".join(str(p.relative_to(ROOT)) for p in drift))
        print(f"Hub projections in sync: {len(items)} public package(s).")
        return
    for path in drift:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected[path], encoding="utf-8")
        print(f"Updated {path.relative_to(ROOT)}")
    print(f"Indexed {len(items)} public Method Lab package(s).")

if __name__ == "__main__":
    main()
