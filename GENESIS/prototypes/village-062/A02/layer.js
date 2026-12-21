// Isolated A01 artwork. No timers, input handlers or writes to simulation data.
const parcelA02 = (() => {
  const sprites = new Image(), meadow = new Image();
  let ready = false, patch;
  function decode(img, url) {
    return new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = reject;
      img.src = url;
    });
  }
  Promise.all([decode(sprites, '@ATLAS@'), decode(meadow, '@TERRAIN@')]).then(() => {
    // Feather only a small part of A01 over the matching world coordinates.
    // Keep undiscovered regions, other plots, the forest and farms native.
    patch = document.createElement('canvas');
    patch.width = patch.height = 400;
    const c = patch.getContext('2d');
    c.drawImage(meadow, -360*2, -170*2, W*2, H*2);
    c.globalCompositeOperation = 'destination-in';
    const mask = c.createRadialGradient(200,200,85,200,200,199);
    mask.addColorStop(0,'#000'); mask.addColorStop(1,'#0000');
    c.fillStyle = mask; c.fillRect(0,0,400,400);
    ready = true;
    last = '';
    if (state) draw(state);
  }).catch(() => { canvas.dataset.a02 = 'fallback'; });

  function stage(s) {
    if (s.houses > 0) return s.house_levels[0] === 1 ? 'house' : 'native-floors';
    return s.frame58 || s.progress > 0 ? 'frame' : 'empty';
  }
  function land() {
    if (ready) g.drawImage(patch,360,170,200,200);
  }
  function plot(s) {
    const phase = stage(s);
    if (!ready) return;
    canvas.dataset.a02 = phase;
    if (phase === 'empty' || phase === 'native-floors') return;
    const [x,y] = homeSlots[0];
    shadow(x+5,y-4,52,14,.62);
    g.drawImage(sprites,phase==='house'?22:528,70,486,433,x-47,y-80,94,84);
  }
  function label(s) {
    if (!ready || s.houses) return s.done?'Дом':'Стройка';
    return stage(s)==='empty'?'Участок':('Каркас · '+s.progress+'/12');
  }
  // Damage is a count, not a location. Make section 8 the first indicator
  // once built, and shift the previous order to avoid showing damage twice.
  function damage(s,i) {
    const rank = ready && s.fence>8 && i<=8 ? (i===8?0:i+1) : i;
    return rank < s.damage;
  }
  function wall(s,i) {
    if (!ready || i!==8) return false;
    const broken=damage(s,i);
    shadow(489,350,67,6,.55);
    g.drawImage(sprites,broken?545:35,645,447,230,425,317,125,36);
    return true;
  }
  function worker(p,walking,s) {
    // Keep the native indicators for cargo, tools, age, elder and active work.
    if (!ready || p.id!==3 || p.id===s.elder || p.sex!=='m' || p.role!=='строитель' || p.age<18 || p.age>=65) return false;
    const stride=walking && s.running && Math.floor(animTime/165)%2;
    g.drawImage(sprites,stride?119:611,1030,277,435,-9,-22,18,29);
    return true;
  }
  return {get ready(){return ready},stage,land,plot,label,damage,wall,worker};
})();
