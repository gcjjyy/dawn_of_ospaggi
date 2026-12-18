"""Pack title and credit key art into VGA resources, build the tactical globe."""
from pathlib import Path
import math, random
from PIL import Image,ImageDraw
common=Path('build/common.pal').read_bytes()
Path('dist/COMMON.BIN').write_bytes(bytes(x//4 for x in common))
def save(path,pal,indices):
    assert len(pal)==768 and len(indices)==64000
    Path('dist/'+path+'.VGA').write_bytes(bytes(x//4 for x in pal)+indices)

for src in ['title','ending']:
    # Mode 13h requires 320x200, with the first sixteen inks reserved for UI.
    rgb=Image.open('art/'+src+'.png').convert('RGB').resize((320,200),Image.Resampling.LANCZOS)
    pic=rgb.quantize(240)
    save(src.upper(),common[:48]+bytes(pic.getpalette()[:720]),bytes(i+16 for i in pic.tobytes()))

rng=random.Random(50)
globe=Image.new('P',(320,200),1)
d=ImageDraw.Draw(globe)
for i in range(530):
    d.point((rng.randrange(320),rng.randrange(200)),rng.choice([13,14,13,13,9,15]))
for x in range(0,320,16):
    for y in range(0,200,16): d.point((x,y),25)
cx,cy,r=87,109,72
for w,c in [(5,24),(4,25),(2,27),(1,61)]:
    d.ellipse((cx-r-w,cy-r-w,cx+r+w,cy+r+w),fill=c)
for X in range(-r,r+1):
    for Y in range(-r,r+1):
        n=r*r-X*X-Y*Y
        if n<0:continue
        z=math.sqrt(n)
        a=math.atan2(X,z)
        b=math.asin(Y/r)
        h=sum(math.cos(a*u+b*v)*w for u,v,w in [(4,1,1),(3,5,.6),(6,-8,.6),(22,14,.35),(45,-31,.15)])
        land=h+rng.random()*.35>.44
        light=max(0,(z-X-Y)/r)
        ink=24+int(light*1.75)
        if land: ink=56+int(light*2.1)
        if land and rng.randrange(14)==0: ink=rng.choice([61,62,45])
        if min((a+.01)%.4,(b+.01)%.4)<.014: ink=59 if land else 27
        if z<12: ink=61
        d.point((cx+X,cy+Y),ink)
points=[(40,145),(73,116),(49,84),(101,77),(135,53),(155,26)]
for (x,y),(u,v) in zip(points,points[1:]):
    for j in range(0,32,3):
        d.point((x+(u-x)*j//32,y+(v-y)*j//32),4)
for x,y in points:
    d.ellipse((x-4,y-4,x+4,y+4),fill=9,outline=2)
    d.rectangle((x-1,y-1,x+1,y+1),4)
save('ROUTE',common+bytes(384),globe.tobytes())
