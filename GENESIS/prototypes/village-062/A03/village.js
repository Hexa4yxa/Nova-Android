// Single camera and hit geometry from 0.62. No input handlers or simulation writes.
const village03 = (() => {
  let ready=false;
  const atlas=new Image(), valley=new Image(), stream=new Image();
  function load(img,url){
    return new Promise((resolve,reject)=>{
      img.onload=resolve; img.onerror=reject; img.src=url;
    });
  }
  Promise.all([load(atlas,'@VILLAGE@'),load(valley,'@VALLEY@'),load(stream,'@RIVER@')]).then(()=>{
    ready=true; last='';
    if(state)draw(state);
  }).catch(()=>{canvas.dataset.a03='fallback'});
  let lastRiver;
  function border(river){
    // Fill letterboxing with scenery only. No new hit targets or zoom changes.
    if(lastRiver===river)return;
    lastRiver=river;
    const wrap=canvas.parentElement;
    if(wrap){
      const sky=document.createElement('canvas');
      sky.width=W;sky.height=H+440;
      const c=sky.getContext('2d');
      c.fillStyle='#122c24';c.fillRect(0,0,W,H+440);
      c.save();c.translate(0,220);c.scale(1,-1);
      c.drawImage(valley,0,0,valley.width,333,0,0,W,220);
      c.restore();
      const shade=c.createLinearGradient(0,0,0,220);
      shade.addColorStop(0,'#14352d');shade.addColorStop(.53,'#183833ad');shade.addColorStop(1,'#1425364d');
      c.fillStyle=shade;c.fillRect(0,0,W,220);
      const source=river?stream:valley;
      c.save();c.translate(0,900);c.transform(1,0,-.37,1,0,0);c.translate(0,220);c.scale(1,-1);
      c.drawImage(source,0,source.height-122,source.width,122,0,0,W,220);
      c.drawImage(source,source.width-3,source.height-122,3,122,W,0,85,220);
      c.restore();
      const low=c.createLinearGradient(0,900,0,1120);
      low.addColorStop(0,'#0b1c1c57');low.addColorStop(.4,'#0b1f1bdb');low.addColorStop(1,'#0b1f1b');
      c.fillStyle=low;c.fillRect(0,900,W,220);
      wrap.style.background='center center / 100% auto no-repeat url("'+sky.toDataURL('image/webp',.74)+'") #122c24';
    }
  }
  // 4x5 contact sheet. Last row reuses the two A02 buildings and wall twins.
  function tile(i,x,y,w,h){
    g.drawImage(atlas,i%4*200,Math.floor(i/4)*200,200,200,x-w/2,y-h,w,h);
  }
  function cast(x,y,w,h,alpha){
    g.save();g.translate(x,y);g.scale(w,h);
    const a=g.createRadialGradient(0,0,.12,0,0,1);
    a.addColorStop(0,rgb(19,25,11,alpha));a.addColorStop(1,'#101b0b00');
    oval(0,0,1,1,a);g.restore();
  }
  function structure(i,x,y,w,h){
    cast(x+4,y-6,w*.64,h*.15,.68);
    tile(i,x,y,w,h);
  }
  // All tracks use the same palette and stroke layers to blend at junctions.
  function tracks(){
    const lanes=[
      [23,[-15,285],[55,275,74,293,121,314],[191,343,183,258,238,266],
          [300,272,325,316,391,304],[435,295,489,322,503,269],
          [525,181,398,227,332,215],[179,204,70,174,83,299]],
      [14,[43,282],[2,237,4,159,106,116],[170,126,235,96,300,112],
          [345,125,416,96,472,99]],
      [11,[105,118],[97,94,70,85,76,66]],
      [11,[333,215],[296,201,271,196,245,211]],
      [10,[281,214],[313,236,267,254,245,266]]
    ];
    const rand=rng(8349);
    for(const [scale,ink] of [[1.55,'#5346241a'],[1.3,'#5a441f47'],[1.09,'#99903c'],[.93,'#bb8849'],[.8,'#e0af68'],[.59,'#ebc17c']]){
      g.strokeStyle=ink;
      for(const [w,origin,...bends] of lanes){
        g.lineWidth=w*scale;
        g.beginPath();g.moveTo(...origin);
        for(const bend of bends)g.bezierCurveTo(...bend);
        g.stroke();
      }
    }
    for(const [w,origin,...bends] of lanes){
      let [x,y]=origin;
      for(const [a,b,c,d,e,f] of bends){
        for(let i=0;i<235;i++){
          const t=rand(),u=1-t,dx=3*u*u*t,dy=3*u*t*t;
          const px=u**3*x+dx*a+dy*c+t**3*e,py=u**3*y+dx*b+dy*d+t**3*f;
          if(i%3===0){
            const u0=px+Math.cos(i)*w*.57,v0=py+Math.sin(i)*w*.56;
            oval(u0,v0,rand()*3.4+.3,rand()*1.8+.5,rand()<.5?'#b3b8537a':'#7a4c244a');
          }
          oval(px+(rand()-.5)*w,py+(rand()-.5)*w,rand()*2+.25,rand()*.72+.14,
               rand()>.54?'#ffedb252':'#71451d32');
        }
        x=e;y=f;
      }
    }
  }
  // Damage is an aggregate. Use one conventional indicator per lost point,
  // starting on the foreground wall and never charging damage to a gate.
  function perimeter(s){
    const count=Math.min(s.fence,16);
    let broken=0;
    const rank=[8,9,10,11,0,1,2,3,4,5,6,7,12,14,15,13].filter(i=>i<count&&!(i===13&&s.gate));
    const hits=new Set(rank.slice(0,s.damage));
    for(let i=0;i<count;i++){
      const [x,y]=fencePts[i],[xx,yy]=fencePts[i+1],hit=hits.has(i);
      if(hit)broken++;
      if(i===13&&s.gate){
        for(const v of [y,yy]){
          cast(x,v,16,5,.68);tile(18,x,v+2,21,35);
          path([[x-1,v-27],[x-1,v-47]],'#6c4021',2.4);
          path([[x,v-46],[x+16,v-41],[x,v-36]],'#b93e21');
        }
        if(s.gate_closed){
          for(let k=1;k<7;k++)tile(18,x,y-k*7+4,18,19);
          path([[x-3,y-11],[x-3,yy-9]],'#50301b',4);
        }
        continue;
      }
      if(y===yy){
        const h=y<200?25:33;
        cast((xx+x)/2+4,y+2,Math.abs(x-xx)*.58,6,.64);
        for(let n=0;n<2;n++){
          const cx=x+(xx-x)*(.25+n*.5);
          tile(hit&&n===0?19:18,cx,y+3,Math.abs(xx-x)*.5+5,h);
        }
      }else{
        // The same end post sampled from the front tile, receding along Y.
        const steps=Math.ceil(Math.abs(yy-y)/6),low=Math.min(y,yy);
        for(let j=1;j<=steps;j++){
          if(hit&&j>2&&j<6)continue;
          const v=low+(Math.abs(yy-y)*j/steps);
          g.drawImage(atlas,403,810,32,188,x-6,v-20,14,24);
        }
      }
    }
    return broken;
  }
  function stage(s){
    if(s.houses)return 'house';
    return s.frame58||s.progress>0?'frame':'empty';
  }
  function active(s,k){
    return s.projects.some(p=>p.tech_id===k && p.done && !p.archived);
  }
  function paint(s){
    const r=rng(45173), layers=[], homes=[];
    const add=(...args)=>layers.push(args);
    g.drawImage(valley,0,0,W,H);
    tracks();
    // Undiscovered regions show only the generic landscape.
    const river=!!s.regions.river?.found;
    border(river);
    if(river){
      g.save();
      for(let i=0;i<10;i++){
        g.globalAlpha=(i+1)/10;
        g.drawImage(stream,0,i*4,stream.width,4,0,340+i*4*340/stream.height,W,4*340/stream.height+.2);
      }
      g.globalAlpha=1;
      const h=340*40/stream.height;
      g.drawImage(stream,0,40,stream.width,stream.height-40,0,340+h,W,340-h);
      g.restore();
    }
    if(s.regions.mountain?.found)mountain(470,480);
    if(s.regions.ruins?.found)ruins(460,620);
    if(s.regions.wild?.found){
      const wild=rng(637);
      for(let j=0;j<16;j++){
        const x=23+j%4*31+wild()*9;
        tile(11,x,554+Math.floor(j/4)*31-x*.38,55,62);
      }
    }
    for(let j=0;j<30;j++){
      const x=21+j%6*26+r()*8,y=40+Math.floor(j/6)*22+r()*8,w=36+r()*16;
      if(j<s.trees)structure(11,x,y,w,Math.min(y-1,w*1.26));
      else{oval(x,y,5,3,'#6f441a');oval(x,y-2,4,2,'#edbc72')}
    }
    // Permanent places in NOVA62.places. No simulated crop age or yield.
    const water=active(s,'wheel_mill52');
    if(water){
      // Short mill race below the wheel. No second navigable river.
      for(const [w,h,c] of [[31,10,'#746744'],[29,9,'#488473'],[24,7,'#5caa9c']])
        oval(220,93,w,h,c,-.08);
      for(let i=0;i<8;i++){
        const t=i*.6;
        stone(207+Math.sin(t)*16,94+Math.cos(t)*8,.29+.14*Math.cos(i),'#96988a');
      }
      for(let i=0;i<5;i++)oval(212+i*5,95+i%3,3,.58,'#ceeee7b3');
      add(4,279,112,127,118);
    }else{
      // The ordinary mill has a timber shed, no waterwheel technology.
      add(10,279,109,110,104);
    }
    add(5,135,303,95,93);
    add(6,466,115,139,114);
    for(let j=0;j<Math.min(5,s.wood);j++)logPiece(355,105-j*6,.82);
    for(let j=0;j<Math.min(5,s.boards);j++){
      box(367,111-j*4,34,3.5,'#7b4c24');box(367,111-j*4,34,2,'#f2c78a');
    }
    const damaged=perimeter(s);
    for(let i=0;i<Math.min(4,s.houses);i++){
      const [x,y]=homeSlots[i],level=s.house_levels[i];
      const sprite=level===3?2:level===2?1:[16,0,3,0][i];
      const w=i===0?98:89;
      add(sprite,x,y+3,w,level===3?108:level===2?91:sprite===16?84:85);
      homes.push(level);
    }
    let frame=-1;
    if(s.houses<4&&(!s.done||s.expand)&&(s.frame58||s.progress>0)){
      frame=s.houses;
      const [x,y]=homeSlots[frame];add(17,x,y+3,91,78);
    }
    const built=[];
    for(const [key,done,t,x,y,w] of [
      ['school',s.school,7,289,326,66],
      ['storehouse',s.sites50.includes('storehouse'),8,203,193,68],
      ['yard',s.sites50.includes('yard'),9,387,203,58]
    ]){
      if(done){add(t,x,y,w,w);built.push(key)}
      else if(s.community_build?.kind===key&&s.community_build.progress>0)add(17,x,y,w,w*.8);
    }
    // The seed drill, watch and reinforcement do not create plots or walls.
    const barn=active(s,'store'),irrigated=active(s,'irrigation');
    if(barn)add(8,80,232,58,56);
    if(irrigated)path([[401,78],[478,106],[532,58]],'#68b1ae',3);
    layers.sort((a,b)=>a[2]-b[2]).forEach(args=>structure(...args));
    if(!water){

      path([[239,94],[274,94]],'#d7e3df',2.5);
      path([[235,91],[241,91],[241,96],[235,96],[235,91]],'#965025',2);
    }
    canvas.dataset.a02=stage(s);
    canvas.dataset.a02Fence=s.fence<=8?'absent':s.damage>0?'broken':'intact';
    canvas.dataset.a03=JSON.stringify({homes,frame,built,damaged,fence:s.fence,gate:s.gate,
      closed:s.gate&&s.gate_closed,water,barn,irrigated,river,trees:s.trees});
  }
  function personArt(p,walking,s){
    if(!ready||p.age<16||p.age>=65)return false;
    const id=p.sex==='f'?(p.role==='фермер'?14:13):(p.role==='лесоруб'?12:15);
    const bob=walking&&s.running?Math.sin(animTime/99+p.id)*1.4:0;
    g.save();
    g.translate(0,bob);
    // A small halo separates a silhouette from timber, foliage and the road.
    const a=g.createRadialGradient(0,-8,3,0,-8,23);
    a.addColorStop(0,'#fff4b3b3');a.addColorStop(1,'#fff0a300');
    oval(0,-8,21,22,a);
    g.shadowColor='#291d0ce6';g.shadowBlur=3;g.shadowOffsetY=1;
    tile(id,0,9,41,42);
    if(p.id===s.elder)oval(0,-31,3,2,'#f9d471');
    g.restore();return true;
  }
  return {get ready(){return ready},paint,personArt,active};
})();
