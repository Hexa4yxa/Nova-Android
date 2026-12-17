from pathlib import Path
from playwright.sync_api import sync_playwright
import json
ROOT=Path(__file__).resolve().parent.parent
src=(ROOT/'assets/index.html').read_text()
hook=r'''
window.fixture383=(kind)=>{
 novaSpeech.stop();clearTimeout(travelTimer);g=fresh();ensureForest(g);ensureHook(g);ensureProgression(g,true);tab='world';travel=null;dialogue=null;introGate151=false;prologue17Active=false;settingsOpen=false;savesOpen=false;g.flags.prologue17Done=true;g.settings.voiceEnabled=false;nv115Selected='';nv115Scope='';g.hp=55;g.st=29;g.minutes=600;g.coins=1;
 document.getElementById('startGate151').hidden=true;document.getElementById('prologue17')?.remove();g.hook.stage=3;g.hook.pendingStory=null;
 g.pos=kind==='camp'?8:kind==='wolf'?3:kind==='map'?4:11;g.visited=[0,1,3,4,6,7,8,11];g.flags.shortcut=true;g.items['Сухарь']=2;
 const f=fw5State();f.current=null;for(const a of Object.values(f.animals)){a.pos=9;a.alive=true;}
 if(kind==='gate-sneak'||kind==='gate-night-sneak'){g.flags.finalChoice='sneak';}
 if(kind==='gate-night-open'){g.flags.finalChoice='work';}
 if(kind.includes('night'))g.minutes=1320;
 if(kind==='map')tab='map';
 if(kind==='road-secret'){g.flags.finalChoice='sneak';travel={target:12,gameMinutes:25,detail:'Дорога'};}
 if(kind==='road-gate'){g.flags.finalChoice='deal';travel={target:12,gameMinutes:20,detail:'Дорога'};}
 if(kind==='road-closed'){g.flags.finalChoice='deal';g.minutes=1190;travel={target:12,gameMinutes:25,detail:'Дорога'};}
 if(kind==='road-bridge'){g.pos=6;travel={target:11,gameMinutes:9,detail:'Тайная тропа'};}
 if(kind==='wolf'){startFight('roadWolf',false);if(g.battle){g.battle.nv172.phase='attack';g.battle.nv172.intent='charge';g.battle.nv172.place='tree';g.battle.nv172.range='mid';g.battle.nv172.weapon=null;}}
 render();window.scrollTo(0,0);
};
window.nova383Info=()=>({art:[...document.querySelectorAll('img[data-nv383-art]')].filter(nv378Visible).map(i=>i.dataset.nv383Art),scene:nv378Visible(document.querySelector('#scene')),coins:document.getElementById('locationSub')?.textContent,choice:g.flags.finalChoice,mins:g.minutes,st:g.st,fire:nv209Fire(),pos:g.pos,exits:exits(g.pos),battle:g.battle?.nv172?.phase,map:!!document.querySelector('.nv208-map'),mapRect:document.querySelector('.nv208-map .map-svg')?.getBoundingClientRect().bottom,nav:document.querySelector('.tabs')?.getBoundingClientRect().top,buttons:[...document.querySelectorAll('#main button')].filter(nv378Visible).map(x=>x.textContent.trim()).slice(0,12)});
window.nova383OpenCamp=()=>{const b=[...document.querySelectorAll('#main button')].find(x=>x.textContent.includes('Отдых и костёр'));if(b)b.click();};
window.nova383Fire=()=>{const b=document.querySelector('#main [data-action="nv209:fire"]');if(b&&!b.disabled)b.click();};
window.nova383WolfState=(name)=>{const s=g.battle.nv172;s.place='tree';s.range=name==='guard'?'near':'mid';s.weapon=name==='ready'?null:'club';s.durability=4;s.phase=name==='ready'?'attack':name==='guard'?'opening':'circle';s.intent='charge';s.lastAction=name==='guard'?'guard':name==='pick'?'pickup:club':'read';s.openingCause=name==='guard'?'block':'miss';render()};
window.nova383Select=()=>({day:nv383GateKey('sneak',false),night:nv383GateKey('sneak',true),route:nv383RoadKeys(11,12,true,'sneak',false,false),closed:nv383RoadKeys(11,12,true,'deal',false,true),guard:nv383WolfKey({place:'tree',phase:'opening',openingCause:'block',weapon:'club',durability:4,lastAction:'guard',range:'near'},true,'ясно')});
'''
src=src.replace('\n})();\n</script></body></html>',hook+'\n})();\n</script></body></html>')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote'],timeout=12000)
 page=b.new_page(viewport={'width':394,'height':853},is_mobile=True,device_scale_factor=1,has_touch=True)
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 page.set_content(src,wait_until='domcontentloaded',timeout=60000)
 page.wait_for_timeout(500)
 print('SELECTORS',page.evaluate('nova383Select()'),flush=True)
 results={}
 for k in ['gate-sneak','gate-night-sneak','gate-night-open','road-secret','road-gate','road-closed','road-bridge','map','camp','wolf']:
  page.evaluate('(k)=>fixture383(k)',k);page.wait_for_timeout(180)
  if k=='camp':page.evaluate('nova383OpenCamp()');page.wait_for_timeout(150);page.evaluate('nova383Fire()');page.wait_for_timeout(160)
  d=page.evaluate('nova383Info()');results[k]=d;print(k,json.dumps(d,ensure_ascii=False),flush=True)
  if k in ['road-secret','road-bridge']:
   page.wait_for_timeout(1150);results[k+'-second']=page.evaluate('nova383Info()');print(k+'-second',results[k+'-second']['art'],flush=True)
  if k=='wolf':
   for phase in ['pick','guard']:
    page.evaluate('(x)=>nova383WolfState(x)',phase);page.wait_for_timeout(100);results['wolf-'+phase]=page.evaluate('nova383Info()');print('wolf-'+phase,results['wolf-'+phase]['art'],flush=True)
  if k in ['gate-night-sneak','road-secret','wolf','camp','map']:
   page.screenshot(path=str(ROOT/f'{k}.png'))
 print('ERRORS',errs,flush=True)
 (ROOT/'r383_browser_results.json').write_text(json.dumps({'cases':results,'errors':errs},ensure_ascii=False,indent=2))
 b.close()
 assert not errs,errs
 assert 'gate_guard_day' in results['gate-sneak']['art']
 assert 'gate_blocked_night' in results['gate-night-sneak']['art'] and 12 not in results['gate-night-sneak']['exits']
 assert 'gate_cleared_night' in results['gate-night-open']['art'] and 12 not in results['gate-night-open']['exits']
 assert 'willow_day' in results['road-secret']['art'] and 'village_path_day' in results['road-secret-second']['art']
 assert 'gate_pass_day' in results['road-gate']['art'] and not results['road-closed']['art']
 assert 'bridge_day' in results['road-bridge']['art'] and 'willow_day' in results['road-bridge-second']['art']
 assert not results['map']['scene']
 assert 'camp_ignite_day' in results['camp']['art'] and results['camp']['fire']
 assert 'wolf_ready_day' in results['wolf']['art'] and 'wolf_pick_day' in results['wolf-pick']['art'] and 'wolf_guard_day' in results['wolf-guard']['art']
 print('PASS selected visual states, 394x853 Chromium (fixture); not Android.')
