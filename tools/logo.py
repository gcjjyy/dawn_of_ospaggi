"""QuickBASIC 4.5 & Ospaggi VGA studio ident, drawn in native DOS pixels."""
from pathlib import Path
from random import Random
from math import cos, sin, radians, hypot, exp
from PIL import Image,ImageDraw,ImageFilter

def rgb(hexcode):
    return tuple(bytes.fromhex(hexcode))

def mix(c1,c2,t):
    return tuple(round(a+(b-a)*t) for a,b in zip(c1,c2))

def ramp(stops):
    stops=[(y,rgb(hexcode)) for y,hexcode in stops]
    def color(y):
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=y<=b:return mix(c1,c2,(y-a)/(b-a))
        if y<stops[0][0]:return stops[0][1]
        return stops[-1][1]
    return color

# Original tiny mixed-case lettering, including descenders for 'g'.
FONT={
    'Q':'0e 11 11 11 15 12 0d',
    'u':'00 00 11 11 11 11 0f',
    'i':'1 0 1 1 1 1 1',
    'c':'00 00 0f 10 10 10 0f',
    'k':'10 10 11 12 1c 12 11',
    'B':'1e 11 11 1e 11 11 1e',
    'A':'0e 11 11 1f 11 11 11',
    'S':'0f 10 10 0e 01 01 1e',
    'I':'7 2 2 2 2 2 7',
    'C':'0f 10 10 10 10 10 0f',
    '4':'02 06 0a 12 1f 02 02',
    '.':'0 0 0 0 0 1 1',
    '5':'1f 10 10 1e 01 01 1e',
    '&':'0c 12 14 08 15 12 0d',
    'O':'0e 11 11 11 11 11 0e',
    's':'00 00 0f 10 0e 01 1e',
    'p':'00 00 1e 11 11 11 1e 10 10',
    'a':'00 00 0e 01 0f 11 0f',
    'g':'00 00 0f 11 11 11 0f 01 0e',
    'P':'1e 11 11 1e 10 10 10',
    'o':'00 00 0e 11 11 11 0e',
    'w':'00 00 11 11 15 15 0a',
    'e':'00 00 0e 11 1f 10 0e',
    'r':'00 00 16 19 10 10 10',
    'd':'01 01 0f 11 11 11 0f',
    'b':'10 10 1e 11 11 11 1e',
    'y':'00 00 11 11 11 11 0f 01 0e',
    'x':'00 00 11 0a 04 0a 11',
}
LARGE={
    'Q': """
    ..######..
    .########.
    ###....###
    ##......##
    ##......##
    ##......##
    ##......##
    ##......##
    ##..##..##
    ##...##.##
    ##....####
    ###....##.
    .#########
    ..#####.##
    """,
    '&': """
    ...####...
    ..######..
    .##....##.
    .##....##.
    ..##..##..
    ...####...
    ...###....
    ..#####.##
    .##..#####
    ##....###.
    ##....##..
    ##...####.
    .#########
    ..####..##
    """
}
SIZE=(320,200)
def lettering(msg,scale,y):
    width=lambda s:3 if s==' ' else max(int(t,16).bit_length() for t in FONT[s].split())
    total=sum(width(s)+1 for s in msg)-1
    x=(320-total*scale)//2
    im=Image.new('L',SIZE)
    draw=ImageDraw.Draw(im)
    for s in msg:
        w=width(s)
        if scale==2 and s in LARGE:
            for j,row in enumerate(LARGE[s].split()):
                for i,c in enumerate(row):
                    if c=='#':draw.point((x+i+(13-j)//6,y+j),fill=255)
        elif s!=' ':
            strokes={(i,j) for j,t in enumerate(FONT[s].split()) for i in range(w)
                     if int(t,16)&(1<<(w-i-1))}
            for i,j in strokes:
                if scale==2:
                    for sign in (-1,1):
                        if ((i+sign,j+1) in strokes and (i,j+1) not in strokes and (i+sign,j) not in strokes):
                            for k in range(3):
                                u=x+i*2+(6-j)//3+k*sign
                                draw.rectangle((u,y+j*2+k,u+1,y+j*2+k+1),fill=255)
                for v in range(scale):
                    shift=(6-j)//3 if scale==2 else 0
                    u=x+i*scale+shift
                    row=y+j*scale+v
                    draw.line((u,row,u+scale-1,row),fill=255)
        x+=(w+1)*scale
    return im

def starfield():
    im=Image.new('RGB',SIZE)
    pix=im.load()
    rng=Random(1994)
    for y in range(200):
        for x in range(320):
            u=x-160;v=y-72
            sky=exp(-((u/117)**2+(v/54)**2))
            shine=exp(-((u/86)**2+(v/22)**2))
            c=(3*sky+5*shine,1+12*sky+57*shine,5+34*sky+93*shine)
            pix[x,y]=tuple(round(a+rng.random()*.8) for a in c)
    for _ in range(164):
        x,y=rng.randrange(320),rng.randrange(200)
        if 111<=y<=167 and 20<x<300:continue
        n=rng.random()**4
        pix[x,y]=mix(pix[x,y],(167,195,255),.12+n*.6)
    return im

def orbit(i,j):
    return [(round(160+(114+j)*cos(radians(a))+(8+j*.25)*sin(radians(a))),
             round(72-(29+j*.24)*cos(radians(a))+(19+j*.6)*sin(radians(a)))) for a in i]

BLADE=ramp([(0,'edfaff'),(10,'a3e9ff'),(20,'4198ec'),(25,'92ebff'),(26,'f0fcff'),
            (27,'0f367e'),(34,'2869c3'),(45,'45d9ff'),(54,'ddffff')])
GOLD=ramp([(0,'fffbea'),(10,'ffdb52'),(23,'f88120'),(26,'ffde7a'),
           (27,'af261b'),(38,'ff6b0d'),(48,'ffc848'),(54,'ffffae')])

def mark(letter):
    # Hand-cut 54 px chamfered face with a shared italic rake.
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    def path(ox,pts,ink=255):
        d.polygon([(ox+x+(54-y)//4,45+y) for x,y in pts],fill=ink)
    def ring(ox):
        path(ox,[(0,13),(13,0),(42,0),(54,12),(54,41),(41,54),(12,54),(0,42)])
        path(ox,[(14,17),(18,13),(36,13),(40,17),(40,37),(36,41),(18,41),(14,37)],0)
    if letter=='Q':
        ring(76)
        path(76,[(20,31),(37,31),(65,60),(47,60)])
    if letter=='B':
        path(127,[(0,0),(43,0),(53,10),(53,20),(47,26),(53,32),
                  (53,43),(42,54),(0,54),(0,43),(6,43),(6,12),(0,12)])
        path(127,[(20,12),(36,12),(39,15),(39,19),(36,21),(20,21)],0)
        path(127,[(20,33),(36,33),(39,36),(39,39),(36,42),(20,42)],0)
    if letter=='O':ring(177)
    return im

def finish(im,mask,gold=False):
    # Extrude the face, cut separate edge highlights and recesses.
    ink=rgb('431424' if gold else '111f4c')
    trim=rgb('ffc441' if gold else '8cdbff')
    shadow=rgb('b44719' if gold else '0b4cbc')
    chip=rgb('360f22' if gold else '081740')
    bright=rgb('ffffce' if gold else 'e7ffff')
    outline=mask.filter(ImageFilter.MaxFilter(5))
    im.paste(chip,(0,0,*SIZE),outline)
    for t in range(5,0,-1):
        im.paste(ink if t>3 else shadow,(0,t,320,200+t),mask)
    face=mask.filter(ImageFilter.MinFilter(3))
    mid=face.filter(ImageFilter.MinFilter(3))
    pix=im.load()
    m=mask.load(); f=face.load(); core=mid.load()
    for y in range(40,108):
        for x in range(65,255):
            if not m[x,y]:continue
            tone=(GOLD if gold else BLADE)(y-45)
            if not f[x,y]:
                if not m[x,y-1] or not m[x-1,y]:tone=bright
                elif not m[x+1,y] or not m[x,y+1]:tone=ink
                else:tone=trim
            elif not core[x,y]:
                if not f[x,y-1] or not f[x-1,y]:tone=trim
                elif not f[x+1,y] or not f[x,y+1]:tone=shadow
            else:
                if (x+2*y//3)%67<4:tone=mix(tone,bright,.25)
                elif (x+2*y//3)%67<10:tone=mix(tone,bright,.11)
            pix[x,y]=tone

def glint(im,x,y,r,color):
    pix=im.load()
    for u in range(-r,r+1):
        for v in range(-r,r+1):
            dist=hypot(u,v)
            if dist>r:continue
            v0=.64*exp(-6*(dist/r)**2)
            if u==0 or v==0:v0=max(v0,1-(dist/(r+1))**.85)
            if dist<1.4:v0=1
            pix[x+u,y+v]=mix(pix[x+u,y+v],color,v0)

def draw():
    im=starfield()
    d=ImageDraw.Draw(im)
    for j,c in [(-1,'1b438c'),(0,'528cff'),(1,'7adfff')]:
        d.line(orbit(range(181,360),j),fill=rgb(c))
    finish(im,mark('B'))
    finish(im,mark('Q'))
    finish(im,mark('O'),True)
    for j,c in [(3,'0d2860'),(2,'1860bf'),(1,'6ddaee'),(0,'ffffff'),(-1,'3dbdff')]:
        d.line(orbit(range(0,181),j),fill=rgb(c))
    for x,y in [(101,45),(180,45),(226,45),(256,62),(87,98)]:
        glint(im,x,y,8,(249,255,255))
    # Signature with cut-in descenders and tapered rules
    m=lettering('QuickBASIC 4.5 & Ospaggi',2,127)
    ink=ramp([(127,'ffffff'),(132,'e6f6ff'),(135,'bfdfff'),(144,'68aaff')])
    im.paste((15,44,94),(0,2,320,202),m)
    pix=im.load()
    for y in range(127,146):
        for x in range(320):
            if m.getpixel((x,y)):pix[x,y]=ink(y)
    sub=lettering('Powered by Codex',1,161)
    im.paste((135,189,232),(0,0,320,200),sub)
    for i in range(43):
        col=mix(rgb('07091c'),rgb('2c7ab8'),i/42)
        d.point((58+i,165),col)
        d.point((261-i,165),col)
    for x in [105,214]:
        d.polygon([(x-2,165),(x,163),(x+2,165),(x,167)],fill=rgb('77d9ff'))
    return im

def main():
    image=draw().quantize(240,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    palette=Path('build/common.pal').read_bytes()[:48]+bytes(image.getpalette()[:720])
    assert len(palette)==768
    dac=bytes(v>>2 for v in palette)
    pixels=bytes(16+i for i in image.tobytes())
    Path('dist/LOGO.VGA').write_bytes(dac+pixels)
    preview=Image.frombytes('P',SIZE,pixels)
    preview.putpalette(bytes(round(v*255/63) for v in dac))
    preview.resize((1280,800),Image.Resampling.NEAREST).save('build/logo.png')

if __name__=='__main__':
    main()
