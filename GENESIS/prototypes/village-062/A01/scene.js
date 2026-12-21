'use strict';
// Isolated illustration. Only the geometry comes from #49. No world or storage access.
const slots=[[460,290],[345,285],[230,250],[480,205]];
const near=[340,118,240,272], far=[0,0,600,680];
const $=id=>document.getElementById(id), canvas=$('world'), ctx=canvas.getContext('2d',{alpha:false});
const terrain=new Image(), atlas=new Image();
const state={stage:2,broken:false,overview:false,debug:false,paused:matchMedia('(prefers-reduced-motion: reduce)').matches,
  selected:false,time:0,ready:false};
const stages=['Свободный участок','Собираем каркас','Дом готов'];
const cam=()=>state.overview ? far:near;
const geometry=(x,y)=>{const [l,t,w,h]=cam(),r=canvas.getBoundingClientRect();return [l+(x-r.left)*w/r.width,t+(y-r.top)*h/r.height]};
function position(t){
  // Keep the feet on the bend of the path; pause briefly at each end.
  const cycle=t%12, back=cycle>=6, part=cycle%6;
  const phase=Math.min(1,part/5.2),u=back?1-phase:phase;
  return {x:370+101*u,y:313-11*u*u,back,walking:phase<1,
    frame:phase===1?1:Math.floor(part*5.6)%2};
}
function houseAt(x,y,n){
  return slots.findIndex(([a,b],i)=>i<n&&Math.abs(a-x)<43&&y>b-75&&y<b+20);
}
function pick(x,y,p){
  // Same priority as #49; diagnostic mode enables the four test rectangles.
  if(Math.hypot(p.x-x,p.y-7-y)<18)return 'person';
  const house=houseAt(x,y,state.debug?4:state.stage===2?1:0);
  if(house>=0)return 'home'+(house+1);
  if(Math.abs(x-460)<43&&y>215&&y<310)return 'plot';
  if(x>=425&&x<=550&&y>=315&&y<=353)return 'fence';
  return '';
}
function ellipse(x,y,w,h,c){
  ctx.beginPath();ctx.ellipse(x,y,w,h,0,0,Math.PI*2);ctx.fillStyle=c;ctx.fill();
}
function shade(x,y,w,h){
  ctx.save();ctx.translate(x,y);ctx.scale(w,h);
  let g=ctx.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,'#21170bdd');g.addColorStop(1,'#39221200');
  ellipse(0,0,1,1,g);ctx.restore();
}
function plot(){
  if(!state.stage){
    ctx.save();ctx.strokeStyle='#fff5b1';ctx.lineWidth=1.5;ctx.setLineDash([5,3]);
    ctx.beginPath();ctx.moveTo(415,279);ctx.lineTo(444,256);ctx.lineTo(505,267);ctx.lineTo(478,292);ctx.closePath();
    ctx.fillStyle='#78512533';ctx.fill();ctx.stroke();
    ctx.setLineDash([]);ellipse(460,273,11,11,'#12382ae8');
    ctx.beginPath();ctx.moveTo(455,273);ctx.lineTo(465,273);ctx.moveTo(460,268);ctx.lineTo(460,278);ctx.stroke();ctx.restore();
    return;
  }
  shade(467,284,62,16);shade(461,287,48,10);
  ctx.drawImage(atlas,state.stage===2?22:528,70,486,433,411,207,98,88);
}
function palisade(){
  shade(489,349,74,7);
  ctx.drawImage(atlas,state.broken?545:35,645,447,230,425,317,125,36);
}
function resident(p){
  ctx.save();ctx.translate(p.x,p.y);
  if(state.selected){ellipse(0,0,11,4,'#ffe796');ellipse(0,0,9,3,'#536c2e')}
  shade(2,0,9,2.4);ctx.scale(p.back?-1:1,1);
  const bob=p.frame&&p.walking?-.5:0;
  ctx.drawImage(atlas,p.frame?611:119,1030,277,435,-8.25,-25.4+bob,16.5,26);
  if(state.selected){
    ctx.fillStyle='#fff2aa';ctx.beginPath();ctx.moveTo(-4,-33);ctx.lineTo(4,-33);ctx.lineTo(0,-28);ctx.fill();
  }
  ctx.restore();
}
function zones(p){
  ctx.save();ctx.font='bold 10px sans-serif';ctx.lineWidth=1.2;
  for(let [i,[x,y]] of slots.entries()){
    const color=i===0?'#ffd267':'#8ff3fa';
    ctx.fillStyle='#12302833';ctx.fillRect(x-43,y-75,86,95);
    ctx.strokeStyle=color;ctx.strokeRect(x-43,y-75,86,95);
    ctx.fillStyle='#0a2925';ctx.fillRect(x-42,y-74,19,14);
    ctx.fillStyle=color;ctx.fillText('#'+(i+1),x-40,y-63);
  }
  ctx.fillStyle='#ff624799';ctx.fillRect(437,215,66,10);
  ctx.strokeStyle='#fff';ctx.beginPath();ctx.arc(p.x,p.y-7,18,0,2*Math.PI);ctx.stroke();
  ctx.restore();
}
let lastPerson=position(0);
function draw(){
  if(!state.ready)return;
  const [x,y,w,h]=cam(),k=canvas.width/w;
  ctx.setTransform(k,0,0,k,-x*k,-y*k);
  ctx.drawImage(terrain,0,0,600,680);
  plot();lastPerson=position(state.time);resident(lastPerson);palisade();
  if(state.debug)zones(lastPerson);
}
function update(message){
  for(let i=0;i<3;i++)$('s'+i).setAttribute('aria-pressed',String(state.stage===i));
  $('slot').textContent=(state.stage+1)+' / 3';
  $('readout').textContent=message||stages[state.stage];
  $('fence').dataset.broken=String(state.broken);
  $('fence').textContent=state.broken?'Починить ограду':'Сломать ограду';
  $('pause').textContent=state.paused?'Дальше':'Пауза';
  $('zoom').textContent=state.overview?'К участку':'Вся карта';
  $('zoom').setAttribute('aria-pressed',String(state.overview));
  $('zones').setAttribute('aria-pressed',String(state.debug));
  $('person').setAttribute('aria-pressed',String(state.selected));
  $('badge').textContent=state.overview?'ДОЛИНА':'УЧАСТОК 01';
  $('note').textContent=state.debug?'Проверка 4 зон. Красным отмечено пересечение №1 и №4. Касание сначала выбирает жителя.':'Коснись участка, ограды или плотника. Это отдельная сцена без сохранений.';
  draw();
}
function stage(i){state.stage=i;update()}
function fence(){state.broken=!state.broken;update(state.broken?'В ограде пролом':'Ограда восстановлена')}
function selectPerson(){
  if(state.selected){state.selected=false;state.paused=wasPaused;update();return}
  wasPaused=state.paused;state.selected=true;state.paused=true;
  update('Савр · плотник · остановился');
}
let wasPaused=false;
function tap(x,y){
  const hit=pick(x,y,lastPerson);
  if(hit==='person')return selectPerson();
  if(hit==='fence')return fence();
  if(hit.startsWith('home')&&state.debug)return update('Выбрана зона №'+hit.slice(4));
  if(hit==='plot'||hit==='home1')return stage((state.stage+1)%3);
  if(state.selected)selectPerson();else update();
}
canvas.onclick=e=>tap(...geometry(e.clientX,e.clientY));
canvas.onkeydown=e=>{if([' ','Enter'].includes(e.key)){e.preventDefault();stage((state.stage+1)%3)}};
for(let i=0;i<3;i++)$('s'+i).onclick=()=>stage(i);
$('fence').onclick=fence;$('person').onclick=selectPerson;
$('pause').onclick=()=>{state.paused=!state.paused;state.selected=false;update(state.paused?'Прогулка на паузе':'Савр идёт по тропе')};
$('zoom').onclick=()=>{state.overview=!state.overview;update()};
$('zones').onclick=()=>{state.debug=!state.debug;update(state.debug?'Проверка касаний':'')};
let last=0;
function tick(now){
  if(!state.paused&&!document.hidden&&now-last>=50){
    state.time+=Math.min(100,now-last)/1000;last=now;draw()
  }else if(state.paused||document.hidden)last=now;
  requestAnimationFrame(tick)
}
function loadImage(img,src){
  return new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src=src})
}
Promise.all([loadImage(terrain,'terrain.webp'),loadImage(atlas,'atlas.webp')]).then(()=>{
  state.ready=true;update();requestAnimationFrame(tick)
}).catch(()=>{$('readout').textContent='Не удалось открыть рисунки'});
