// Run with Node and @napi-rs/canvas from this directory. No network or game files.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const {createCanvas,Image:RawImage}=require('@napi-rs/canvas');
const html=fs.readFileSync(process.argv[2]||'index.html','utf8');
const js=html.match(/<script>([\s\S]*)<\/script>/)?.[1]||fs.readFileSync('scene.js','utf8');
const elements=Object.fromEntries([...html.matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],{dataset:{},setAttribute(k,v){this[k]=v}}]));
const canvas=elements.world=createCanvas(720,816);
let width=336, animate;
canvas.getBoundingClientRect=()=>({left:12,top:78,width,height:width*17/15});
class Img extends RawImage{
  set src(value){super.src=value.startsWith('data:')?Buffer.from(value.split(',')[1],'base64'):fs.readFileSync(value)}
}
const context=vm.createContext({Image:Img,matchMedia:()=>({matches:false}),document:{hidden:false,getElementById:id=>elements[id]},requestAnimationFrame:fn=>animate=fn});
const run=expr=>vm.runInContext(expr,context);
run(js);
function click(x,y){
 const [l,t,w,h]=run('cam()'),r=canvas.getBoundingClientRect();
 canvas.onclick({clientX:r.left+(x-l)*r.width/w,clientY:r.top+(y-t)*r.height/h});
}
async function check(){
 for(let i=0;i<100&&!animate;i++)await new Promise(r=>setTimeout(r,30));
 assert.ok(animate,'Image loading');
 const capture=name=>{if(process.env.SHOTS)fs.writeFileSync(process.env.SHOTS+'/'+name+'.png',canvas.toBuffer('image/png'))};
 assert.equal(run('state.ready'),true);
 animate(60);assert.ok(run('state.time')>0);
 elements.pause.onclick();const time=run('state.time');animate(240);assert.equal(run('state.time'),time);
 run('state.time=3;draw()');
 for(let i=0;i<3;i++){
  elements['s'+i].onclick();assert.equal(run('state.stage'),i);
  assert.equal(run('cam().join()'),'340,118,240,272');capture('stage'+i);
 }
 elements.fence.onclick();assert.equal(run('state.broken'),true);capture('broken');
 click(504,331);assert.equal(run('state.broken'),false);
 for(width of [336,388]){
  for(let overview of [false,true]){
   if(run('state.overview')!==overview)elements.zoom.onclick();
   run('state.time=5.5;draw()');
   if(overview)capture('valley');
   click(471,299);assert.equal(run('state.selected'),true);assert.equal(run('state.stage'),2);
   elements.person.onclick();assert.equal(run('state.selected'),false);
   click(452,269);assert.equal(run('state.stage'),0);
   click(460,273);assert.equal(run('state.stage'),1);
   click(463,263);assert.equal(run('state.stage'),2);
   elements.zones.onclick();click(468,220);assert.equal(elements.readout.textContent,'Выбрана зона №1');
   click(485,188);assert.equal(elements.readout.textContent,'Выбрана зона №4');
   click(471,299);assert.equal(run('state.selected'),true);
   elements.person.onclick();elements.zones.onclick();
   assert.equal(run('state.stage'),2);
  }
 }
 assert.equal(run('houseAt(456,215,4)'),3);
 assert.equal(run('houseAt(456,225,4)'),0);
 for(let i=0;i<4;i++)assert.equal(run('houseAt(...slots['+i+'],4)'),i);
 console.log('PASS • images, drawing, walk/pause, three stages, fence, two views, two widths, four slots, overlap and resident priority');
}
check().catch(e=>{console.error(e);process.exitCode=1});
