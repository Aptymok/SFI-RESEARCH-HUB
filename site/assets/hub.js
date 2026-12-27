'use strict';
const menu=document.getElementById('menu-toggle'), nav=document.getElementById('navlinks');
if(menu&&nav) menu.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});
document.querySelectorAll('a[href]').forEach(a=>{if(a.pathname===location.pathname&&a.closest('.navlinks'))a.classList.add('active');});
async function copyText(value,button){try{await navigator.clipboard.writeText(value);const old=button.textContent;button.textContent='Copied';setTimeout(()=>button.textContent=old,1500);}catch{button.textContent='Copy unavailable; select the text';}}
document.querySelectorAll('[data-copy-code]').forEach(button=>button.addEventListener('click',()=>copyText(document.getElementById(button.dataset.copyCode).textContent,button)));
const cite=document.getElementById('reader-cite');
if(cite)cite.addEventListener('click',()=>copyText('Marín Liera, J. A. (2026). Institutional Reality as a Correctible Evidence Chain [Working paper]. Zenodo. https://doi.org/10.5281/zenodo.24298387',cite));
const mode=document.getElementById('reader-mode'),theme=document.getElementById('reader-theme');
if(mode) mode.addEventListener('click',()=>{const on=document.body.classList.toggle('reader-focus');mode.textContent=on?'Show contents & passport':'Reading mode';});
if(theme) theme.addEventListener('click',()=>{const on=document.body.classList.toggle('reader-dark');theme.textContent=on?'Light theme':'Dark theme';});
const passport=document.getElementById('passport-context');
if(passport){
 fetch('/data/article-notes.json').then(r=>{if(!r.ok)throw Error('notes unavailable');return r.json();}).then(notes=>{
  let active='';
  function render(){
    let section=document.querySelector('.rc-section');
    for(const el of document.querySelectorAll('.rc-section')) {if(el.getBoundingClientRect().top<=195)section=el;else break;}
    if(!section||section.dataset.note===active)return;
    active=section.dataset.note;const note=notes[active]||notes.abstract;
    passport.replaceChildren();
    for(const [tag,cls,text] of [['div','mono',note.where],['h3','',note.title],['p','',note.text]]){
      const el=document.createElement(tag);el.className=cls;el.textContent=text;passport.append(el);
    }
    for(const [url,label] of [...(note.links||[]),...(note.external||[])]){
      if(!url.startsWith('/')&&!url.startsWith('https://'))continue;
      const a=document.createElement('a');a.href=url;a.textContent=label+' ↗';const div=document.createElement('div');div.append(a);passport.append(div);
    }
  }
  window.addEventListener('scroll',render,{passive:true});render();
 }).catch(()=>{});
}
const query=document.getElementById('archive-query'), kind=document.getElementById('archive-kind');
if(query&&kind){
 const cards=[...document.querySelectorAll('[data-archive-index]')],status=document.getElementById('archive-status');let records=[];
 const aliasGroups=[['mihm','modelo integral homeostático multinodo','modelo integral homeostatico multinodo','integral homeostatic multinode model'],['mihm-t','mihmt','mihm temporal','temporal mihm'],['sft','system friction theory','teoría de fricción sistémica','teoria de friccion sistemica'],['reconstruction horizon','recreation horizon','horizonte de reconstrucción'],['reality chain','cadena de realidad','sfi-rc']];
 const normal=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 function render(){
   const original=normal(query.value.trim());const tokens=original.split(/\s+/).filter(Boolean);const aliases=aliasGroups.find(g=>g.map(normal).includes(original))?.map(normal)||[];
   let count=0;
   for(let i=0;i<cards.length;i++){
     const rec=records[i]||{};const blob=normal([rec.title,rec.path,rec.text,rec.repository,cards[i].textContent].join(' '));
     const show=(!kind.value||rec.repository===kind.value)&&(!original||tokens.every(t=>blob.includes(t))||aliases.some(a=>blob.includes(a)));
     cards[i].hidden=!show;if(show)count++;
   }
   status.textContent=count+' public records';
 }
 query.addEventListener('input',render);kind.addEventListener('change',render);
 fetch('/data/archive-index.json').then(r=>{if(!r.ok)throw Error('index unavailable');return r.json();}).then(x=>{records=x;render();}).catch(()=>{status.textContent='Full-text index could not load; visible titles remain available.'});
}
const evidenceObject=document.getElementById('evidence-object');
if(evidenceObject){
  const status=document.getElementById('evidence-status'),cards=[...document.querySelectorAll('[data-evidence-objects]')];
  function filter(){
    let count=0;
    for(const card of cards){const show=!evidenceObject.value||card.dataset.evidenceObjects.split(' ').includes(evidenceObject.value);card.hidden=!show;if(show)count++;}
    status.textContent=count+' public evidence records';
  }
  const selected=new URLSearchParams(location.search).get('object');
  if(selected&&[...evidenceObject.options].some(x=>x.value===selected))evidenceObject.value=selected;
  evidenceObject.addEventListener('change',filter);filter();
}

/* Non-modal, per-route public-source drawer. Both controls share expanded state. */
const sourcePanel=document.getElementById('source-context-panel');
const sourceTriggers=[...document.querySelectorAll('[data-sources-trigger]')];
const sourceClose=document.getElementById('source-context-close');
if(sourcePanel&&sourceTriggers.length){
 let lastTrigger=null;
 function closeSources(restoreFocus){
   sourcePanel.hidden=true;
   for(const button of sourceTriggers)button.setAttribute('aria-expanded','false');
   if(restoreFocus&&lastTrigger)lastTrigger.focus();
 }
 function openSources(trigger){
   lastTrigger=trigger;
   sourcePanel.hidden=false;
   for(const button of sourceTriggers)button.setAttribute('aria-expanded','true');
   if(nav?.classList.contains('open')){nav.classList.remove('open');menu?.setAttribute('aria-expanded','false');}
   document.getElementById('source-context-title').focus();
 }
 for(const button of sourceTriggers)button.addEventListener('click',()=>sourcePanel.hidden?openSources(button):closeSources(true));
 sourceClose?.addEventListener('click',()=>closeSources(true));
 document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!sourcePanel.hidden){event.preventDefault();closeSources(true);}});
 document.addEventListener('pointerdown',event=>{if(!sourcePanel.hidden&&!sourcePanel.contains(event.target)&&!sourceTriggers.some(button=>button.contains(event.target)))closeSources(false);});
}
if(location.hash==='#archive-query')document.getElementById('archive-query')?.focus({preventScroll:true});

/* Reference clocks use the browser's current clock and genuine time-zone rules.
   LOCAL is the browser's local zone, never an assumed user location. */
const hubClocks=[...document.querySelectorAll('[data-hub-clock]')];
if(hubClocks.length){
 const formatters=hubClocks.map(el=>new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',...(el.dataset.hubClock==='local'?{}:{timeZone:el.dataset.hubClock})}));
 function tickHubClocks(){
   const now=new Date();
   hubClocks.forEach((el,index)=>{el.textContent=formatters[index].format(now);el.dateTime=now.toISOString();});
 }
 tickHubClocks();setInterval(tickHubClocks,1000);
}
