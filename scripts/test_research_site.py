"""Integration tests for the generated public Hub (stdlib only)."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / '00_REGISTRY/PUBLIC_RESEARCH_CATALOGUE.json'

class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for attr in ('href','src'):
            if attr in a and a[attr].startswith('/'):
                self.links.append(a[attr])

class SiteBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.site = Path(cls.tmp.name) / 'site'
        result = subprocess.run([sys.executable, str(ROOT/'scripts/build_research_site.py'), '--output', str(cls.site)], capture_output=True, text=True)
        cls.build_result = result
        cls.catalogue = json.loads(CATALOGUE.read_text())
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def test_01_build(self):
        self.assertEqual(self.build_result.returncode, 0, self.build_result.stderr)
    def test_02_static_routes_and_catalogue(self):
        for route in ('','methodology','program','publications','hypotheses','evidence','archive','citation','agents','publications/reality-chain'):
            self.assertTrue((self.site/route/'index.html').exists(),route)
        self.assertEqual(CATALOGUE.read_bytes(),(self.site/'data/public-research-catalogue.json').read_bytes())
        for r in self.catalogue['research_objects']:
            self.assertIn(r['title'], (self.site/'objects'/r['id']/'index.html').read_text().replace('&amp;','&'))
    def test_sft_public_visual_atlas(self):
        page=(self.site/'objects/SFI-C0/index.html').read_text()
        self.assertEqual(page.count('class="sft-figure sft-concept"'),4)
        self.assertEqual(page.count('class="sft-figure sft-evidence"'),3)
        for eid in ('PTE-EXPLORATORY-001','NYC-LOAD-THERMAL-HISTORY-20261226','UMASS-SMARTSTAR-TRANSFER-20261226'):
            self.assertIn(f'data-evidence-id="{eid}"',page)
        for value in ('2.342856','0.60634','4.5605607','155.063','149.899','229.098','213.310','294.736','297.516','.574891','.441847','.467283'):
            self.assertIn(f'<td>{value}</td>',page)
        self.assertIn('Reading key and interpretation',page)
        self.assertEqual(page.count('Conceptual illustrations carry no physical units or calibrated field.'),1)
        self.assertIn('Reverse B→A selects persistence and ties',page)
        self.assertNotIn('SFT-0.3',page)
        self.assertNotIn('1WEbFXS3VmStTT5Fer8BaDVXGDVqB_s_7',page)
    def test_editorial_results_and_exact_limitations(self):
        home=(self.site/'index.html').read_text()
        self.assertIn('Follow the findings.',home)
        for eid in ('PTE-EXPLORATORY-001','NYC-LOAD-THERMAL-HISTORY-20261226','UMASS-SMARTSTAR-TRANSFER-20261226'):
            self.assertIn('/evidence/'+eid+'/',home)
        for e in self.catalogue['related_evidence_records']:
            page=(self.site/'evidence'/e['id']/'index.html').read_text()
            from html import escape
            self.assertIn(escape(e['observed_or_derived_result'],quote=True),page)
            self.assertIn(escape(e['claim_boundary'],quote=True),page)
            self.assertIn('Method and interpretation',page)
            self.assertLess(page.find(escape(e['observed_or_derived_result'],quote=True)),page.find('<section class="evidence-method"'))
        methodology=(self.site/'methodology/index.html').read_text()
        self.assertIn('How to interpret the record.',methodology)
        self.assertNotIn('A repository or DOI is not evidence of scientific validation.',methodology)
    def test_03_experiments_and_outputs(self):
        for e in self.catalogue['related_evidence_records']:
            page = (self.site/'evidence'/e['id']/'index.html').read_text()
            self.assertIn(e['id'],page)
            self.assertIn('Dataset', page)
            self.assertIn('Claim boundary',page)
        for o in self.catalogue['editorial_outputs']:
            self.assertTrue((self.site/'publications'/o['id']/'index.html').exists())
    def test_04_archive_index_and_local_links(self):
        index = json.loads((self.site/'data/archive-index.json').read_text())
        self.assertGreaterEqual(len(index),100)
        for q in ('mihm', 'system friction theory','sft','reality chain'):
            self.assertTrue(any(q in str(entry).casefold() for entry in index),q)
        for page in self.site.rglob('*.html'):
            parser=LinkParser();parser.feed(page.read_text())
            for url in parser.links:
                path = unquote(urlsplit(url).path).lstrip('/')
                target = self.site/path
                if urlsplit(url).path.endswith('/') or not path:
                    target = target/'index.html'
                self.assertTrue(target.is_file(),f'{page.relative_to(self.site)}: {url}')
    def test_09_editorial_index_keeps_public_essays_separate(self):
        self.assertTrue((self.site/'data/public-editorial-index.json').is_file())
        metadata=json.loads((self.site/'data/public-editorial-index.json').read_text())
        rows=metadata['entries']
        self.assertGreaterEqual(len(rows),14)
        self.assertEqual(len({r['url'] for r in rows}),len(rows))
        self.assertTrue(all(r['record_type']=='PUBLISHED_ESSAY' for r in rows))
        page=(self.site/'publications/index.html').read_text()
        self.assertIn('Published essays and public commentary',page)
        self.assertIn('minimum verified coverage',page)
        for r in rows:
            self.assertIn(r['url'],page)
        archive=json.loads((self.site/'data/archive-index.json').read_text())
        self.assertTrue(all(any(a['title']==r['title'] and a['repository']=='Published essays' for a in archive) for r in rows))
        self.assertEqual(CATALOGUE.read_bytes(),(self.site/'data/public-research-catalogue.json').read_bytes())

    def test_05_public_records_only(self):
        forbidden=('ACTION_REQUIRED_FROM_FOUNDER.md','.github','lab-bridge','.git')
        index = json.loads((self.site/'data/archive-index.json').read_text())
        self.assertFalse(any(any(p in row.get('path','') for p in forbidden) for row in index))
        declared = self.site/'documents/05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf'
        self.assertEqual(hashlib.sha256(declared.read_bytes()).hexdigest(),hashlib.sha256((ROOT/'05_RESEARCH_OBJECTS/SFI-RC-2026-METHOD-001/Reality_Chain.pdf').read_bytes()).hexdigest())
        icon=(self.site/'assets/sfi-icon.svg').read_bytes()
        self.assertEqual(hashlib.sha256(icon).hexdigest(),'444c8798813c54c9ee4b4d259480b9fb93890cc3754d2640b79336fbd16f5e12')
        self.assertEqual((self.site/'icon.svg').read_bytes(),icon)
        self.assertIn('src="/icon.svg"',(self.site/'index.html').read_text())
        self.assertIn('rel="icon" type="image/svg+xml" href="/icon.svg"',(self.site/'index.html').read_text())
        article = (self.site/'publications/reality-chain/index.html').read_text()
        self.assertIn('REALITY PASSPORT',article)
        self.assertIn('citation_doi',article)

    def test_06_documents_explicit_pdf_allowlist_and_integrity(self):
        # Isolated fixture: never part of the generated public repository.
        fixture=Path(self.tmp.name)/'fixture'
        for name in ('scripts','site','00_REGISTRY','05_RESEARCH_OBJECTS','06_EVALUATIONS'):
            shutil.copytree(ROOT/name,fixture/name,dirs_exist_ok=True)
        catalogue_path=fixture/'00_REGISTRY/PUBLIC_RESEARCH_CATALOGUE.json'
        cat=json.loads(catalogue_path.read_text())
        good='05_RESEARCH_OBJECTS/fake-fixture/explicitly-listed.pdf'
        bad='05_RESEARCH_OBJECTS/fake-fixture/unlisted.pdf'
        data=b'%PDF-1.4 fixture only'
        for path in (good,bad):
            dest=fixture/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        cat.setdefault('public_documents',[]).append({'id':'FIXTURE-DOC','title':'Test public document','related_research_objects':['SFI-A'],'language':'en','date':'2026-12-27','document_class':'TEST','claim_boundary':'Test fixture only','files':[{'path':good,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'title':'Fixture','media_type':'application/pdf'}]})
        catalogue_path.write_text(json.dumps(cat))
        dest=Path(self.tmp.name)/'fixture-site'
        # Other source paths are copied to satisfy synchronized analysis references.
        for name in ('01_INDIVIDUATION','02_AI_OBSERVABILITY','03_SYSTEM_FRICTION_THEORY','04_CHI_2027','REPORTING','GOVERNANCE','RUNNERS','SHARED','RELEASE_CANDIDATES'):
            shutil.copytree(ROOT/name,fixture/name,dirs_exist_ok=True)
        for name in ('README.md','START_HERE.md','STATUS.md','REPRODUCE.md','GOVERNANCE.md','CITATION.cff','RELEASES_AND_ZENODO.md'):
            shutil.copy2(ROOT/name,fixture/name)
        command=[sys.executable,str(fixture/'scripts/build_research_site.py'),'--output',str(dest)]
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((dest/'documents'/good).read_bytes(),data)
        self.assertFalse((dest/'documents'/bad).exists())
        self.assertFalse((dest/'documents/01_INDIVIDUATION/permissions/CTC_PERMISSION_REQUEST.md').exists())
        self.assertFalse((dest/'documents/01_INDIVIDUATION/permissions/CTC_PERMISSION_STATUS.yaml').exists())
        self.assertIn('Test public document',(dest/'objects/SFI-A/index.html').read_text())
        self.assertTrue((dest/'public-documents/FIXTURE-DOC/index.html').exists())
        cat['public_documents'][-1]['files'][0]['sha256']='0'*64
        catalogue_path.write_text(json.dumps(cat))
        result=subprocess.run([*command[:-1],str(dest)+'-bad'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('identity mismatch',result.stderr)
        # The multipart transport must recreate the exact original PDF, not serve fragments.
        path='05_RESEARCH_OBJECTS/fake-fixture/recombined.pdf'
        parts=[]
        for name,chunk in (('part01',data[:5]),('part02',data[5:])):
            part=path+'.'+name
            (fixture/part).write_bytes(chunk)
            parts.append({'path':part,'bytes':len(chunk),'sha256':hashlib.sha256(chunk).hexdigest()})
        cat['public_documents'][-1]['files']=[{'path':path,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'title':'Recombined fixture','media_type':'application/pdf','parts':parts}]
        catalogue_path.write_text(json.dumps(cat))
        combined=Path(self.tmp.name)/'combined'
        result=subprocess.run([*command[:-1],str(combined)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((combined/'documents'/path).read_bytes(),data)
        self.assertFalse(any(combined.rglob('*.part01')))
        self.assertFalse(any(combined.rglob('*.part02')))
        cat['public_documents'][-1]['files'][0]['parts'][0]['sha256']='0'*64
        catalogue_path.write_text(json.dumps(cat))
        result=subprocess.run([*command[:-1],str(combined)+'-bad'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('part identity mismatch',result.stderr)

    def test_08_single_persistent_footer_on_every_page(self):
        for page in self.site.rglob('*.html'):
            markup=page.read_text()
            self.assertEqual(markup.count('<footer class="hub-statusbar"'),1,str(page))
            self.assertEqual(markup.count('<footer'),1,str(page))
            self.assertNotIn('<footer class="footer">',markup)
            self.assertEqual(markup.count('role="contentinfo"'),1,str(page))
            for key in ('America/New_York','UTC','local'):
                self.assertIn(f'data-hub-clock="{key}"',markup,str(page))
            self.assertIn('href="/data/public-research-catalogue.json"',markup,str(page))

    def test_07_shared_brand_contract_and_source_counts(self):
        brand = json.loads((self.site/'assets/institutional-brand.json').read_text())
        css = (self.site/'assets/institutional-brand.css').read_bytes()
        self.assertEqual(hashlib.sha256(css).hexdigest(),brand['stylesheet']['sha256'])
        for font in brand['fonts']:
            self.assertEqual(hashlib.sha256((self.site/font['path'].lstrip('/')).read_bytes()).hexdigest(),font['sha256'])
            self.assertEqual(hashlib.sha256((self.site/font['license'].lstrip('/')).read_bytes()).hexdigest(),font['licenseSha256'])
        self.assertEqual(brand['rail']['research'],'#4a6f8f')
        archive=json.loads((self.site/'data/archive-index.json').read_text())
        source_count=sum(x['url'].startswith('/sources/') for x in archive)
        for route in ('','program','publications/reality-chain','evidence/NYC311-365D-001','archive'):
            markup=(self.site/route/'index.html').read_text()
            self.assertIn(f'SOURCES · {source_count}',markup)
            self.assertIn('id="source-context-panel"',markup)
            self.assertIn('class="research-shortcuts"',markup)
            self.assertIn('href="/assets/institutional-brand.css"',markup)

if __name__ == '__main__':
    unittest.main()
