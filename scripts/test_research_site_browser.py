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
        # Results take precedence in the public editorial UI; method and exact
        # claim scope remain accessible as a separate section.
        for width,height in [(1440,1100),(390,844)]:
            page.set_viewport_size({'width':width,'height':height})
            assert page.goto(base+'/',wait_until='networkidle').status==200
            highlights=page.locator('#recent-results')
            assert highlights.locator('.research-card').count()==3
            assert '4.5605607' in highlights.inner_text() and '297.516' in highlights.inner_text()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            highlights.screenshot(path=str(out/(f'editorial-results-{width}.png')))
            assert page.goto(base+'/evidence/PTE-EXPLORATORY-001/',wait_until='networkidle').status==200
            headline=page.locator('.content-head')
            assert '4.5605607' in headline.inner_text()
            detail=page.locator('.evidence-method')
            assert 'claim boundary' in detail.inner_text().lower() and 'not net path savings' in detail.inner_text()
            headline.screenshot(path=str(out/(f'editorial-evidence-{width}.png')))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.goto(base+'/objects/SFI-C0/',wait_until='networkidle').status==200
            key=page.locator('.sft-reading-key')
            key.locator('summary').click()
            assert 'carry no physical units or calibrated field' in key.inner_text()
            key.screenshot(path=str(out/(f'editorial-reading-key-{width}.png')))
        # The landing occupies the first viewport below its sticky header.
        # The institutional rail must remain fixed without covering page content.
        for width,height in [(1440,900),(1280,720),(1024,768),(768,1024)]:
            page.set_viewport_size({'width':width,'height':height})
            page.goto(base+'/',wait_until='networkidle')
            measure=page.evaluate('''() => {
                const r=s=>document.querySelector(s).getBoundingClientRect();
                const rail=r('.research-rail'), header=r('.top'), hero=r('.hero'), cue=r('.hero-scroll'), stats=r('#public-record'), footer=r('.hub-statusbar');
                return {rail:rail.width, color:getComputedStyle(document.querySelector('.research-rail')).backgroundColor, railY:rail.top, railHeight:rail.height, headerLeft:header.left, heroTop:hero.top, headerBottom:header.bottom, heroBottom:hero.bottom,footerTop:footer.top,footerBottom:footer.bottom,cueTop:cue.top,cueBottom:cue.bottom,statsTop:stats.top,scroll:document.documentElement.scrollWidth,width:innerWidth,height:innerHeight};
            }''')
            expectedRail=max(4,min(width*.0175,25))
            assert abs(measure['rail']-expectedRail)<1,measure
            assert measure['color']=='rgb(74, 111, 143)' and measure['railY']==0 and abs(measure['railHeight']-height)<1,measure
            assert abs(measure['headerLeft']-measure['rail'])<1 and abs(measure['heroTop']-measure['headerBottom'])<2,measure
            assert measure['heroBottom']>=measure['footerTop']-2 and measure['statsTop']>=measure['heroBottom']-1 and abs(measure['footerBottom']-height)<1,measure
            assert measure['cueTop']>=measure['heroTop'] and measure['cueBottom']<=measure['footerTop']+2,measure
            assert measure['scroll']<=width+2,measure
            if width>=1024:
                assert measure['heroBottom']<=measure['footerTop']+2,measure
            page.screenshot(path=str(out/(f'viewport-{width}x{height}.png')))
            page.locator('.hero-scroll').click()
            page.wait_for_timeout(500)
            assert page.evaluate('window.scrollY')>0
            assert page.evaluate("document.querySelector('.research-rail').getBoundingClientRect().top")==0
        for width,height in [(1440,1000),(390,844)]:
            page.set_viewport_size({'width':width,'height':height})
            assert page.goto(base+'/objects/SFI-C0/',wait_until='networkidle').status==200
            assert page.locator('.sft-concept svg[role=img]').count()==4
            assert page.locator('.sft-evidence svg[role=img]').count()==3
            assert page.locator('.sft-values').count()==3
            assert page.locator('.sft-jump a').count()==5
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
            for key in ('field','path','projection','scale','pte','nyc','smartstar'):
                el=page.locator('#sft-'+key)
                assert el.is_visible()
                assert el.locator('svg title').text_content()
                assert el.locator('svg desc').text_content()
                el.screenshot(path=str(out/(f'sft-{key}-{width}.png')))
            page.locator('.sft-jump a').first.click()
            assert page.url.endswith('#sft-field')
            assert page.locator('#sft-pte a').get_attribute('href')=='/evidence/PTE-EXPLORATORY-001/'
        page.set_viewport_size({'width':1440,'height':1100})
        page.goto(base+'/objects/WS-HORIZON/',wait_until='networkidle')
        assert page.locator('.brand-name').inner_text()=='SFI RESEARCH HUB'
        assert page.get_by_role('link',name='SYSTEM FRICTION INSTITUTE ↗',exact=True).is_visible()
        assert page.locator('.hub-statusbar').is_visible()
        for el in page.locator('[data-hub-clock]').all():
            assert len(el.inner_text().split(':'))==3
            assert el.get_attribute('datetime').endswith('Z')
        clock=page.locator('[data-hub-clock="UTC"]').inner_text()
        page.wait_for_timeout(1100)
        assert page.locator('[data-hub-clock="UTC"]').inner_text()!=clock
        assert page.locator('.status-catalogue').inner_text().startswith('PUBLIC RESEARCH CATALOGUE')

        button=page.get_by_role('button',name='Open source context')
        button.click()
        assert page.locator('#source-context-panel').is_visible()
        assert page.locator('#source-context-panel').get_by_text('Reconstruction Horizon',exact=False).count()>0
        assert page.locator('#sources-toggle').get_attribute('aria-expanded')=='true'
        page.screenshot(path=str(out/'sources-context.png'))
        page.keyboard.press('Escape')
        assert not page.locator('#source-context-panel').is_visible()
        assert button.evaluate('el=>el===document.activeElement')
        page.locator('#sources-toggle').click()
        assert button.get_attribute('aria-expanded')=='true'
        page.locator('main h1').click()
        assert not page.locator('#source-context-panel').is_visible()
        page.get_by_role('link',name='Citation or Reality Passport').click()
        assert page.url.endswith('#record-passport')
        page.get_by_role('link',name='Search public archive').click()
        assert page.url.endswith('/archive/#archive-query')
        assert page.locator('#archive-query').evaluate('el=>el===document.activeElement')
        page.goto(base+'/archive/',wait_until='networkidle')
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
        mobile_geometry=mobile.evaluate('''() => {
            const r=s=>document.querySelector(s).getBoundingClientRect();
            return {rail:r('.research-rail').width, railHeight:r('.research-rail').height, headerLeft:r('.top').left, cueBottom:r('.hero-scroll').bottom, viewport:innerHeight, footerTop:r('.hub-statusbar').top, footerBottom:r('.hub-statusbar').bottom, heroBottom:r('.hero').bottom, statsTop:r('#public-record').top};
        }''')
        assert abs(mobile_geometry['rail']-390*.0175)<1 and abs(mobile_geometry['headerLeft']-mobile_geometry['rail'])<1,mobile_geometry
        assert mobile_geometry['railHeight']>=mobile_geometry['viewport']-2 and mobile_geometry['heroBottom']>=mobile_geometry['footerTop'] and mobile_geometry['cueBottom']<=mobile_geometry['footerTop'] and abs(mobile_geometry['footerBottom']-mobile_geometry['viewport'])<1,mobile_geometry
        assert mobile_geometry['statsTop']>=mobile_geometry['heroBottom']-1
        assert mobile.get_by_role('link',name='SYSTEM FRICTION INSTITUTE ↗',exact=True).is_visible()
        assert mobile.locator('.hub-statusbar').is_visible()
        mobile.locator('#sources-toggle').click()
        assert mobile.locator('#source-context-panel').is_visible()
        panel=mobile.locator('#source-context-panel').bounding_box()
        assert panel['x']>=mobile_geometry['rail'] and panel['x']+panel['width']<390,panel
        mobile.screenshot(path=str(out/'mobile-sources-context.png'))
        mobile.locator('#source-context-close').click()
        assert not mobile.locator('#source-context-panel').is_visible()
        mobile.locator('#menu-toggle').click()
        assert mobile.locator('#navlinks').is_visible()
        mobile.locator('#navlinks a[href="/program/"]').click()
        assert mobile.url.endswith('/program/')
        browser.close()
    print('Browser QA passed:',results, 'Manhattan evidence subset:',subset,'Screenshots:',out)
finally: server.shutdown()
