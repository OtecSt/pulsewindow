from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
for p in (R/'.local/screens').glob('*.png'):
 im=Image.open(p).convert('RGB');im=im.crop((16,160,im.width-16,im.height-16))
 if p.name=='04-alertmanager.png':
  im=im.crop((460,0,2340,1000))
 if int(p.name[:2])>=5:
  pixels=im.load();last=0
  for y in range(im.height):
   if any(min(pixels[x,y])>100 for x in range(40,im.width-40,2)):last=y
  im=im.crop((0,0,im.width,min(im.height,last+32)))
 im.save(R/'evidence/screenshots'/p.name)
