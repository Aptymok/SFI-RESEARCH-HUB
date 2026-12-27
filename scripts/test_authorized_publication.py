"""Isolated fixture tests for authorized versioned package transport and Hub projection."""
import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import subprocess
import sys
import unittest
from sync_research_hub import ingest_authorized_package, authorized_versions

def encoded(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode('utf-8')
def digest(x):return hashlib.sha256(encoded(x)).hexdigest()
def envelope(version='1.0.0', summary='No improvement was observed.', kind='RESEARCH'):
    obj={'objectId':'SFI-EXPERIMENT-QA','objectClass':kind,'title':'Public experiment','method':'PROTOCOL-001','state':'NEGATIVE_RESULT','epistemicState':'MIXED','returnState':'PENDING','publicationState':'PUBLIC_DERIVATIVE_READY','summary':summary,'confidence':None,'findings':[{'id':'F-1','title':'Failed contrast','state':'CONTRADICTED','summary':'No held-out gain.'}],'metrics':{'gain':0},'limitations':['Independent confirmation missing.'],'lineage':['sha256:'+'d'*64],'version':version,'experiment':{'protocol':'Public protocol','hypotheses':[{'id':'H1','statement':'An improvement is proposed','falsifier':'No gain'}],'datasets':[{'title':'Public dataset','identity':'release 1','sourceUrl':'https://example.org/dataset','scope':'Public aggregate only'}]}}
    manifest={'schema':'SFI-METHOD-LAB-RESEARCH-PACKAGE-1.1','editorialContract':'SFI-RESEARCH-EDITORIAL-1.0','generatedAt':'2026-12-27T00:00:00.000Z','sourceOfTruth':'METHOD_LAB_EVENT_LEDGER','promotionRequired':True,'rawDataIncluded':False,'object':obj}
    names=['README.md','FINDINGS.md','PUBLIC_TRACE.md','METRICS.json','PROVENANCE.md','THREATS_TO_VALIDITY.md','REALITY_PASSPORT.html','manifest.json']
    payloads=['Public research','Failed contrast','Public trace','{"gain":0}','Public provenance','Limits','<html><body>Public Passport</body></html>',json.dumps(manifest,ensure_ascii=False,indent=2)]
    files=[{'path':p,'content':c,'sha256':digest(c)} for p,c in zip(names,payloads)]
    packageHash=digest([{k:f[k] for k in ('path','sha256')} for f in files])
    core={'contract':'SFI-RESEARCH-HUB-PUBLICATION-AUTHORIZATION-1.0','authority':'ROOT','explicitPublicationAuthorization':True,'scope':'EXACT_PUBLIC_DERIVATIVE_ONLY','rawDataIncluded':False,'objectId':obj['objectId'],'objectClass':kind,'version':version,'packageHash':packageHash,'target':f'{"05_AUDITS" if kind=="AUDIT" else "05_RESEARCH_OBJECTS"}/{obj["objectId"]}/versions/{version}','proposalHash':'a'*64,'decisionEventHash':'b'*64,'authorizationEventHash':'c'*64,'authorizedAt':'2026-12-27T01:00:00.000Z','files':[{'path':f['path'],'sha256':f['sha256'],'byteSha256':hashlib.sha256(f['content'].encode()).hexdigest(),'bytes':len(f['content'].encode())} for f in files],'authorityVerification':'SFI_LEDGER_BOUND_RECEIPT_NOT_INDEPENDENT_SIGNATURE','publicationClaim':'AUTHORIZED_FOR_EXACT_TRANSPORT_NOT_YET_READ_BACK'}
    return {'schema':'SFI-RESEARCH-HUB-TRANSPORT-1.0','receipt':{**core,'receiptHash':digest(core)},'files':files}
class TransportTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
    def tearDown(self):self.t.cleanup()
    def test_exact_idempotent_versioned_transfer(self):
        e=envelope();first=ingest_authorized_package(e,self.root)
        self.assertFalse(first['idempotent'])
        path=self.root/e['receipt']['target']
        for f in e['files']:self.assertEqual((path/f['path']).read_bytes(),f['content'].encode())
        self.assertTrue(ingest_authorized_package(e,self.root)['idempotent'])
        self.assertEqual(len(authorized_versions(self.root)),1)
        ingest_authorized_package(envelope('1.1.0','Later negative result.'),self.root)
        self.assertEqual(len(authorized_versions(self.root)),2)
        self.assertEqual((path/'FINDINGS.md').read_text(),'Failed contrast')
    def test_denied_private_restricted_tampered_wrong_target(self):
        for key,value in [('explicitPublicationAuthorization',False),('rawDataIncluded',True),('authority','CONTROLLER'),('objectId','SFI-AUDIT-0001'),('target','../escape')]:
            e=envelope();e['receipt'][key]=value
            e['receipt']['receiptHash']=digest({k:v for k,v in e['receipt'].items() if k!='receiptHash'})
            with self.assertRaises(ValueError):ingest_authorized_package(e,self.root)
        e=envelope();e['files'][0]['content']+='tamper'
        with self.assertRaises(ValueError):ingest_authorized_package(e,self.root)
        self.assertFalse((self.root/'05_RESEARCH_OBJECTS').exists())
    def test_no_overwrite_same_version_or_unverified_folder(self):
        e=envelope();ingest_authorized_package(e,self.root);path=self.root/e['receipt']['target']
        original=(path/'manifest.json').read_bytes()
        with self.assertRaises(ValueError):ingest_authorized_package(envelope(summary='Changed'),self.root)
        self.assertEqual((path/'manifest.json').read_bytes(),original)
        (path/'README.md').write_text('tamper')
        with self.assertRaises(ValueError):authorized_versions(self.root)
    def test_cross_root_class_collision_rejected_before_ingest_and_build(self):
        ingest_authorized_package(envelope(),self.root)
        for version in ('1.0.0','1.1.0'):
            with self.assertRaises(ValueError):ingest_authorized_package(envelope(version,kind='AUDIT'),self.root)
        self.assertFalse((self.root/'05_AUDITS').exists())
        e=envelope(kind='AUDIT');p=self.root/e['receipt']['target'];p.mkdir(parents=True)
        for f in e['files']:(p/f['path']).write_bytes(f['content'].encode())
        (p/'PUBLICATION_RECEIPT.json').write_text(json.dumps(e['receipt']))
        with self.assertRaises(ValueError):authorized_versions(self.root)
    def test_missing_receipt_blocks_build_discovery(self):
        e=envelope();p=self.root/e['receipt']['target'];p.mkdir(parents=True)
        for f in e['files']:(p/f['path']).write_text(f['content'])
        with self.assertRaises(ValueError):authorized_versions(self.root)
    def test_automatic_unique_research_page_and_version_index(self):
        root=Path(__file__).resolve().parents[1]
        fixture=self.root/'repo'
        shutil.copytree(root,fixture,ignore=shutil.ignore_patterns('.git','dist','__pycache__'))
        catalogue=(fixture/'00_REGISTRY/PUBLIC_RESEARCH_CATALOGUE.json').read_bytes()
        # Test-only exact TypeScript fixture is optionally provided by the cross-repo QA.
        path=__import__('os').environ.get('SFI_HUB_QA_ENVELOPE_PATH')
        e=json.loads(Path(path).read_text()) if path else envelope()
        ingest_authorized_package(e,fixture)
        ingest_authorized_package(e,fixture)
        ingest_authorized_package(envelope('1.1.0','Later negative result.'),fixture)
        dest=self.root/'site'
        cmd=[sys.executable,str(fixture/'scripts/build_research_site.py'),'--output',str(dest)]
        result=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        page=(dest/'objects/SFI-EXPERIMENT-QA/index.html').read_text()
        for text in ('Authorized public versions','1.0.0','1.1.0','CONTRADICTED','No held-out gain.','Datasets and source scope','Public dataset','Hypotheses and falsification','REALITY_PASSPORT.html'):
            self.assertIn(text,page)
        self.assertIn('Later negative result.',page)
        self.assertIn('SFI-EXPERIMENT-QA', (dest/'program/index.html').read_text())
        self.assertEqual(len(list((dest/'objects').glob('SFI-EXPERIMENT-QA/index.html'))),1)
        self.assertEqual((dest/'data/public-research-catalogue.json').read_bytes(),catalogue)
        index=json.loads((dest/'data/authorized-publication-index.json').read_text())
        self.assertEqual(len(index['versions']),2)
        self.assertEqual(index['versions'][0]['packageHash'],e['receipt']['packageHash'])
        self.assertEqual(index['versions'][0]['receiptHash'],e['receipt']['receiptHash'])
        for f in e['files']:
            self.assertEqual((dest/'documents'/e['receipt']['target']/f['path']).read_bytes(),f['content'].encode())
        # Invalid extra versioned raw file blocks the next build and does not replace prior output.
        bad=fixture/e['receipt']['target']/'private.csv';bad.write_text('Private fixture')
        result=subprocess.run(cmd,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((dest/'documents'/e['receipt']['target']/'private.csv').exists())
        self.assertEqual((dest/'data/authorized-publication-index.json').read_text(),json.dumps(index,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':unittest.main()
