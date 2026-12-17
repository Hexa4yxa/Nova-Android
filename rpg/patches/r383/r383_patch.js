// r383 — scene-state illustration pass. No quest/route/combat/save mutations.
// Art is selected from already committed gameplay state. A short visual replay
// may depict a completed action, but it must never prolong a gameplay timer.
const nv383Art=__R383_ART__;
const nv383Original=new WeakMap();
let nv383Road=null,nv383Work=null,nv383Camp=null,nv383CampCue=null;
function nv383TimeKey(key,night){return key+(night?'_night':'_day');}
// A shortcut is a bypass, not an official admission or a completed clearance.
function nv383GateKey(choice,closed){
 if(choice==='battle')return null; // do not show a defeated guard standing at his post
 if(closed)return !choice||choice==='sneak'?'gate_blocked_night':'gate_cleared_night';
 return !choice||choice==='sneak'?'gate_guard_day':null;
}
function nv383RoadKeys(from,to,shortcut,choice,night,closedOnArrival){
 const k=x=>nv383TimeKey(x,night);
 if(shortcut&&from===6&&to===11)return [k('bridge'),k('willow')];
 if(shortcut&&from===11&&to===6)return [k('willow'),k('bridge')];
 if(from===11&&to===12&&!closedOnArrival){
  if(choice==='sneak')return [k('willow'),k('village_path')];
  if(!night&&['work','deal'].includes(choice))return ['gate_pass_day'];
 }
 return [];
}
// The wolf still uses the existing state machine. These narrow guards avoid
// depicting a carried weapon as a fresh pickup, a wrong terrain, or a result
// frame when the hero has already been knocked down.
function nv383WolfKey(s,night,weather){
 if(!s||s.outcome||!['tree','path'].includes(s.place)||s.phase==='pinned'||s.phase==='down'||['дождь','морось'].includes(weather))return null;
 if(s.place==='tree'&&s.lastAction==='pickup:club'&&s.weapon==='club'&&s.durability>0&&s.range==='mid'&&['watch','circle','opening'].includes(s.phase))return nv383TimeKey('wolf_pick',night);
 if(s.place==='tree'&&s.lastAction==='guard'&&s.weapon==='club'&&s.durability>0&&s.phase==='opening'&&s.openingCause==='block'&&s.range==='near')return nv383TimeKey('wolf_guard',night);
 if(s.phase==='attack'&&s.intent==='charge'&&!s.weapon&&s.range==='mid')return nv383TimeKey('wolf_ready',night);
 return null;
}
const nv383Alt={gate_guard_day:'Страж стоит у заваленного прохода',gate_work_day:'Герой и страж убирают последнюю ветку',gate_pass_day:'Герой проходит через открытые ворота',gate_blocked_night:'Ворота закрыты, завал остался',gate_cleared_night:'Расчищенная дорога, но ворота закрыты до утра',bridge:'Тайная тропа спускается под старый мост',willow:'Скрытый путь огибает старую иву',village_path:'Лес заканчивается, впереди Серые крыши',wolf_ready:'Волк присел перед прыжком',wolf_pick:'Герой подбирает дубину у корней дерева',wolf_guard:'Герой прикрывается дубиной от волка',camp_ignite:'Герой разводит огонь в каменном очаге',camp_rest:'Герой отдыхает у горящего костра',arm:'Герой осматривает ушибленную руку'};
function nv383Set(img,key,used){
 if(!img||!nv383Art[key])return;used.add(img);
 const old=img.dataset.nv383Art,src=img.getAttribute('src');
 if(!old||src!==nv383Art[old])nv383Original.set(img,{src,alt:img.alt});
 if(src!==nv383Art[key])img.src=nv383Art[key];
 img.alt=nv383Alt[key]||nv383Alt[key.replace(/_(day|night)$/,'')]||'Сцена приключения';
 img.dataset.nv383Art=key;img.classList.add('nv383-native');
}
function nv383Release(img){const old=img.dataset.nv383Art,o=nv383Original.get(img);if(o&&img.getAttribute('src')===nv383Art[old]){if(o.src)img.src=o.src;else img.removeAttribute('src');img.alt=o.alt;}delete img.dataset.nv383Art;img.classList.remove('nv383-native');nv383Original.delete(img);}
function nv383Later(){setTimeout(()=>{if(!document.hidden)nv383Paint();},1150);}
function nv383SameCamp(){return !!nv383CampCue&&nv383CampCue.game===g&&nv383CampCue.visit===nv231Visit()&&nv383CampCue.until>Date.now()&&g.pos===8;}
function nv383CueCamp(key){nv383CampCue={game:g,visit:nv231Visit(),key,until:Date.now()+1100};nv383Later();}
// Rest results are detected from the actual clock change, never the click itself.
// The original handlers still own all HP, energy, food, time and saving.
function nv383RestWrap(fn){return function(...args){const who=g,clock=f50Clock(),atCamp=g.pos===8&&nv209Fire();const r=fn.apply(this,args);if(atCamp&&g===who&&g.pos===8&&f50Clock()>clock&&nv209Fire()){nv383CueCamp('camp_rest');nv383Paint();}return r;};}
rest=nv383RestWrap(rest);shortRest=nv383RestWrap(shortRest);
function nv383Paint(){
 const main=document.getElementById('main'),body=document.body,used=new Set();if(!main)return;
 const ready=!settingsOpen&&!savesOpen&&!introGate151&&!prologue17Active&&g.hp>0;
 body.classList.toggle('nv383-map',ready&&tab==='map'&&!travel&&!dialogue);
 if(ready&&tab==='world'){
  const night=isNight(),photo=document.querySelector('#sceneArt .scene-photo');
  if(travel&&!dialogue&&!g.battle&&!g.enc24&&!g.roadIncident){
   const keys=nv383RoadKeys(g.pos,travel.target,g.flags.shortcut,g.flags.finalChoice,night,nv334GateClosed(g.minutes+(travel.gameMinutes||15)));
   if(keys.length){if(!nv383Road||nv383Road.travel!==travel){nv383Road={travel,start:Date.now()};nv383Later();}
    const key=keys[Date.now()-nv383Road.start>=1050?keys.length-1:0];nv383Set(photo,key,used);n35BackdropSync();
   }
  }else nv383Road=null;
  if(!travel&&g.pos===11&&!g.battle&&!g.enc24&&!g.roadIncident){
   if(dialogue?.who==='guard'){
    const k=nv383GateKey(g.flags.finalChoice,nv334GateClosed());if(k&&nv321GateOffer())nv383Set(document.querySelector('.dialogue-sheet .cine-person16 img'),k,used);
   }else if(!dialogue){const k=nv383GateKey(g.flags.finalChoice,nv334GateClosed());if(k)nv383Set(photo,k,used);
    const receipt=main.querySelector('.nv320-gate-result');if(receipt&&nv320Current(nv320GateReceipt)&&g.flags.finalChoice==='work'&&nv378Visible(receipt)){
     if(nv383Work?.receipt!==nv320GateReceipt){nv383Work={receipt:nv320GateReceipt,start:Date.now()};nv383Later();}
     const img=receipt.querySelector('img.nv321-event-art');if(night)nv383Set(img,'gate_cleared_night',used);
     else if(Date.now()-nv383Work.start<1050)nv383Set(img,'gate_work_day',used);
    }n35BackdropSync();
   }
  }
  if(g.battle&&g.battle.nv172){const k=nv383WolfKey(g.battle.nv172,night,g.weather);if(k)nv383Set(main.querySelector('.nv172-art[data-art-frame] img'),k,used);}
  // Fire imagery changes only after ignition has committed. Loading or entering
  // someone else's existing campfire must not replay the lighting action.
  if(g.pos===8&&!travel&&!dialogue&&!g.battle&&!g.enc24&&!g.roadIncident){
   const fire=nv209Fire(),until=g.flags.nv209FireUntil||0,visit=nv231Visit();
   if(nv383Camp?.game===g&&nv383Camp.visit===visit&&nv383Camp.until!==until&&fire)nv383CueCamp('camp_ignite');
   nv383Camp={game:g,visit,until};
   const card=main.querySelector('.nv209-camp');if(card&&nv378Visible(card)&&nv383SameCamp()&&fire)nv383Set(card.querySelector('.nv209-camp-art'),nv383TimeKey(nv383CampCue.key,night),used);
   // The injury close-up is limited to the shelter and an explicitly open
   // care panel. It must never appear on an uninjured hero or elsewhere.
   const care=[...main.querySelectorAll('.f50-care')].find(nv378Visible);
   if(care&&g.wounds?.includes('Рука')&&!nv315Danger()&&!nv378Visible(card)){
    let img=care.querySelector('.nv383-arm');if(!img){img=document.createElement('img');img.className='nv383-arm';care.prepend(img);}nv383Set(img,nv383TimeKey('arm',night),used);body.classList.add('nv383-arm-shot');
   }else body.classList.remove('nv383-arm-shot');
  }else{nv383Camp=null;nv383CampCue=null;body.classList.remove('nv383-arm-shot');}
 }else{nv383Camp=null;nv383CampCue=null;body.classList.remove('nv383-arm-shot');}
 for(const img of document.querySelectorAll('img[data-nv383-art]'))if(!used.has(img)){if(img.classList.contains('nv383-arm'))img.remove();else nv383Release(img);}
 // Keep ambient background in step with the current foreground location.
 if(ready&&tab==='world'&&!dialogue)n35BackdropSync();
 const loc=document.getElementById('locationSub');if(loc){const n=Math.abs(Number(g.coins)||0),t=n%100,u=n%10,w=t>=11&&t<=14?'монет':u===1?'монета':u>=2&&u<=4?'монеты':'монет';loc.textContent=timeText()+' · '+g.coins+' '+w;}
}
const nv383Style=document.createElement('style');nv383Style.textContent=`
html body.nv383-map #scene{display:none!important}html body.nv383-map #main .nv208-map .map-svg{max-height:min(70dvh,calc(100dvh - 205px));width:100%;height:auto;object-fit:contain}
html body.n35.n37 #scene #sceneArt .scene-photo.nv383-native,html body.nv350-outdoor #main img.nv383-native,html body #main .nv172-art img.nv383-native,html body .dialogue-layer .cine-person16 img.nv383-native{filter:none!important;animation:none!important}
html body.nv383-arm-shot #scene{display:none!important}#main img.nv383-arm{width:100%;max-height:30dvh;object-fit:contain;border-radius:10px;display:block;margin:4px 0}
`;document.head.append(nv383Style);
const nv383RenderBefore=render;render=function(...args){const r=nv383RenderBefore(...args);nv383Paint();const q=document.querySelector('.header-brand .quiet');if(q)q.textContent='NOVA RPG · r383';document.title='NOVA RPG r383 — Живые сцены';return r;};
const nv383ComposeBefore=nv115Compose;nv115Compose=function(...args){const r=nv383ComposeBefore(...args);nv383Paint();return r;};
const nv383CineBefore=cine16Draw;cine16Draw=function(...args){const r=nv383CineBefore(...args);nv383Paint();return r;};
nv383Paint();
