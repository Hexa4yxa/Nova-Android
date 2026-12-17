// r384 — visible consequences. Render-only scene art, plus journal access after a real note.
// The gameplay source of truth remains r383: this block does not create traces,
// move NPCs, alter combat, advance time, award resources or write save data itself.
const nv384Art=__R384_ART__;
const nv384Alt={wolf_dodge:'Волк проскочил мимо и разворачивается',wolf_rise:'Герой поднимается после падения, волк на расстоянии',wolf_broken:'Сломанная ветка на земле',trace_small:'Мелкие отпечатки лап на сырой земле',trace_large:'Крупные неясные звериные отпечатки',trace_chase:'На тропе пересекаются мелкие и крупные отпечатки',avren_part:'Аврен начинает самостоятельный путь к стоянке',savr_part:'Савр отправляется к стоянке самостоятельно',cold_hearth:'Погасший очаг с остывшей золой'};
const nv384Original=new WeakMap();
const nv384Light=(k,night)=>k+(night?'_night':'_day');
// No successful-dodge art for grazes, falls, short snaps, armed hero or
// mismatched terrain. The resulting opening and last action are mandatory.
function nv384WolfKey(s,night,weather){
 if(!s||s.outcome||s.weapon||!['path','tree'].includes(s.place)||s.phase!=='opening'||s.range!=='mid'||['дождь','морось','туман'].includes(weather))return null;
 if(['guard','strike','holdSpear'].includes(s.lastAction)&&s.durability===0&&/Ветка сломалась\./.test(s.msg||''))return nv384Light('wolf_broken',night);
 if(s.lastAction==='sidestep'&&s.intent==='charge'&&s.openingCause==='miss')return nv384Light('wolf_dodge',night);
 if(s.lastAction==='rise'&&s.openingCause==='rise')return nv384Light('wolf_rise',night);
 return null;
}
// Match fw5Panel's own freshness rules; don't create a new trail or identify
// an unobserved species. A chase remains ambiguous, even if the predator left alive.
function nv384CurrentTrace(tracks,pos,day,step,clock){
 return (Array.isArray(tracks)?tracks:[]).slice().reverse().find(t=>t&&t.pos===pos&&t.to!==null&&t.day===day&&step-t.step<=3&&(!Number.isFinite(t.clock)||clock-t.clock<=180))||null;
}
function nv384TraceKey(t,night){
 if(!t||t.to===null)return null;
 if(t.result==='chase')return nv384Light('trace_chase',night);
 if(t.key==='hare')return nv384Light('trace_small',night);
 return ['wolf','scavenger'].includes(t.key)?nv384Light('trace_large',night):null;
}
// Existing progression was tied to the bridge/quest. A real wildlife note may
// precede that journey, yet its text already says "recorded in the journal".
// Unlock the existing journal only when the observation is actually saved.
function nv384JournalEvidence(state){
 const flags=state?.flags||{},obs=flags.forestLife5?.observations;
 return !!flags.fw6HareObserved||!!(obs&&Object.values(obs).some(v=>v&&typeof v.activity==='string'&&v.activity.trim()&&typeof v.advice==='string'&&v.advice.trim()));
}
const nv384ProgressBefore=progressionSignals;
progressionSignals=function(state){const r=nv384ProgressBefore(state);return {...r,journal:!!r.journal||nv384JournalEvidence(state)};};
function nv384Set(img,key,used){
 if(!img||!nv384Art[key])return false;
 const old=img.dataset.nv384Art,src=img.getAttribute('src');
 if(!old||src!==nv384Art[old])nv384Original.set(img,{src,alt:img.alt});
 if(src!==nv384Art[key])img.src=nv384Art[key];
 img.dataset.nv384Art=key;img.alt=nv384Alt[key.replace(/_(day|night)$/,'')];img.classList.add('nv384-native');used.add(img);return true;
}
function nv384Release(img){
 const old=img.dataset.nv384Art,o=nv384Original.get(img);
 if(img.classList.contains('nv384-trace-art')){img.remove();nv384Original.delete(img);return;}
 if(o&&img.getAttribute('src')===nv384Art[old]){if(o.src)img.src=o.src;else img.removeAttribute('src');img.alt=o.alt;}
 delete img.dataset.nv384Art;img.classList.remove('nv384-native');nv384Original.delete(img);
}
let nv384PartCue=null;
function nv384Journey(who,state=g){return who==='avren'?state.flags.forestWorld4?.nv307Escort:state.flags.nv258Traveler?.journey;}
function nv384PartTransition(who,before,after,pos){return !!after&&after.pos===pos&&(who==='avren'?['offer','walking'].includes(before)&&after.phase==='parted':(before===null||before==='walking')&&after.phase==='solo');}
function nv384PartWrap(fn,who){
 return function(act,...args){
  const whoGame=g,pos=g.pos,visit=nv231Visit(),before=nv384Journey(who)?.phase??null;
  const r=fn.call(this,act,...args);
  const after=nv384Journey(who);
  if(r&&act==='part'&&g===whoGame&&pos===g.pos&&visit===nv231Visit()&&nv384PartTransition(who,before,after,pos)){
   const cue={game:g,visit,who,journey:after,until:Date.now()+2400};nv384PartCue=cue;
   nv384Paint();setTimeout(()=>{if(nv384PartCue===cue){nv384PartCue=null;if(!document.hidden){nv384Paint();nv210Sync();}}},2450);
  }
  return r;
 };
}
nv307Action=nv384PartWrap(nv307Action,'avren');
nv309Action=nv384PartWrap(nv309Action,'savr');
nv258Choice=nv384PartWrap(nv258Choice,'savr');
// The solo NPC remains at the same location until the existing world clock moves
// him. Only the image temporarily changes: no blocking overlay or new button.
function nv384PartValid(cue){
 if(!cue||cue.game!==g||cue.visit!==nv231Visit()||cue.until<=Date.now()||cue.journey!==nv384Journey(cue.who)||cue.journey.pos!==g.pos)return false;
 return cue.journey.phase===(cue.who==='avren'?'parted':'solo');
}
function nv384ColdHearth(until,clock,fire){return !fire&&Number.isFinite(until)&&until>0&&until<=clock;}
function nv384Paint(){
 const m=document.getElementById('main'),body=document.body,used=new Set();if(!m)return;
 body.classList.remove('nv384-trace-focus');
 const ready=tab==='world'&&!travel&&!dialogue&&!introGate151&&!prologue17Active&&!settingsOpen&&!savesOpen&&g.hp>0;
 if(ready){
  const night=isNight();
  if(g.battle?.nv172){const k=nv384WolfKey(g.battle.nv172,night,g.weather);if(k)nv384Set(m.querySelector('.nv172-art[data-art-frame] img'),k,used);}
  else if(!g.enc24&&!g.roadIncident&&!g.hook?.pendingStory&&!g.flags.f52Result&&!nv315Danger()){
   // The actual visible, selected trace panel controls disclosure. Ordinary
   // travel and the exploration menu never pre-display a secret clue.
   const card=nv115Selected&&nv115Selected!=='@explore'&&[...m.querySelectorAll('.fw5-trace')].find(nv378Visible);
   if(card){
    const f=g.flags.forestLife5,t=nv384CurrentTrace(f?.tracks,g.pos,g.day,g.roadSteps||0,fw4Clock()),k=nv384TraceKey(t,night);
    if(k){let img=card.querySelector('.nv384-trace-art');if(!img){img=document.createElement('img');img.className='nv384-trace-art';card.prepend(img);}
     if(nv384Set(img,k,used))body.classList.add('nv384-trace-focus');
    }
   }else if(nv384PartValid(nv384PartCue)){
    const who=nv384PartCue.who,card=m.querySelector(who==='avren'?'.nv307-escort.nv308-solo':'.nv309-savr');
    if(nv378Visible(card)&&!['дождь','морось','туман'].includes(g.weather))nv384Set(card.querySelector('img'),nv384Light(who+'_part',night),used);
   }else if(g.pos===8&&nv384ColdHearth(g.flags.nv209FireUntil,f50Clock(),nv209Fire())){
    const camp=m.querySelector('.nv209-camp'),img=camp?.querySelector('.nv209-camp-art');
    if(nv378Visible(camp)&&nv378Visible(img))nv384Set(img,nv384Light('cold_hearth',night),used);
   }
  }
 }
 if(!nv384PartValid(nv384PartCue))nv384PartCue=null;
 for(const img of document.querySelectorAll('img[data-nv384-art]'))if(!used.has(img))nv384Release(img);
}
// Reuse the established offline ambience mixer. Quiet leaf rustle in ordinary
// daytime forest only; rain, water, fire, wolf, voice and night keep priority.
// The local deterministic noise generator is independent of all game RNG.
function nv384DayAmbient(conditions){
 return !!(conditions.day&&conditions.forest&&conditions.allowed&&conditions.sfx&&conditions.normal&&!conditions.other&&!conditions.voice&&!conditions.event);
}
const nv384AmbientBefore=nv210AmbientKind;
nv210AmbientKind=function(){
 const k=nv384AmbientBefore();if(k)return k;
 return nv384DayAmbient({day:!isNight(),forest:g.pos>=1&&g.pos<=10,allowed:nv139SceneAllowed(),sfx:g.settings?.sfxEnabled,normal:document.body.classList.contains('nv115-normal'),other:nv139SoundKind(),voice:novaSpeech.playing,event:!!(g.flags.f52Result||g.hook?.pendingStory||nv384PartValid(nv384PartCue))})?'dayLeaves':'';
};
function nv384Leaves(rate){
 const n=rate*12,out=new Float32Array(n);let seed=17623,slow=0,fast=0,prev=0;
 for(let i=0;i<n;i++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  const z=seed/2147483648-1,t=i/rate;
  slow=.994*slow+.006*z;fast=.86*fast+.14*z;
  const gust=.40+.26*Math.sin(2*Math.PI*t/7.5)+.18*Math.sin(2*Math.PI*t/3.9+.7);
  const leaf=fast-slow;
  const sample=(slow*.34+leaf*.19+(leaf-prev)*.09)*gust;
  prev=leaf;out[i]=sample*Math.max(0,Math.min(1,i/1024,(n-1-i)/1024));
 }
 return out;
}
const nv384SamplesBefore=nv210AmbientSamples;
nv210AmbientSamples=function(kind,rate){return kind==='dayLeaves'?nv384Leaves(rate):nv384SamplesBefore(kind,rate);};
const nv384SyncBefore=nv210Sync;
nv210Sync=function(...args){const r=nv384SyncBefore(...args);if(nv210Ambient?.kind==='dayLeaves')nv210Ambient.gain.gain.value=.085;return r;};
const nv384Style=document.createElement('style');nv384Style.textContent=`
html body.nv384-trace-focus.nv384-trace-focus #scene{display:none!important;height:0!important;min-height:0!important;max-height:0!important}
#main img.nv384-trace-art{display:block;width:100%;height:clamp(145px,34dvh,285px);object-fit:contain;border-radius:10px;background:#101d17;margin:4px 0 7px}
html body.nv350-outdoor[data-nv350-light] #main img.nv384-native,html body #main .nv172-art img.nv384-native,html body.nv350-outdoor #main .nv307-escort img.nv384-native,html body.nv350-outdoor[data-nv350-light] #main .nv209-camp img.nv384-native{filter:none!important;animation:none!important}
`;document.head.append(nv384Style);
const nv384RenderBefore=render;
render=function(...args){const r=nv384RenderBefore(...args);nv384Paint();nv210Sync();const q=document.querySelector('.header-brand .quiet');if(q)q.textContent='NOVA RPG · r384';document.title='NOVA RPG r384 — Следы и последствия';return r;};
const nv384ComposeBefore=nv115Compose;
nv115Compose=function(...args){const r=nv384ComposeBefore(...args);nv384Paint();nv210Sync();return r;};
nv384Paint();
