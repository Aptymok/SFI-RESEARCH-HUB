"""Optional real Chromium QA on the static build; requires Playwright + Chromium."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import os
import tempfile

ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
out=Path(os.environ.get('HUB_QA_OUTPUT',tempfile.mkdtemp(prefix='hub-browser-qa-')))
out.mkdir(parents=True,exist_ok=True)
try:
    with sync_playwright() as p:
        launch=dict(args=['--no-sandbox','--disable-dev-shm-usage','--single-process'])
        if os.getenv('CHROMIUM_PATH'):launch['executable_path']=os.environ['CHROMIUM_PATH']
        browser=p.chromium.launch(**launch)
        page=browser.new_page(viewport={'width':1440,'height':1100})
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        for name,path in [('home','/'),('program','/program/'),('article','/publications/reality-chain/'),('evidence','/evidence/NYC311-365D-001/'),('methodology','/methodology/'),('archive','/archive/')]:
            response=page.goto(base+path,wait_until='networkidle')
            assert response.status==200,(path,response.status)
            assert page.locator('main').count()==1,path
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),path
            page.screenshot(path=str(out/(name+'.png')))
        results={}
        for term in ['MIHM','MIHM-T','SFT','System Friction Theory','Reality Chain']:
            page.locator('#archive-query').fill(term)
            count=int(page.locator('#archive-status').inner_text().split()[0])
            assert count>0,(term,count);results[term]=count
        assert results['SFT']==results['System Friction Theory'],results
        page.locator('#archive-query').fill('ZnotArealTermZZ')
        assert page.locator('#archive-status').inner_text()=='0 public records'
        page.goto(base+'/evidence/?object=WS-MANHATTAN',wait_until='networkidle')
        assert page.locator('#evidence-object').input_value()=='WS-MANHATTAN'
        subset=int(page.locator('#evidence-status').inner_text().split()[0])
        page.locator('#evidence-object').select_option('')
        assert 0<subset<int(page.locator('#evidence-status').inner_text().split()[0])
        page.goto(base+'/publications/reality-chain/',wait_until='networkidle')
        initial=page.locator('#passport-context h3').inner_text()
        page.locator('#rc-evaluation').scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        assert page.locator('#passport-context h3').inner_text()!=initial
        page.locator('#reader-theme').click()
        assert page.locator('body.reader-dark').count()
        page.locator('#reader-theme').click()
        page.locator('#reader-mode').click()
        assert page.locator('body.reader-focus').count()
        assert not errors,errors
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        for name,path in [('mobile-home','/'),('mobile-program','/program/'),('mobile-article','/publications/reality-chain/'),('mobile-evidence','/evidence/NYC311-365D-001/'),('mobile-archive','/archive/')]:
            assert mobile.goto(base+path,wait_until='networkidle').status==200
            dimensions=mobile.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})')
            assert dimensions['width']<=392 and dimensions['scroll']<=392,(path,dimensions)
            mobile.screenshot(path=str(out/(name+'.png')))
        mobile.goto(base+'/',wait_until='networkidle')
        mobile.locator('#menu-toggle').click()
        assert mobile.locator('#navlinks').is_visible()
        mobile.locator('#navlinks a[href="/program/"]').click()
        assert mobile.url.endswith('/program/')
        browser.close()
    print('Browser QA passed:',results, 'Manhattan evidence subset:',subset,'Screenshots:',out)
finally: server.shutdown()
