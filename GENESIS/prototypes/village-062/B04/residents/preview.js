// Only the B03 test scene uses these four costumes. Leave the A03 trader intact.
const portraits = Object.fromEntries(['lumberjack','farmer','builder','child']
  .map(key => [key, new Image()]));
function previewPerson(p, walking, s) {
  if (!ready || p.age >= 65) return false;
  const child = p.age < 16;
  const key = child ? 'child' : ({'лесоруб':'lumberjack','фермер':'farmer','строитель':'builder'})[p.role];
  const sprite = portraits[key];
  if (!sprite) return false;
  // person() has already applied the age multiplier. At age ten we want
  // about 20 CSS pixels, compared to 30 for adults on a 360px display.
  const height = child ? 45 : 54;
  const width = height * sprite.naturalWidth / sprite.naturalHeight;
  const foot = 10 + (walking && s.running ? Math.sin(animTime/99+p.id)*1.4 : 0);
  g.save();
  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = 'high';
  const cy = foot - height/2;
  const halo = g.createRadialGradient(0,cy,4,0,cy,height*.62);
  halo.addColorStop(0,'#fff4bded');
  halo.addColorStop(.57,'#fff2b984');
  halo.addColorStop(1,'#fff7be00');
  oval(0,cy,height*.58,height*.63,halo);
  g.shadowColor = '#211407ff';
  g.shadowBlur = 3.5;
  g.shadowOffsetY = 1.5;
  g.drawImage(sprite,-width/2,foot-height,width,height);
  if (p.id === s.elder) oval(0,foot-height-3,3,2,'#f9d471');
  g.restore();
  return true;
}
