"""Slice original contact sheets, keep separate native day/night frames."""
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
src=root.parent/'generated_images'
sheets=[
 ('exec-883d1510-ffd7-4529-81da-1297c51694df.png',['wolf_dodge','wolf_rise','wolf_broken']),
 ('exec-2465b06e-3e7e-4cc1-9530-23e9d2900f4b.png',['trace_small','trace_large','trace_chase']),
 ('exec-f115d75f-f881-45d8-b68d-26f0c8c5524d.png',['avren_part','savr_part','cold_hearth'])
]
for filename,keys in sheets:
 im=Image.open(src/filename).convert('RGB');w,h=im.size
 for row,key in enumerate(keys):
  for col,light in enumerate(('day','night')):
   x0,x1=round(w*col/2),round(w*(col+1)/2);y0,y1=round(h*row/3),round(h*(row+1)/3)
   panel=im.crop((x0+2,y0+2,x1-2,y1-2))
   pw,ph=panel.size
   if key.startswith('trace_'): # prints, not a redundant forest vista
    panel=panel.crop((0,round(ph*.27),pw,ph))
   elif key=='wolf_broken':
    panel=panel.crop((0,round(ph*.23),pw,ph))
   elif key=='cold_hearth': # ash ring only; omit the unrelated pack and potential empty shelter
    panel=panel.crop((round(pw*.025),round(ph*.53),round(pw*.67),ph))
   elif key=='wolf_dodge':
    panel=panel.crop((0,round(ph*.045),pw,round(ph*.92)))
   elif key=='wolf_rise':
    panel=panel.crop((0,round(ph*.06),pw,ph))
   panel.thumbnail((720,520),Image.Resampling.LANCZOS)
   p=root/'assets'/f'r384_{key}_{light}.webp'
   panel.save(p,'WEBP',quality=86,method=6)
   print(p.name,panel.size,p.stat().st_size)
