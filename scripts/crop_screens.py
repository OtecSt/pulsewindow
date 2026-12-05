from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
for p in (R/'.local/screens').glob('*.png'):
 im=Image.open(p).convert('RGB');im=im.crop((16,160,im.width-16,im.height-16))
 if p.name=='04-alertmanager.png':
  im=im.crop((460,490,2340,960))
 if int(p.name[:2])>=5:
  pixels=im.load();last=0
  for y in range(im.height):
   if any(min(pixels[x,y])>100 for x in range(40,im.width-40,2)):last=y
  im=im.crop((0,0,im.width,min(im.height,last+32)))
 # If the viewport ends halfway through a log line, keep the complete excerpt only.
  ys=[];px=im.load()
  for y in range(im.height):
   if any(min(px[x,y])>120 for x in range(50,im.width-50,2)):ys.append(y)
  runs=[]
  for y in ys:
   if not runs or y>runs[-1][1]+1:runs.append([y,y])
   else:runs[-1][1]=y
  if runs and runs[-1][1]>=im.height-4 and runs[-1][1]-runs[-1][0]<25:
   im=im.crop((0,0,im.width,runs[-1][0]-8))
 im.save(R/'evidence/screenshots'/p.name)
