#!/usr/bin/env python3
"""Build the Research Hub from the public catalogue, public ledger and public files.

No live credentials, private Method Lab records, provider data, or external downloads
are required. Only scoped public repository files are copied, not the repository.
A public catalogue relation is never promoted into a scientific result.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote, unquote, urlsplit

from sync_research_hub import authorized_versions, REQUIRED_11, PUBLICATION_RECEIPT, EDITORIAL_FILE
from sft_visuals import sft_atlas

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT/'site'
REGISTRY = ROOT/'00_REGISTRY'
CANONICAL = 'https://research.systemfriction.org'
HUB = 'Aptymok/SFI-RESEARCH-HUB'
PUBLIC_ROOTS = {'00_REGISTRY','01_INDIVIDUATION','02_AI_OBSERVABILITY','03_SYSTEM_FRICTION_THEORY','04_CHI_2027','05_RESEARCH_OBJECTS','05_AUDITS','06_EVALUATIONS','REPORTING','GOVERNANCE','RUNNERS','SHARED','RELEASE_CANDIDATES'}
PUBLIC_ROOT_FILES = {'README.md','START_HERE.md','STATUS.md','REPRODUCE.md','GOVERNANCE.md','CITATION.cff','RELEASES_AND_ZENODO.md'}
PUBLIC_EXT = {'.md','.pdf','.json','.csv','.txt','.tex','.yaml','.yml','.cff','.py','.js','.mjs','.ts','.bib','.ipynb'}
# Only explicit scholarly surfaces, never private operational instructions or dotfiles.
BLOCKED = {'ACTION_REQUIRED_FROM_FOUNDER.md','lab-bridge','.github','.git','private','internal','secrets','credentials','permissions','__pycache__'}

def E(x): return escape(str(x if x is not None else ''), quote=True)
def state(s): return str(s or 'Not recorded').replace('_',' ').capitalize()
def object_url(i): return '/objects/'+quote(i,safe='')+'/'
def output_url(i): return '/publications/'+quote(i,safe='')+'/'
def evidence_url(i): return '/evidence/'+quote(i,safe='')+'/'
def hyp_url(i): return '/hypotheses/'+quote(i,safe='')+'/'
def source_url(p): return '/sources/'+quote(str(p),safe='/')+'/read/'
def public_doc_url(i): return '/public-documents/'+quote(i,safe='')+'/'
def document_url(p): return '/documents/'+quote(str(p),safe='/')
def external(u,label):
    if urlsplit(u).scheme != 'https':
        return E(label)
    return f'<a href="{E(u)}" target="_blank" rel="noopener noreferrer">{E(label)} ↗</a>'
def link(u,label,klass=''):
    return f'<a href="{E(u)}"'+(f' class="{E(klass)}"' if klass else '')+f'>{E(label)}</a>'
def tags(s,klass='neutral'): return f'<span class="label {klass}">{E(state(s))}</span>'
def sectionhead(k,title,desc):
    return f'<header class="sectionhead"><div><div class="kicker">{E(k)}</div><h2>{E(title)}</h2></div><p>{E(desc)}</p></header>'
def content(k,title,desc,body):
    return f'<main><section class="section"><div class="shell">{sectionhead(k,title,desc)}{body}</div></section></main>'
def panel(k,title,desc,body,aside):
    return f'<main><section class="section detail-page"><div class="shell"><div class="route-back"><a href="/program/">← Research program</a><a href="/archive/">Research archive</a></div><div class="dossier-grid"><article class="dossier-main record-detail"><header class="content-head"><div class="kicker">{E(k)}</div><h1>{E(title)}</h1><p>{E(desc)}</p></header>{body}</article><aside class="dossier-aside" id="record-passport"><div class="reader-passport corner"><div class="passport-mast"><span class="mono">REALITY PASSPORT</span><span class="passport-dot"></span></div>{aside}</div></aside></div></div></section></main>'
def facts(items):
    return '<dl>'+''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k,v in items if v is not None and v != '')+'</dl>'
def card(k,title,summary,url,status=None):
    return f'<article class="research-card corner"><div class="card-top"><span class="mono muted">{E(k)}</span>{tags(status) if status else ""}</div><div class="card-body"><h3>{E(title)}</h3><p>{E(summary)}</p></div>{link(url,"Open record →","card-link")}</article>'
def grid(items): return '<div class="record-grid">'+''.join(items)+'</div>'
def detail_links(items): return '<div class="source-list">'+''.join(items)+'</div>'
def current_commit():
    if os.getenv('VERCEL_GIT_COMMIT_SHA'):
        return os.environ['VERCEL_GIT_COMMIT_SHA']
    try:
        return subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        return None

def public_files(explicit_files, authorized_paths=frozenset()):
    paths=[]
    for base in sorted(PUBLIC_ROOTS):
        d=ROOT/base
        if not d.exists(): continue
        for p in d.rglob('*'):
            rel=p.relative_to(ROOT)
            if not p.is_file() or p.is_symlink(): continue
            if any(part.startswith('.') or part.lower() in {x.lower() for x in BLOCKED} for part in rel.parts): continue
            # Every file under a versioned transport directory must be explicitly
            # admitted by the exact authorized package verifier, never recursive copy.
            if len(rel.parts)>=3 and rel.parts[0] in {'05_RESEARCH_OBJECTS','05_AUDITS'} and rel.parts[2]=='versions':
                if rel.as_posix() in authorized_paths:paths.append(rel.as_posix())
                continue
            if p.suffix.lower()=='.pdf' and rel.as_posix() not in explicit_files: continue
            if p.suffix.lower() in PUBLIC_EXT and (p.stat().st_size<=50*1024*1024 or rel.as_posix() in explicit_files):
                paths.append(rel.as_posix())
    return sorted(set(paths)|{p for p in PUBLIC_ROOT_FILES if (ROOT/p).is_file()})
def file_title(p,raw):
    if p.lower().endswith('.md'):
        m=re.search(r'^#\s+(.+)$',raw.decode('utf-8',errors='replace'),re.M)
        if m: return m.group(1).strip()
    return p.rsplit('/',1)[-1]
def md_view(raw):
    # Text-first Markdown rendering: no document HTML or arbitrary script is trusted.
    out=[]; pending=[]; code=[]
    in_code=False
    def flush():
        if pending: out.append('<p>'+E(' '.join(pending))+'</p>');pending.clear()
    for l in raw.splitlines():
        if l.startswith('```'):
            if in_code:
                out.append('<pre>'+E('\n'.join(code))+'</pre>');code.clear()
            else: flush()
            in_code=not in_code
        elif in_code:
            code.append(l)
        elif not l.strip():
            flush()
        elif re.match(r'^#{1,6}\s+',l):
            flush();out.append('<h3>'+E(re.sub(r'^#{1,6}\s+','',l))+'</h3>')
        elif l.startswith(('|','- ','* ','> ','  ')):
            flush();out.append('<p>'+E(l)+'</p>')
        else:
            pending.append(l)
    flush()
    if code: out.append('<pre>'+E('\n'.join(code))+'</pre>')
    return ''.join(out)

class Builder:
    def __init__(self,out):
        self.out=out
        self.raw=(REGISTRY/'PUBLIC_RESEARCH_CATALOGUE.json').read_bytes()
        self.cat=json.loads(self.raw)
        self.objects={x['id']:x for x in self.cat['research_objects']}
        # Merge only the presentation view, never rewrite the shared canonical
        # catalogue bytes or frozen hypotheses. Same object identity, version history.
        self.versions={}
        self.authorized_paths=set()
        for directory,manifest,receipt in authorized_versions(ROOT):
            obj=manifest['object'];oid=obj['objectId']
            self.versions.setdefault(oid,[]).append((directory,manifest,receipt))
            for name in (*REQUIRED_11,PUBLICATION_RECEIPT):self.authorized_paths.add(directory+'/'+name)
        for oid,versions in self.versions.items():
            directory,manifest,receipt=versions[-1];obj=manifest['object']
            if oid not in self.objects:
                self.objects[oid]={'id':oid,'title':obj['title'],'record_type':'Authorized Method Lab public derivative','scientific_state':obj['epistemicState'],'source_version':obj['version'],'registered_at':receipt['authorizedAt'][:10],'summary':obj['summary'],'claim_boundary':' · '.join(obj['limitations']),'sources':[]}
        self.editorial_raw=(REGISTRY/'PUBLIC_EDITORIAL_INDEX.json').read_bytes()
        self.editorial=json.loads(self.editorial_raw)
        if self.editorial.get('coverage')!='MINIMUM_VERIFIED_NOT_COMPLETE':
            raise ValueError('Editorial coverage must not claim completeness')
        self.essays=self.editorial['entries']
        essay_ids=set(); essay_urls=set()
        for row in self.essays:
            u=urlsplit(row['url'])
            if (u.scheme!='https' or u.netloc!='medium.com' or not u.path.startswith('/@systemfriction/')
                or u.query or u.fragment or row['record_type']!='PUBLISHED_ESSAY'
                or row['id'] in essay_ids or row['url'] in essay_urls or not row['title']
                or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',row['date'])):
                raise ValueError('Invalid or duplicate public editorial reference')
            essay_ids.add(row['id']); essay_urls.add(row['url'])
        self.outputs={x['id']:x for x in self.cat['editorial_outputs']}
        self.evidence={x['id']:x for x in self.cat['related_evidence_records']}
        self.ledger=list(csv.DictReader((REGISTRY/'HYPOTHESIS_LEDGER.csv').open(encoding='utf-8',newline='')))
        self.commit=current_commit()
        self.public_docs={x['id']:x for x in self.cat.get('public_documents',[])}
        legacy_pdf='05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf'
        self.explicit_files={legacy_pdf}
        self.explicit_bytes={}
        for d in self.public_docs.values():
            for f in d.get('files',[]):
                path=f['path'];candidate=(ROOT/path)
                rel=Path(path)
                if not self.valid_document_path(path) or rel.suffix.lower() not in PUBLIC_EXT:
                    raise ValueError('Invalid public document path: '+path)
                parts=f.get('parts',[])
                if parts:
                    if rel.suffix.lower()!='.pdf' or candidate.exists():
                        raise ValueError('Ambiguous multipart public PDF: '+path)
                    chunks=[]
                    for index,part in enumerate(parts,1):
                        part_path=part['path']
                        if part_path!=path+f'.part{index:02d}' or not self.valid_document_path(part_path):
                            raise ValueError('Invalid explicit multipart sequence: '+part_path)
                        part_file=ROOT/part_path
                        if not part_file.is_file():
                            raise ValueError('Explicit public document part missing: '+part_path)
                        chunk=part_file.read_bytes()
                        if len(chunk)!=part['bytes'] or sha256(chunk).hexdigest()!=part['sha256']:
                            raise ValueError('Public document part identity mismatch: '+part_path)
                        chunks.append(chunk)
                    raw=b''.join(chunks)
                else:
                    if not candidate.is_file():
                        raise ValueError('Explicit public document missing: '+path)
                    raw=candidate.read_bytes()
                if sha256(raw).hexdigest()!=f['sha256'] or len(raw)!=f['bytes']:
                    raise ValueError('Public document identity mismatch: '+path)
                if path in self.explicit_bytes and self.explicit_bytes[path]!=raw:
                    raise ValueError('Conflicting public document identity: '+path)
                self.explicit_bytes[path]=raw
                self.explicit_files.add(path)
        self.paths=sorted(set(public_files(self.explicit_files,self.authorized_paths))|set(self.explicit_bytes))
        if self.authorized_paths-set(self.paths):raise ValueError('Verified version file excluded from public build')
        if self.explicit_files-set(self.paths):
            raise ValueError('Explicit document path excluded from public build: '+str(self.explicit_files-set(self.paths)))
        self.files={}
        self.sources={}
        self.archive=[]
        self.routes=[]
        self.templates={p.stem:p.read_text() for p in (SITE/'templates').glob('*.html')}
        self.aliases={'a':'SFI-A','b':'SFI-B','c0':'SFI-C0','c1':'SFI-C1','chi':'SFI-CHI27','mihm':'SFI-MIHM-FOUNDATION-001','mihmt':'SFI-MIHM-T-EXP-001','nyc':'WS-MANHATTAN','formal':'WS-FORMAL','knight':'SFI-KNIGHT-2012-TRIPLE-RESEARCH-001','rc':'SFI-RC-2026-METHOD-001','rch1':'SFI-RC-H1-001'}
        self.nav={'top':'/','methodology':'/methodology/','program':'/program/','research':'/publications/','hypotheses':'/hypotheses/','evaluation':'/evidence/','reproduce':'/#reproduce','citation':'/citation/','agents':'/agents/','archive':'/archive/'}
    @staticmethod
    def valid_document_path(path):
        rel=Path(path)
        candidate=ROOT/rel
        return bool(rel.parts and not rel.is_absolute() and '..' not in rel.parts and rel.parts[0] in PUBLIC_ROOTS and not any(x.startswith('.') or x.lower() in {k.lower() for k in BLOCKED} for x in rel.parts) and not candidate.is_symlink() and candidate.resolve().is_relative_to(ROOT.resolve()))
    def read_file(self,path):
        return self.explicit_bytes[path] if path in self.explicit_bytes else (ROOT/path).read_bytes()
    def write(self,path,data):
        p=self.out/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data if isinstance(data,bytes) else data.encode())
    def json(self,path,data): self.write(path,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    def source_ref(self,s):
        typ=s['source_kind']
        if typ=='repository_file':
            p=s['path']
            if s['repository']==HUB and p in self.files and self.files[p]['sha256']==s['sha256']:
                return source_url(p)
            # Preserve immutable source identities even if current repository file has changed.
            key=sha256((s['repository']+'\0'+s['commit']+'\0'+p).encode()).hexdigest()[:24]
            self.sources[key]=s
            return '/references/'+key+'/'
        if typ=='public_document':
            p=s['path']
            if p not in self.files or self.files[p]['sha256']!=s['sha256']:
                raise ValueError('Public document source identity mismatch: '+p)
            return source_url(p)
        if typ=='synchronized_analysis_artifact':
            p='00_REGISTRY/'+s['relative_path']
            if p not in self.files or self.files[p]['sha256']!=s['sha256'] or self.files[p]['bytes']!=s['bytes']:
                raise ValueError('Synchronized analysis source identity mismatch: '+p)
            return source_url(p)
        return s.get('url','')
    def source_links(self,sources):
        links=[]
        for s in sources:
            u=self.source_ref(s); title=s.get('path',s.get('relative_path',s.get('role','External reference')))
            if u.startswith('/'):
                links.append(link(u,title+' →'))
            elif u:
                links.append('<div>'+external(u,title)+'</div>')
        return detail_links(links)
    def fragment(self,name):
        markup=self.templates[name]
        markup=re.sub(r'\s+hidden(?:="")?(?=>|\s)','',markup)
        # Convert old design's navigation-only fragment addresses into independent routes.
        def route(m):
            old=unquote(m.group(1))
            if old.startswith('doc-'):
                p=old[4:]
                if p.startswith('sfi:'):
                    path=p[4:]
                    candidates=[s for x in [*self.objects.values(),*self.evidence.values()] for s in x.get('sources',[]) if s.get('repository')=='Aptymok/system-friction' and s.get('path')==path]
                    new=self.source_ref(candidates[0]) if candidates else '/archive/'
                else:
                    new=source_url(p) if p in self.files else '/archive/'
            elif old.startswith('object-'):
                alias=old[7:]; oid=self.aliases.get(alias,alias)
                new=object_url(oid) if oid in self.objects else '/program/'
            elif old.startswith('rc-'):
                new=('#'+old) if name=='article' else '/publications/reality-chain/#'+old
            else: new=self.nav.get(old,'#'+old)
            return 'href="'+E(new)+'"'
        markup=re.sub(r'href="#([^"]+)"',route,markup)
        markup=re.sub(r'<button([^>]*?)data-object="([^"]+)"([^>]*)>(.*?)</button>',lambda m: '<a'+m[1]+'href="'+E(object_url(self.aliases[m[2]]))+'"'+m[3]+'>'+m[4]+'</a>',markup,flags=re.S)
        if name=='header':
            markup=re.sub(r'<button class="searchbtn" id="search-trigger"(.*?)</button>',r'<a class="searchbtn" href="/archive/"\1</a>',markup,flags=re.S)
            markup=markup.replace('<a class="searchbtn" href="/archive/" aria-label="Search archive">','<a class="searchbtn" href="/archive/" aria-label="Search archive">')
            markup=markup.replace('>Reproduce</a>', '>Reproduce</a><a href="/archive/">Archive</a>')
        return markup
    def source_drawer(self,route):
        """Native public-source context, not an evaluation or a claim of authority."""
        route=unquote(route)
        title='The public research record'
        boundary='Repository presence, institutional registration, publication, evidence and empirical adjudication are distinct. Each document and result retains its own disclosed provenance, source version and claim boundary.'
        local_links=[]
        record=None
        for prefix,collection in (('/objects/',self.objects),('/evidence/',self.evidence),('/publications/',self.outputs),('/public-documents/',self.public_docs)):
            key=route.removeprefix(prefix).strip('/') if route.startswith(prefix) else ''
            if key in collection: record=collection[key];break
        if route=='/publications/reality-chain/': record=self.objects.get('SFI-RC-2026-METHOD-001')
        if record:
            title=record.get('title') or record.get('topic') or record.get('id') or title
            boundary=record.get('claim_boundary') or record.get('evidence_relationship') or record.get('next_scientific_gate') or boundary
            for src in record.get('sources',[]):
                url=self.source_ref(src)
                label=src.get('path') or src.get('relative_path') or src.get('role') or 'Public source'
                local_links.append(link(url,label+' →') if url.startswith('/') else external(url,label))
            for f in record.get('files',[]):
                local_links.append(link(source_url(f['path']),f.get('title',f['path'])+' →'))
            for oid in record.get('depends_on_research_objects',record.get('related_research_objects',[])):
                if oid in self.objects:local_links.append(link(object_url(oid),self.objects[oid]['title']+' →'))
            for eid in record.get('related_evidence_ids',[]):
                if eid in self.evidence:local_links.append(link(evidence_url(eid),eid+' →'))
        elif route.startswith('/sources/') and route.endswith('/read/'):
            path=route[len('/sources/'):-len('/read/')]
            if path in self.files:
                file=self.files[path]
                title=file['title']
                boundary='Exact public source bytes · SHA-256 '+file['sha256']+'. The record does not confer empirical validation or operational authority.'
                local_links.append(link(document_url(path),'Original public document ↗'))
        elif route.startswith('/references/'):
            ref=self.sources.get(route.removeprefix('/references/').strip('/'))
            if ref:
                title=ref['path']
                boundary='Immutable source reference · pinned commit '+ref['commit']+'. The local build does not substitute newer source bytes.'
                local_links.append(external(ref['url'],'Exact cited source repository'))
        elif route.startswith('/hypotheses/'):
            title='Falsification and evidence linkage'
            boundary='The registry lists states, falsifiers and supporting/contradictory links. A contextual result is not automatically formal adjudication of a registered hypothesis.'
            if '00_REGISTRY/HYPOTHESIS_LEDGER.csv' in self.files:
                local_links.append(link(source_url('00_REGISTRY/HYPOTHESIS_LEDGER.csv'),'Exact hypothesis ledger →'))
            local_links.append(link('/evidence/','Related public evidence →'))
        if route.startswith('/objects/'):
            oid=route.removeprefix('/objects/').strip('/')
            if oid in self.versions:
                directory,manifest,receipt=self.versions[oid][-1]
                local_links.extend([link(source_url(directory+'/manifest.json'),'Latest authorized manifest →'),link(source_url(directory+'/'+PUBLICATION_RECEIPT),'Exact authorization receipt →'),link(source_url(directory+'/'+EDITORIAL_FILE),'Original Reality Passport →')])
        counts=[(len(self.files),'Public source files'),(len(self.objects),'Research objects'),(len(self.evidence),'Evidence records'),(len(self.outputs),'Editorial records'),(len(self.ledger),'Hypothesis ledger entries'),(len(self.public_docs),'Public document records')]+([(sum(len(v) for v in self.versions.values()),'Authorized public versions')] if self.versions else [])
        globals_=[link('/data/public-research-catalogue.json','Canonical public catalogue ↗'),link('/archive/','Search the source archive →'),link('/program/','Research program →'),link('/evidence/','Evidence and evaluation →'),link('/citation/','Citation and governance →'),external('https://github.com/'+HUB,'Research Hub on GitHub ↗')]
        if 'GOVERNANCE.md' in self.files:globals_.append(link(source_url('GOVERNANCE.md'),'Research governance source →'))
        context='<details open><summary>Record context</summary><h3>'+E(title)+'</h3><p>'+E(boundary)+'</p></details>'
        if local_links:
            context+='<details open><summary>'+str(len(local_links))+' linked records &amp; sources</summary><div class="drawer-links">'+''.join(local_links)+'</div></details>'
        return '<aside class="source-context-panel" id="source-context-panel" role="dialog" aria-modal="false" aria-labelledby="source-context-title" hidden><div class="source-drawer-heading"><span class="mono">Research / public record</span><button type="button" id="source-context-close" aria-label="Close source context">×</button></div><h2 id="source-context-title" tabindex="-1">Source context and measurement limits</h2><p>Public sources are retained with identity, version and limitations. No private Method Lab evidence, scientific promotion or institutional authority is inferred.</p>'+context+'<details open><summary>Public catalogue · '+E(self.cat['as_of'])+'</summary><dl class="drawer-counts">'+''.join('<dt>'+E(label)+'</dt><dd>'+str(n)+'</dd>' for n,label in counts)+'</dl></details><details open><summary>Inspect public sources</summary><div class="drawer-links">'+''.join(globals_)+'</div></details></aside>'
    def shortcuts(self,route,body):
        # Each pictogram opens a real destination; no placeholder controls.
        context='#reader-passport' if route=='/publications/reality-chain/' else ('#record-passport' if 'id="record-passport"' in body else '/citation/')
        return '<nav class="research-shortcuts" aria-label="Research tools"><button type="button" data-sources-trigger aria-label="Open source context" aria-controls="source-context-panel" aria-expanded="false" title="Source context"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path d="M5 6h14M5 12h14M5 18h14"/><circle cx="8" cy="6" r="1.5" fill="currentColor"/><circle cx="15" cy="12" r="1.5" fill="currentColor"/><circle cx="10" cy="18" r="1.5" fill="currentColor"/></svg></button><a href="/archive/#archive-query" aria-label="Search public archive" title="Search archive"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><circle cx="10" cy="10" r="5.5"/><path d="m14 14 5 5"/></svg></a><a href="'+E(context)+'" aria-label="Citation or Reality Passport" title="Citation / Reality Passport"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true"><path d="M6 4h12v16H6zM9 8h6M9 12h6M9 16h4"/></svg></a></nav>'
    def status_footer(self):
        clocks=''.join('<span class="status-clock"><b>'+label+'</b> <time data-hub-clock="'+key+'">—</time></span>' for label,key in [('NYC','America/New_York'),('UTC','UTC'),('LOCAL','local')])
        return '<footer class="hub-statusbar" role="contentinfo" aria-label="Public catalogue status and reference clocks"><div class="shell status-inner"><div class="status-clocks" aria-label="Live reference clocks">'+clocks+'</div><a class="status-catalogue" href="/data/public-research-catalogue.json"><span>PUBLIC RESEARCH CATALOGUE</span><span> · '+E(self.cat['as_of'])+' · '+str(len(self.cat['research_objects']))+' OBJECTS / '+str(len(self.evidence))+' EVIDENCE'+(' · '+str(sum(len(v) for v in self.versions.values()))+' AUTHORIZED VERSIONS' if self.versions else '')+'</span></a></div></footer>'
    def page(self,route,title,body,desc='',extra='',index=True):
        path='index.html' if route=='/' else route.strip('/')+'/index.html'
        canonical=CANONICAL+route
        head=f'<title>{E(title)} | SFI Research Hub</title><meta name="description" content="{E(desc or title+" · System Friction Institute Research Hub.")}"><link rel="canonical" href="{E(canonical)}"><meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:url" content="{E(canonical)}"><link rel="icon" type="image/svg+xml" href="/icon.svg"><link rel="stylesheet" href="/assets/institutional-brand.css"><link rel="stylesheet" href="/assets/hub.css">{extra}'
        if not index: head+='<meta name="robots" content="noindex,follow">'
        self.write(path,'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+head+'</head><body><div class="research-rail" aria-hidden="true"></div>'+self.fragment('header').replace('<!--PUBLIC_SOURCE_COUNT-->',str(len(self.files)))+self.source_drawer(route)+body+self.shortcuts(route,body)+self.status_footer()+'<script defer src="/assets/hub.js"></script></body></html>')
        if index: self.routes.append(route)
    def materialize(self):
        for p in self.paths:
            raw=self.read_file(p)
            title=file_title(p,raw)
            item={'title':title,'path':p,'repository':HUB,'commit':self.commit,'sha256':sha256(raw).hexdigest(),'bytes':len(raw),'url':source_url(p),'text': '' if p.lower().endswith('.pdf') else raw.decode('utf-8',errors='replace')[:120000]}
            self.files[p]=item
            self.archive.append(item)
            self.write('documents/'+p,raw)
    def object_links(self,ids):
        return detail_links([link(object_url(i),self.objects[i]['title']+' →') for i in ids if i in self.objects])
    def result_links(self,ids):
        return detail_links([link(evidence_url(i),i+' →') for i in ids if i in self.evidence])
    def registration(self,record):
        data=record.get('method_lab_registration')
        if not data:return ''
        if isinstance(data,str): return facts([('Method Lab registration',data)])
        if isinstance(data,dict):
            available=[(k.replace('_',' ').capitalize(),v) for k,v in data.items() if k in {'status','state','registration_state','registered_at','visibility','version','authority','scope','disclosure','epistemic_class','record_class','verification','object_id','record_version','meaning'} and isinstance(v,(str,int,float,bool))]
            return '<h3>Method Lab registration</h3>'+facts(available) if available else ''
        return ''
    def authorized_version_history(self,oid):
        versions=self.versions.get(oid,[])
        if not versions:return ''
        output='<section class="methodology-registry authorized-version-history" id="authorized-versions"><h2>Authorized public versions</h2><p>Institutional authorization is distinct from scientific validity. The most recently authorized public version is shown first; previous bytes, negative and inconclusive findings are retained.</p>'
        for index,(directory,manifest,receipt) in enumerate(reversed(versions)):
            o=manifest['object'];exp=o.get('experiment')
            output+='<details'+(' open' if index==0 else '')+'><summary>'+E(o['version'])+' · '+E(receipt['authorizedAt'])+' · '+E(o['state'])+'</summary>'
            output+=facts([('Object version',o['version']),('Source snapshot',manifest['generatedAt']),('Authorized at',receipt['authorizedAt']),('Scientific state',o['epistemicState']),('Recorded result state',o['state']),('RETURN state',o['returnState']),('Captured publication state',o['publicationState']),('Public summary',o['summary']),('Package hash',receipt['packageHash']),('Authorization event hash',receipt['authorizationEventHash']),('Verification boundary','Hash-bound SFI ledger receipt; not an independent signature or empirical certification.')])
            output+='<h3>Protocol</h3><p>'+E(exp['protocol'] if exp and exp['protocol'] else 'MISSING — no explicitly authorized public protocol description in this version.')+'</p>'
            output+='<h3>Hypotheses and falsification</h3>'
            if exp and exp['hypotheses']:
                for h in exp['hypotheses']:output+=facts([('Hypothesis',h['id']),('Statement',h['statement']),('Falsifier',h['falsifier'])])
            else:output+='<p>MISSING — no explicitly authorized public hypothesis description in this version.</p>'
            output+='<h3>Datasets and source scope</h3>'
            if exp and exp['datasets']:
                for d in exp['datasets']:
                    output+=facts([('Dataset',d['title']),('Identity/version',d['identity']),('Public scope',d['scope'])])
                    if d.get('sourceUrl'):output+='<p>'+external(d['sourceUrl'],'Declared public source')+'</p>'
            else:output+='<p>MISSING — no explicitly authorized dataset description in this version.</p>'
            output+='<h3>Results, negatives and limitations</h3>'
            if o['findings']:
                for f in o['findings']:output+=facts([('Finding',f['id']+' · '+f['title']),('Epistemic state',f['state']),('Statement',f['summary'])])
            else:output+='<p>No public finding registered in this snapshot.</p>'
            if o['metrics']:output+=facts(list(o['metrics'].items()))
            output+='<ul>'+''.join('<li>'+E(x)+'</li>' for x in o['limitations'])+'</ul>'
            output+='<h3>Exact published package and Reality Passport</h3>'+detail_links([link(source_url(directory+'/'+name),name+' →') for name in (*REQUIRED_11,PUBLICATION_RECEIPT)])
            output+='</details>'
        return output+'</section>'
    def research(self):
        # Program dates remain provenance-specific, not invented start/end dates.
        rows=[]
        dates={x['research_object']:x['registered_at'] for x in self.ledger}
        for oid,o in self.objects.items():
            date=o.get('registered_at') or dates.get(oid)
            if oid in ['SFI-A','SFI-B','SFI-C0','SFI-C1','SFI-CHI27']: date=date or '2026-08-19'
            if not date and oid=='SFI-RC-2026-METHOD-001': date='2026-11-16'
            if not date:
                # Only a dated evidence record is used as a traceable evidence date, not a start date.
                linked=[e['date'] for e in self.evidence.values() if oid in e['related_research_objects']]
                date=next((d for d in linked if re.fullmatch(r'\d{4}-\d\d-\d\d',d)),None)
            rows.append((str(date or '9999'),oid,o))
            evid=[e['id'] for e in self.evidence.values() if oid in e['related_research_objects']]
            out=[x for x in self.outputs.values() if oid in x['depends_on_research_objects']]
            body=facts([('Scientific state',state(o['scientific_state'])),('Source version',o.get('source_version')),('Record class',o.get('record_type')),('Claim boundary',o['claim_boundary'])])
            body+=self.registration(o)
            body+=self.authorized_version_history(oid)
            if o.get('summary'):body+=f'<p>{E(o["summary"])}</p>'
            if oid=='SFI-C0': body+=sft_atlas(self.evidence)
            if oid=='SFI-RC-2026-METHOD-001': body+=link('/publications/reality-chain/','Read full article →','btn gold')
            body+='<h2>Source records</h2>'+self.source_links(o.get('sources',[]))
            # Documents deposited under an existing object folder become visible inside its own dossier.
            local_files=[p for p in self.files if p.startswith('05_RESEARCH_OBJECTS/'+oid+'/') and p not in self.authorized_paths]
            published=[d for d in self.public_docs.values() if oid in d.get('related_research_objects',[])]
            if published: body+='<h2>Public research documents</h2>'+detail_links([link(public_doc_url(d['id']),d['title']+' →') for d in published])
            if local_files: body+='<h2>Public package documents</h2>'+detail_links([link(source_url(p),self.files[p]['title']+' →') for p in local_files])
            body+='<h2>Related evidence</h2><p class="muted">Contextual records only. A related record is not necessarily an adjudication of a frozen hypothesis.</p>'+(self.result_links(evid) if evid else '<p>No related evidence record is currently linked in this public catalogue.</p>')
            body+='<h2>Editorial outputs</h2>'+detail_links([link(output_url(x['id']),x['topic']+' →') for x in out])
            if oid in dates: body+=link('/hypotheses/#'+oid,'Inspect hypotheses →','btn paper')
            aside=facts([('Object',oid),('Scientific state',state(o['scientific_state'])),('Source version',o.get('source_version')),('Catalogue',self.cat['catalogue_id']),('Published scope','Publicly attributable record; not the private Method Lab ledger')])+link('/data/public-research-catalogue.json','Exact catalogue JSON ↗')
            self.page(object_url(oid),o['title'],panel('Research object',o['title'],o['claim_boundary'],body,aside),o['claim_boundary'])
        timeline='<div class="timeline-list">'+''.join(f'<a class="timeline-row" href="{object_url(oid)}"><span class="timeline-date">{E(date if date!="9999" else "Date not recorded")}</span><span class="timeline-node"></span><span class="timeline-body"><span class="mono muted">{E(oid)}</span><h3>{E(o["title"])}</h3><small>{E(o.get("source_version") or "Catalogue record")}</small></span>{tags(o["scientific_state"])}<span class="timeline-arrow">→</span></a>' for date,oid,o in sorted(rows))+'</div>'
        self.page('/program/','Research program',content('Research program / chronology','Research, through time.','Dates indicate registry or source-evidence records, not universal start or completion dates. Undated catalogue records are explicitly labeled.',timeline+link('/data/public-research-catalogue.json','Machine-readable catalogue ↗','btn paper')))
    def publications(self):
        groups={}
        for pid,o in self.outputs.items():
            state_label=o['editorial_state']
            group='Existing research outputs' if state_label.startswith('EXISTING') else ('Future research' if state_label.startswith('FUTURE') else 'Candidate manuscripts')
            groups.setdefault(group,[]).append(card(pid,o['topic'],o['next_scientific_gate'],output_url(pid),state_label))
            body=facts([('Editorial state',state(state_label)),('Scientific gate',o['next_scientific_gate']),('Credited authors',', '.join(o.get('credited_authors',[]))),('DOI',o.get('doi'))])
            if o.get('doi'): body+=external('https://doi.org/'+o['doi'],'DOI record '+o['doi'])
            if pid=='SFI-PORTFOLIO-01':body+=link('/publications/reality-chain/','Read full article →','btn gold')
            body+='<h2>Research objects</h2>'+self.object_links(o['depends_on_research_objects'])
            body+='<h2>Related results</h2><p>'+E(o.get('evidence_relationship','Related records are not direct manuscript adjudication.'))+'</p>'+self.result_links(o['related_evidence_ids'])
            aside=facts([('Editorial identifier',pid),('Record type','Editorial portfolio; not a new Method Lab object'),('State',state(state_label)),('Catalogue',self.cat['catalogue_id'])])
            self.page(output_url(pid),o['topic'],panel('Editorial record',o['topic'],o['next_scientific_gate'],body,aside))
        feature='<div class="home-feature"><div><span class="mono muted">FEATURED WORKING PAPER · 16 NOV 2026</span><h3>Institutional Reality as a Correctible Evidence Chain</h3><p>Read the article with its contextual Reality Passport and exact repository PDF.</p></div>'+link('/publications/reality-chain/','Read article →','btn gold')+'</div>'
        editorial_header='<div class="methodology-registry">'+sectionhead('External public writing','Published essays and public commentary',f'{len(self.essays)} verified titles. Not a complete publication census; separate from papers, conference contributions, evidence and future work.')+'<p>'+external(self.editorial['source_profile'],'Publisher profile')+' · '+link('/data/public-editorial-index.json','Machine-readable editorial index →')+'</p>'
        editorial_cards=[]
        for row in self.essays:
            editorial_cards.append('<article class="research-card corner"><div class="card-top"><span class="mono muted">'+E(row['date'])+'</span>'+tags('PUBLISHED_ESSAY')+'</div><div class="card-body"><h3>'+E(row['title'])+'</h3><p>'+E(row['publisher'])+'</p></div>'+external(row['url'],'Read original article')+'</article>')
        editorial_header+=grid(editorial_cards)+'</div>'
        body=feature+editorial_header+''.join('<div class="methodology-registry">'+sectionhead('Editorial portfolio',k,'Editorial classification is distinct from empirical status or acceptance.')+grid(v)+'</div>' for k,v in groups.items())
        if self.public_docs:body+='<div class="methodology-registry">'+sectionhead('Public document collection','Read deposited research documents.','Exact public renditions and their declared scientific scope.')+grid([card(d['id'],d['title'],d['claim_boundary'],public_doc_url(d['id']),d.get('document_class')) for d in self.public_docs.values()])+'</div>'
        body+='<div class="callout">Other citable objects: '+''.join('<p>'+external('https://doi.org/'+x['doi'],x['title'])+' · '+E(x['boundary'])+'</p>' for x in self.cat.get('other_citable_objects',[]))+'</div>'
        self.page('/publications/','Publications',content('Publications and editorial portfolio','Read the research.','Distinct works, candidate manuscripts and prospective studies are not interchangeable. The public record preserves those distinctions.',body))
    def evidence_pages(self):
        cards=[]
        for eid,e in self.evidence.items():
            title=e.get('title') or eid.replace('-',' ').title()
            cards.append(card(eid,title,e['observed_or_derived_result'],evidence_url(eid),e['evidence_class']).replace('<article ','<article data-evidence-objects="'+E(' '.join(e['related_research_objects']))+'" '))
            body=facts([('Date',e.get('date')),('Evidence class',state(e['evidence_class'])),('Dataset or input',e['dataset_or_input']),('Method and comparator',e['method_and_comparator']),('Observed or derived result',e['observed_or_derived_result']),('Claim boundary',e['claim_boundary']),('Review status',e.get('review_status')),('Execution / reproduction',e.get('execution'))])
            body+=self.registration(e)
            body+='<h2>Related research objects</h2>'+self.object_links(e['related_research_objects'])
            body+='<h2>Source records & analysis artifacts</h2>'+self.source_links(e['sources'])
            aside=facts([('Evidence ID',eid),('Catalogue',self.cat['catalogue_id']),('Evidence class',state(e['evidence_class'])),('Review',e.get('review_status'))])
            aside+=facts([(k.replace('_',' '),v) for k,v in e.get('receipt_integrity',{}).items()])
            self.page(evidence_url(eid),eid,panel('Documentary & reproducibility record',eid,e['claim_boundary'],body,aside))
        select='<div class="toolbar"><label for="evidence-object" class="mono muted">Research object</label><select id="evidence-object" aria-label="Filter evidence by research object"><option value="">All investigations</option>'+''.join('<option value="'+E(oid)+'">'+E(o['title'])+'</option>' for oid,o in self.objects.items())+'</select></div><p class="archive-status" id="evidence-status" aria-live="polite">'+str(len(cards))+' public evidence records</p>'
        self.page('/evidence/','Evidence and evaluation',content('Evidence & evaluation','Examine the observed record.','Dataset identity, method, comparator, observed result, uncertainty and claim boundary are separated. Negative and inconclusive observations remain visible.',select+grid(cards)))
    def hypotheses(self):
        groups={}
        for h in self.ledger:
            kind='Counter-hypothesis' if '-CH' in h['hypothesis_id'] else 'Hypothesis'
            group=h['research_object']
            groups.setdefault(group,{'Hypothesis':[],'Counter-hypothesis':[]})[kind].append(h)
            def ev(field):return h[field] or 'No link entered in ledger'
            aside=facts([('Hypothesis ID',h['hypothesis_id']),('Registered',h['registered_at']),('Last updated',h['last_updated']),('Status',state(h['status']))])
            body=facts([('Statement',h['statement']),('Falsification condition',h['falsifier']),('Supporting records',ev('evidence_for')),('Contradictory records',ev('evidence_against'))])
            body+=link('/evidence/','Related public evidence →','btn paper')
            self.page(hyp_url(h['hypothesis_id']),h['hypothesis_id'],panel(kind,h['hypothesis_id'],h['statement'],body,aside))
        n=sum(len(v['Hypothesis']) for v in groups.values());cn=len(self.ledger)-n
        blank=sum(not h['evidence_for'] and not h['evidence_against'] for h in self.ledger)
        body=f'<div class="hyp-summary"><div><strong>{n:02}</strong><span>Hypotheses</span></div><div><strong>{cn:02}</strong><span>Counter-hypotheses</span></div><div><strong>{len(self.ledger):02}</strong><span>Registry entries</span></div></div><div class="callout">Both evidence-for and evidence-against fields are empty in {blank} of {len(self.ledger)} ledger entries. Related public evidence is not automatically formal hypothesis adjudication.</div>'
        for k,items in groups.items():
            body+=f'<section class="hyp-group" id="{E(k)}"><header class="hyp-group-title"><div><span class="mono muted">{E(k)}</span><h3>{E(k)}</h3></div></header><div class="hyp-compare">'
            for kind,entries in items.items():
                body+=f'<div class="hyp-column"><div class="hyp-col-label">{E(kind.upper())}</div>'
                for h in entries:
                    body+=f'<article class="hyp-entry"><div class="hyp-label"><span class="mono">{E(h["hypothesis_id"])}</span>{tags(h["status"])}</div><h4>{E(kind)}</h4><p class="hyp-statement">{E(h["statement"])}</p><div class="hyp-falsifier"><b>Falsification condition</b><p>{E(h["falsifier"])}</p></div><div class="hyp-evidence"><div><b>SUPPORTING RECORDS</b><span>{E(h["evidence_for"] or "No link entered in ledger")}</span></div><div><b>CONTRADICTORY RECORDS</b><span>{E(h["evidence_against"] or "No link entered in ledger")}</span></div></div>{link(hyp_url(h["hypothesis_id"]),"Open full record →","textlink")}</article>'
                body+='</div>'
            body+='</div></section>'
        self.page('/hypotheses/','Hypotheses and counter-hypotheses',content('Open hypothesis ledger','What would prove us wrong?','Every registry entry contains the documented falsifier, not an inferred measure of confidence.',body))
    def public_document_pages(self):
        for did,d in self.public_docs.items():
            pairs=[('Public document ID',did),('Document class',state(d.get('document_class'))),('Language',d.get('language')),('Date',d.get('date')),('Claim boundary',d.get('claim_boundary'))]
            body=facts(pairs)+self.registration(d)
            if d.get('abstract'): body+='<h2>Methodological reference</h2><p>'+E(d['abstract'])+'</p>'
            body+='<h2>Research object connections</h2>'+self.object_links(d.get('related_research_objects',[]))
            body+='<h2>Public renditions</h2>'
            for f in d.get('files',[]):
                p=f['path'];body+=link(source_url(p),f.get('title',self.files[p]['title'])+' · source record →','btn paper')+facts([('Media type',f.get('media_type')),('SHA-256',f['sha256']),('Bytes',f['bytes'])])
                if f.get('media_type')=='application/pdf' or p.lower().endswith('.pdf'):
                    body+=link(document_url(p),'Read original PDF ↗','btn gold')
                else:body+=link(document_url(p),'Original document ↗','btn')
            for r in d.get('external_links',[]):
                body+='<p>'+external(r['url'],r.get('label','External public record'))+'</p>'
            self.page(public_doc_url(did),d['title'],panel('Public research document',d['title'],d.get('claim_boundary',''),body,facts(pairs)),d.get('claim_boundary',''))
            self.archive.append({'title':d['title'],'path':did,'repository':'Public research documents','url':public_doc_url(did),'text':json.dumps(d,ensure_ascii=False)})
    def archive_pages(self):
        # Create a readable internal source page for each exact public local document.
        for p,d in self.files.items():
            data=self.read_file(p)
            if p.lower().endswith('.pdf'):
                body=link(document_url(p),'Read original PDF ↗','btn gold')+f'<iframe title="{E(d["title"])}" src="{document_url(p)}" width="100%" height="850" loading="lazy"></iframe>'
            else:
                body=link(document_url(p),'Original document ↗','btn paper')+'<div class="source-content">'+(md_view(data.decode('utf-8',errors='replace')) if p.lower().endswith('.md') else '<pre>'+E(data.decode('utf-8',errors='replace'))+'</pre>')+'</div>'
            aside=facts([('Repository',HUB),('Path',p),('Current build commit',d.get('commit')),('SHA-256',d['sha256']),('Bytes',d['bytes'])])
            aside+=external('https://github.com/'+HUB+'/blob/'+(self.commit or 'main')+'/'+quote(p,safe='/'),'Research Hub source repository')
            self.page(source_url(p),d['title'],panel('Public source document',d['title'],p,body,aside),index=False)
        # Materialize pinned references rather than silently substituting newer versions or sending users directly to GitHub.
        for key,s in self.sources.items():
            path=s['path'];u='/references/'+key+'/'
            body=facts([('Repository',s['repository']),('Path',path),('Pinned commit',s['commit']),('SHA-256',s['sha256'])])+'<p>This is an immutable source reference. Its exact bytes are not materialized in this Hub build. The pinned repository record is separate from the current public copy.</p>'
            body+=external(s['url'],'Read exact cited source repository')
            if s['repository']==HUB and path in self.files: body+=link(source_url(path),'Read current public document →','btn paper')
            self.page(u,path.rsplit('/',1)[-1],panel('Pinned source reference',path.rsplit('/',1)[-1],path,body,facts([('Repository',s['repository']),('Commit',s['commit']),('SHA-256',s['sha256'])])),index=False)
            self.archive.append({'title':path.rsplit('/',1)[-1],'path':path,'repository':s['repository'],'commit':s['commit'],'sha256':s['sha256'],'url':u,'text':'Pinned public source '+path})
        for o in self.objects.values():
            self.archive.append({'title':o['title'],'path':o['id'],'repository':'Research catalogue','url':object_url(o['id']),'text':json.dumps(o,ensure_ascii=False)})
        for o in self.outputs.values():
            self.archive.append({'title':o['topic'],'path':o['id'],'repository':'Editorial portfolio','url':output_url(o['id']),'text':json.dumps(o,ensure_ascii=False)})
        for e in self.evidence.values():
            self.archive.append({'title':e['id'],'path':e['id'],'repository':'Research evidence','url':evidence_url(e['id']),'text':json.dumps(e,ensure_ascii=False)})
        for row in self.essays:
            self.archive.append({'title':row['title'],'path':row['id'],'repository':'Published essays','url':row['url'],'text':json.dumps(row,ensure_ascii=False)})
        self.json('data/archive-index.json',self.archive)
        rows=''.join(f'<article class="archive-card" data-archive-index="{i}"><div class="mono muted">{E(x["repository"])}</div><h3>{link(x["url"],x["title"]+" →")}</h3><p class="archival-caption">{E(x["path"])}</p></article>' for i,x in enumerate(self.archive))
        self.page('/archive/','Source archive',content('Research library','Source archive.','Search full public source text, exact paths, scientific identifiers, acronym aliases, datasets and analyses. No private ledger is indexed.','<div class="toolbar"><input class="input" id="archive-query" type="search" placeholder="Search title, acronym, dataset, path or source text" aria-label="Search source archive"><select id="archive-kind" aria-label="Source type"><option value="">All records</option>'+''.join(f'<option>{E(x)}</option>' for x in sorted({r['repository'] for r in self.archive}))+'</select></div><p id="archive-status" class="archive-status" aria-live="polite">'+str(len(self.archive))+' public records</p><div id="archive-list">'+rows+'</div>'))
    def pages(self):
        home=self.fragment('home')
        nums=[(len(self.objects),'Public research lines & objects','Public catalogue + authorized package identities'),(len(self.outputs),'Editorial portfolio entries','Existing, candidate and future; not publication count'),(len(self.ledger),'Hypothesis ledger entries','Includes counter-hypotheses'),(len(self.evidence),'Public evidence records','Results, methods & limitations')]
        stats='<section class="stats" id="public-record" aria-label="Public catalogue counts"><div class="shell stat-grid">'+''.join(f'<div class="stat"><strong>{n:02}</strong><small>{E(a)}</small><span>{E(b)}</span></div>' for n,a,b in nums)+'</div></section>'
        if '<!--PUBLIC_CATALOGUE_STATS-->' not in home: raise ValueError('Missing public catalogue insertion marker')
        home=home.replace('<!--PUBLIC_CATALOGUE_STATS-->',stats)
        home=re.sub(r'<div class="snapshot">.*?</div></div>','<div class="snapshot"><div class="shell"><span>PUBLIC RESEARCH CATALOGUE · '+E(self.cat['as_of'])+'</span><span>'+link('/data/public-research-catalogue.json','Canonical record ↗')+' · '+link('/data/authorized-publication-index.json','Authorized versions ↗')+'</span></div></div>',home,count=1,flags=re.S)
        home=home.replace("The Institute's public research compendium","The public research compendium of SFI Method Lab")
        self.page('/','Research Hub',home,'Public scholarly record of System Friction Institute Method Lab.')
        methodology=self.fragment('methodology')
        methodology=re.sub(r'<div class="research-note">.*?</div>','<div class="research-note"><b>Current research boundary.</b> The catalogue distinguishes documented observations, retrospective outcomes, scoped engineering checks, and prospective hypotheses. Compare each record with its own source and claim boundary. A repository or DOI is not evidence of scientific validation.</div>',methodology,count=1,flags=re.S)
        self.page('/methodology/','Research methodology',methodology)
        self.page('/citation/','Citation and research governance',self.fragment('citation'))
        self.page('/agents/','Research and AI access',self.fragment('agents'))
        self.research();self.publications();self.evidence_pages();self.hypotheses();self.public_document_pages()
        article=self.fragment('article')
        # Existing reader is a human-readable materialization of a bounded public working paper.
        # Do not alter the underlying PDF. Exact original is accessible independently.
        article=article.replace('href="/sources/05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf/read/"','href="/documents/05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf"')
        article=article.replace('<div class="passport-note" id="passport-context"></div>','<div class="passport-note" id="passport-context"><h3>Claim boundary</h3><p>Methodological working paper; not an independently validated empirical result.</p></div>')
        article=article.replace('<button id="reader-passport-open" class="reader-btn">Reality Passport</button>','<a class="reader-btn" href="#reader-passport">Reality Passport</a>')
        extra='<meta name="citation_title" content="Institutional Reality as a Correctible Evidence Chain"><meta name="citation_author" content="Marín Liera, Juan Antonio"><meta name="citation_publication_date" content="2026/11/16"><meta name="citation_doi" content="10.5281/zenodo.24298387"><meta name="citation_pdf_url" content="'+CANONICAL+'/documents/05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf">'
        notes=json.loads((SITE/'templates/article-notes.json').read_text())
        for note in notes.values():
            note['links']=[[source_url(p),label] for p,label in note.get('links',[]) if p in self.files]
        self.json('data/article-notes.json',notes)
        self.page('/publications/reality-chain/','Institutional Reality as a Correctible Evidence Chain',article,extra=extra)
        self.archive_pages()
    def run(self):
        self.out.mkdir(parents=True,exist_ok=True)
        shutil.copytree(SITE/'assets',self.out/'assets',dirs_exist_ok=True)
        self.write('icon.svg',(SITE/'assets/sfi-icon.svg').read_bytes())
        self.materialize()
        self.write('data/public-research-catalogue.json',self.raw)
        self.write('data/public-editorial-index.json',self.editorial_raw)
        self.json('data/authorized-publication-index.json',{'schema':'SFI-HUB-AUTHORIZED-PUBLICATION-INDEX-1.0','canonical_catalogue_sha256':sha256(self.raw).hexdigest(),'verification':'EXACT_REPOSITORY_BUILD_BYTES_VERIFIED; not independent scientific validation or remote deployment evidence.','versions':[{'objectId':oid,'version':manifest['object']['version'],'packageHash':receipt['packageHash'],'receiptHash':receipt['receiptHash'],'authorizedAt':receipt['authorizedAt'],'target':directory,'objectUrl':CANONICAL+object_url(oid)} for oid,versions in sorted(self.versions.items()) for directory,manifest,receipt in versions]})
        self.pages()
        self.write('robots.txt','User-agent: *\nAllow: /\nSitemap: '+CANONICAL+'/sitemap.xml\n')
        self.write('llms.txt','# System Friction Institute — Research Hub\n\n> The public scholarly face of SFI Method Lab, not a second institution. Read the catalogue and exact sources before interpreting results or proposing research.\n\n- [Machine-readable catalogue]('+CANONICAL+'/data/public-research-catalogue.json)\n- [Research program]('+CANONICAL+'/program/)\n- [Methodology]('+CANONICAL+'/methodology/)\n- [Hypothesis ledger]('+CANONICAL+'/hypotheses/)\n- [Evidence]('+CANONICAL+'/evidence/)\n- [Archive]('+CANONICAL+'/archive/)\n- [Publications]('+CANONICAL+'/publications/)\n- [Research and AI access]('+CANONICAL+'/agents/)\n- [SFI institutional instructions](https://systemfriction.org/llms-full.txt)\n- [SFI live capability manifest](https://systemfriction.org/api/external/v1/manifest)\n\n## Boundary\nA related record is not formal hypothesis adjudication. Read the claim boundary of each result. Public research access gives no operational permissions, authority, private data, or ability to promote a scientific claim. Institutional Method Lab and its evidence/authority procedures remain authoritative.\n')
        self.json('ai-index.json',{'institution':'System Friction Institute','surface':'Public Research Hub / Method Lab','catalogue':CANONICAL+'/data/public-research-catalogue.json','catalogue_sha256':sha256(self.raw).hexdigest(),'authorized_publication_index':CANONICAL+'/data/authorized-publication-index.json','as_of':self.cat['as_of'],'methodology':CANONICAL+'/methodology/','research_program':CANONICAL+'/program/','hypotheses':CANONICAL+'/hypotheses/','evidence':CANONICAL+'/evidence/','archive':CANONICAL+'/archive/','publications':CANONICAL+'/publications/','institutional_ai_index':'https://systemfriction.org/ai-index.json','institutional_mcp_manifest':'https://systemfriction.org/api/external/v1/manifest','boundary':'Public context is not operational authority, scientific promotion or access to private records.'})
        self.write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+E(CANONICAL+r)+'</loc></url>' for r in self.routes)+'</urlset>')
        self.page('/404/','Page not found',content('Research Hub','This record was not found.','Locate the versioned source through the archive.',link('/archive/','Search archive →','btn')),index=False)
        self.write('404.html',(self.out/'404/index.html').read_bytes())
        self.write('.sfi-hub-generated','SFI Research Hub static build; safe to replace.\n')
        print(f'Built {len(self.routes)} indexable routes; {len(self.files)} scoped public files; {len(self.archive)} archive entries. Exact catalogue SHA-256 {sha256(self.raw).hexdigest()}.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'dist')
    args=parser.parse_args()
    if args.output.resolve()==ROOT or ROOT.is_relative_to(args.output.resolve()):
        raise ValueError('Build output must not overwrite repository')
    destination=args.output.resolve()
    if destination.exists() and (not destination.is_dir() or (any(destination.iterdir()) and not (destination/'.sfi-hub-generated').is_file())):
        raise ValueError('Refusing to replace non-generated output directory: '+str(destination))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sfi-hub-build-',dir=destination.parent) as temp:
        candidate=Path(temp)/'site'
        Builder(candidate).run()
        if destination.exists(): shutil.rmtree(destination)
        candidate.rename(destination)
if __name__=='__main__':main()
