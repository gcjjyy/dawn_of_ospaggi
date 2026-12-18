"""Paint and compile the six vertical landscapes. No art files are required.

Each map is a ring of 384 scanlines. The material near a join is periodic and
shared by all three sections so changing rings never causes a visible jump.
A single quantization pass for each world keeps its 128 VGA colors stable.
"""
from pathlib import Path
from math import cos, sin, pi, sqrt
from random import Random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 320, 384
Y, X = np.indices((H, W))
T = Y * (2 * pi / H)
rnd = Random()
r = rnd.randint
pick = rnd.choice


def ramp(s):
    return [tuple(bytes.fromhex(c)) for c in s.split()]


def field(w, h=None):
    """Random scalar field with vertical period H. The cell size is w by h."""
    if not h:
        h = w
    n, m = round(W / w) + 1, max(2, round(H / h))
    arr = np.random.default_rng(rnd.getrandbits(32)).uniform(-1, 1, (m, n))
    u, v = X*((n-1)/W), Y*(m/H)
    i, j = u.astype(int), v.astype(int)
    u, v = u-i, v-j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    k = (j+1) % m
    return (1-v)*((1-u)*arr[j,i]+u*arr[j,i+1]) + v*((1-u)*arr[k,i]+u*arr[k,i+1])


def colors(p, f):
    return np.array(p, dtype=np.uint8)[np.clip(np.floor(f).astype(int), 0, len(p)-1)]


def canvas(arr):
    global scene, pen
    scene = Image.fromarray(arr.astype(np.uint8))
    pen = ImageDraw.Draw(scene)


def rect(x, y, w, h, c):
    if w>0 and h>0:
        pen.rectangle((x, y, x+w-1, y+h-1), c)


def dot(x, y, c):
    pen.point((x,y), c)


def line(x, y, x1, y1, c, w=1):
    pen.line((x,y,x1,y1), c, w)


def poly(pts, c, outline=None):
    pen.polygon(pts, c, outline)


def oval(x, y, a, b, c, outline=None):
    pen.ellipse((x-a,y-b,x+a,y+b), c, outline)


def ring(x, y, radius, c, w=1, first=0, last=360):
    pen.arc((x-radius,y-radius,x+radius,y+radius),first,last,c,w)


# Material scales run from deep shade to the brightest edge.
steel = ramp('13182b 202b40 344361 495e79 647c8f 8faab0 c7c7ae')
copper = ramp('311d30 55283a 82343a 9d4c39 bb673f d49152 eebe75')
brass = ramp('2b1a2d 482439 77383c 9d563d c48046 e9ae64 f7d88c')


def bevel(x,y,w,h,p,z=3):
    rect(x,y,w,h,p[z])
    rect(x,y,w,1,p[z+2])
    rect(x,y,1,h,p[z+1])
    rect(x+w-1,y,1,h,p[z-1])
    rect(x,y+h-1,w,1,p[z-2])


def hull(x,y,w,h,p=steel,z=3,d=4):
    rect(x+2,y+2,w+1,h+d,p[0])
    rect(x,y+h,w,d,p[z-2])
    rect(x,y+h,1,d,p[z])
    if d>=4:
        rect(x+2,y+h,2,d,p[z-1])
        for i in range(9,w-4,13):
            rect(x+i,y+h,2,d,p[0])
            rect(x+i+2,y+h,1,d,p[z-1])
    bevel(x,y,w,h,p,z)
    if w>21 and h>16:
        for u in (x+2,x+w-4):
            for v in (y+2,y+h-4):
                rect(u,v,2,2,p[z-2])
                dot(u,v,p[z+1])


def vents(x,y,w,h,p=steel):
    rect(x-1,y-1,w+2,h+2,p[4])
    rect(x,y,w,h,p[0])
    for i in range(1,h,2):
        rect(x+1,y+i,w-1,1,p[2])


def tank(x,y,a,p=steel):
    """Cylindrical tank seen at an oblique angle."""
    b = (a*2)//3
    oval(x+3,y+a+3,a+2,b,p[0])
    oval(x,y+a,a,b,p[0])
    for i in range(-a,a+1):
        col = int((1-i/a)*1.6+1.8)
        extent = int(b*sqrt(1-(i/a)**2))
        rect(x+i,y+extent,1,a,p[col])
    for offset in (a//3, a-2):
        pen.arc((x-a,y-b+offset,x+a,y+b+offset),0,180,p[2])
    oval(x,y,a,b,p[4],p[1])
    oval(x,y-1,a,b,p[4],p[6])
    oval(x,y,a-2,b-2,p[3],p[2])
    pen.arc((x-a+3,y-b+3,x+a-3,y+b-3),180,300,p[4])
    oval(x-1,y-1,2,2,p[2])
    oval(x-2,y-2,2,1,p[5])
    if a>=11:
        rect(x+5,y,3,a+b,p[1])
        for dy in range(0,a+b,3):
            rect(x+5,y+dy,3,1,p[4])


def road(y, p=steel, lights=None, slope=0):
    for x in range(-16,W+10):
        j = y + round(x * slope)
        rect(x+9,j+10,1,27,p[0])
        rect(x,j,1,28,p[0])
        rect(x,j,1,25,p[1])
        for dy in (0,3,21,24):
            dot(x,j+dy,p[3])
        if x%12<5:
            dot(x,j+12,p[4])
        if x%27<6:
            rect(x,j,1,2,p[2])
            rect(x,j+23,1,2,p[2])
            dot(x,j,p[5])
            dot(x,j+23,p[5])
        if lights and (x%64 in [1,2,3,22,23,24]):
            dot(x,j+1,lights[0])
            dot(x,j+23,lights[1])
    for i in range(12):
        x = r(-10,W)
        lane = r(0,1)
        j = y+round((x+3)*slope)+6+lane*9
        rect(x+1,j+1,7,4,p[0])
        bevel(x,j,7,4,pick([p,copper]),r(2,3))
        rect(x+2,j+1,2,2,p[1])
        if lights:
            line(x+lane*7,j,x+lane*7,j+2,lights[1-lane])


# 01. First light at the atolls
sea = ramp('102345 112d54 153662 1b436f 245380 32668e 437d9c 70a2ad 9dc1bb')
sun = ramp('2c466b 484c6d 635571 805e73 a56977 c67d72 e49574 f6b784 ffe0a0')
lagoon = ramp('154761 155672 186982 1c8594 339da4 61b1aa 88c1b9 bdd6bd')
palm = ramp('102a38 174040 235747 3e7247 668d4c a4a85a c9b768')


def skiff(x,y):
    for sign in (-1,1):
        for i in range(36):
            line(x+sign*(2+i//3),y+4+i,x+sign*(r(2,5)+i//3),y+4+i,sea[r(4,7)])
    poly([(x,y-10),(x+4,y),(x+3,y+8),(x-3,y+8),(x-4,y)],steel[5],steel[0])
    rect(x-2,y-2,5,8,copper[3])
    bevel(x-2,y-3,5,5,steel)
    rect(x-1,y-5,3,2,steel[1])


def lighthouse(x,y):
    oval(x+4,y+4,12,5,palm[0])
    oval(x,y,9,4,steel[2],steel[0])
    for i in range(24):
        p = copper if i//6%2 else steel
        w = 7-i//8
        rect(x-w,y-i,w*2+1,1,p[1])
        rect(x-w+1,y-i,w*2-4,1,p[4])
        dot(x-w+3,y-i,p[6])
    hull(x-7,y-27,15,3,d=1)
    rect(x-4,y-35,9,8,steel[0])
    rect(x-3,y-34,7,6,brass[6])
    line(x,y-36,x,y-28,steel[0])
    poly([(x-6,y-35),(x,y-41),(x+6,y-35)],copper[4],copper[1])
    rect(x,y-43,1,3,steel[0])


def dock(x,y,w,h):
    hull(x,y,w,h,steel,3,7)
    for i in range(y+2, y+h-2, 12):
        rect(x+2,i,w-4,1,steel[2])
        for j in range(x+4,x+w-4,16):
            rect(j,i,1,12,steel[2])
    for j in range(x+5,x+w-7,17):
        rect(j,y+1,8,2,brass[4])
        rect(j,y+h-3,8,2,brass[4])
    for i in range(y+3,y+h-7,13):
        for j in (x,x+w-3):
            hull(j,i,3,6,d=1)


def freight(x,y,n,m):
    for i in range(n):
        for j in range(m):
            p = pick([steel, copper, copper, brass, palm])
            a, b = x+i*21, y+j*10
            hull(a,b,18,7,p,3,2)
            for k in range(2,16,3):
                rect(a+k,b+1,1,5,p[2])


def crane(x,y,d):
    hull(x-7,y-4,16,8,copper)
    for j in (-5,5):
        rect(x+j-1,y-26,4,23,copper[1])
        line(x+j,y-25,x+j,y-5,copper[4])
    for j in range(3):
        line(x-5,y-j*7-5,x+5,y-j*7-12,copper[4])
    line(x,y-25,x,y-43,copper[1],2)
    for j in (-17,42):
        line(x,y-43,x+j*d,y-29,steel[1])
    b = x+42*d
    line(b,y-28,b,y-10,steel[0])
    rect(b-1,y-12,3,3,brass[3])
    for i in range(62):
        u = x+(i-18)*d
        rect(u,y-30,1,4,copper[3 if i%5 else 2])
        dot(u,y-30,copper[6])
    hull(x-8,y-31,15,7,copper)
    rect(x-5,y-30,8,2,steel[1])


def ocean(section):
    swells = field(24,7) + .36*field(12,2) + .28*field(6,1)
    sea_rgb = colors(sea, 3.4+1.85*swells+.6*field(120,54))
    lane = np.abs(X-139-25*np.sin(T)-8*swells)
    reflection = 4 - lane/14 + 1.45*field(16,3)+1.7*field(15,1)+swells
    warm = colors(sun, reflection)
    out = np.where((reflection>=0)[:,:,None],warm,sea_rgb)
    out = np.where((reflection>5.9)[:,:,None], colors(sun,reflection+1.7),out)
    # A string of reef shelves, sand bars and eroded, forested hills.
    shores = [
        [(12,237,80,118),(79,280,24,31),(307,98,89,63),(231,133,27,18),(258,299,23,30)],
        [(5,132,98,96),(33,276,53,68),(319,258,74,80)],
        [(0,187,57,132),(338,185,96,122),(246,72,43,27)]
    ][section]
    surf = field(31)+.6*field(10)+.33*field(4)+.18*field(2)
    land = np.maximum.reduce([(1-np.hypot((X-x)/w,(Y-y)/h))*min(w,h)
                              for x,y,w,h in shores]) + 6*surf
    land = np.minimum(land,np.minimum(Y,H-Y)-16)
    for band,arr in [
        (-10, colors(lagoon,2+(land+10)*.33+swells)),
        (-2, colors(lagoon,6+swells)),
        (0, colors(brass,4.7+.9*swells)),
        (4, colors(brass,5.4+surf)),
        (7, colors(palm,1.9+surf))]:
        out[land>=band] = arr[land>=band]
    canvas(out)
    for y in range(20,H-14,2):
        for x in range(0,W,3):
            if land[y,x] < 8 or r(0,3): continue
            a = r(3,9)
            oval(x+2,y+1,a,a//2,palm[0])
            oval(x,y-2,a,a//2,palm[1])
            for i in range(5):
                f = r(2,4)
                oval(x+r(-a+2,a-2),y-r(3,6),2,2,palm[f])
    for i in range(130):
        x,y = r(0,W-1),r(25,H-15)
        if land[y,x]<6: continue
        h = r(6,15)
        line(x+1,y,x,y-h,palm[0],2)
        for j in range(-6,7,3):
            line(x,y-h,x+j,y-h+r(2,5),palm[0],2)
            line(x,y-h-2,x+j,y-h-r(-3,4),palm[r(3,6)])
    if section==0:
        lighthouse(67,242)
        skiff(172,285)
        skiff(189,251)
    elif section==1:
        dock(-10,62,121,162)
        dock(97,90,59,19)
        dock(78,194,91,22)
        dock(249,173,80,142)
        dock(203,262,63,19)
        for x,y in [(8,72),(8,151),(259,182),(259,262)]:
            freight(x,y,4,4)
        for x in (14,48,82):
            tank(x,126,13)
        crane(100,120,1)
        crane(97,201,1)
        crane(261,242,-1)
        skiff(192,106)
    else:
        dock(227,43,99,286)
        rect(241,50,62,271,steel[1])
        for a in range(55,310,13):
            rect(241,a,62,1,steel[0])
            for b in range(254,296,13):
                rect(b,a,1,13,steel[0])
        rect(265,105,13,160,steel[1])
        for a in (244,298):
            rect(a,60,2,247,steel[4])
        for i in range(54,311,18):
            for a in (239,302):
                rect(a,i,3,4,brass[4])
                rect(a,i,3,1,brass[6])
        for i in range(63,312,17):
            rect(271,i,2,7,steel[4])
        for x in (253,261,281,289):
            for y in (61,279):
                rect(x,y,4,27,steel[4])
        for i in (114,124,219,229):
            for a in (250,282):
                rect(a,i,12,4,steel[4])
        for a in (257,279):
            # Landing chevrons.
            for b in range(149,189,11):
                line(a,b+4,a+4,b,steel[3],2)
                line(a+4,b,a+8,b+4,steel[3],2)
        for k in range(6):
            hull(-9,55+45*k,59,37)
            tank(16,65+45*k,14)
        dock(-4,196,113,18)
        crane(64,204,1)
        skiff(122,87)
        skiff(92,125)
        skiff(152,125)


# 02. The flooded valley
leaf = ramp('0a1e29 103332 154236 1d5535 306d3f 538849 7ca354 b7bc6a')
jade = ramp('0b1925 202d32 384241 535e4f 767e60 9c9e75 c7bb86')
river = ramp('0e2e3e 0d4048 155353 1e665e 337970 529287 80b7a1 c3d7ae')


def temple(x,y,size):
    for i in range(size):
        a = 23+13*(size-i-1)
        b = a*4//5
        hull(x-a,y-b-i*2,2*a,2*b,jade,3,7)
        for j in range(-a+1,a-6,8):
            bevel(x+j,y+b-i*2-1,7,6,jade,2)
            rect(x+j,y-b-i*2+1,7,4,jade[4])
            dot(x+j+1,y-b-i*2+2,jade[2])
        for j in range(-b+2,b-5,8):
            for k in (x-a+1,x+a-7):
                bevel(k,y+j-i*2,6,7,jade,r(2,3))
    for i in range(17,21+(size-1)*12,3):
        rect(x-11,y+i-2,22,3,jade[1])
        rect(x-11,y+i-1,22,1,jade[4])
        for j in (-15,11):
            bevel(x+j,y+i-2,4,4,jade,3)
    hull(x-17,y-19,34,32,jade,3,5)
    # Terraced shrine with a golden, square spiral sun emblem.
    rect(x-13,y-16,26,25,jade[1])
    for w in range(12,0,-4):
        bevel(x-w,y-4-w,2*w,2*w,brass,3)
        rect(x-w+2,y-2-w,2*w-4,2*w-4,jade[1])
    rect(x-5,y+7,10,12,jade[0])
    bevel(x-8,y+4,16,5,brass,3)
    for i in (-1,1):
        for j in (-1,1):
            statue(x+(15+size*7)*i,y+(10+size*6)*j)


def statue(x,y):
    hull(x-12,y-5,25,14,jade)
    hull(x-9,y-14,19,20,jade,2)
    bevel(x-5,y-6,11,12,jade)
    rect(x-3,y,7,4,jade[0])
    for dx in (-7,2):
        rect(x+dx,y-9,6,5,jade[0])
        rect(x+dx+1,y-7,4,1,brass[5])
        bevel(x+dx+(8 if dx>0 else -4),y-11,3,11,jade)
    bevel(x-1,y-10,3,8,jade)
    hull(x-11,y-19,23,7,jade,3,2)
    bevel(x-7,y-23,15,5,jade)
    bevel(x-3,y-18,7,7,brass)


def vines(x,y,w):
    for j in range(x,x+w):
        if r(0,3): continue
        for k in range(y,y+r(5,37),2):
            rect(j,k,1,3,leaf[1])
            rect(j-r(0,2),k,3,1,leaf[r(2,5)])


def canopy(x,y,a):
    oval(x+1,y+4,a+1,a-1,leaf[0])
    oval(x,y,a,a-2,leaf[1])
    for i in range(19):
        q = i*2.4
        t = a*(1-i/22)
        u = round(x+t*cos(q))
        v = round(y-3+t*sin(q)*.8)
        b = r(3,5)
        shade = max(0,min(4,2+int(((x-u)+(y-v))/7)))
        oval(u+1,v+1,b,b-1,leaf[1])
        oval(u,v,b,b-1,leaf[shade+1])
        rect(u-2,v-2,3,2,leaf[shade+2])
        dot(u+1,v-2,leaf[shade+3])


def jungle(section):
    shift = [0,30,-26][section]
    path = X-157-42*np.sin(T)-20*np.sin(2*T) - shift*np.maximum(0,1-np.cos(T)-.15)
    border = np.abs(path) - (62+21*np.cos(T)) + field(24)*14+field(5)*3
    turbulence = field(34,10)+.7*field(10,5)+.5*field(4,2)
    water = 2.6 + .56*turbulence + field(4,43) + .4*field(3)
    stone = 2.3+field(7,29)*1.2+field(3,21)+.5*turbulence
    foam = (np.abs(border)<3)
    water[foam] += 2.6
    arr = np.where((border>=0)[:,:,None],colors(jade,stone),colors(river,water))
    arr[border>22] = leaf[1]
    canvas(arr)
    # The same treetops straddle both ends of the scrolling ring.
    for i in range(-32,H+32,16):
        for j in range(0,334,14):
            rnd.seed(1900+(i%H)*54+j)
            x,y = j+r(-4,4),i+r(-3,3)
            dist = border[y%H, min(W-1,max(0,x))]
            if dist>18:
                canopy(x,y,r(11,17))
            elif dist>-7:
                oval(x,y,4,3,jade[1])
                oval(x-1,y-1,3,2,jade[3])
                rect(x-3,y-3,3,1,jade[5])
            elif r(0,2)==0:
                rect(x,y,1,r(2,7),river[r(3,5)])
    if section==0:
        for x,y in [(35,94),(124,110),(80,270),(214,286),(246,163)]:
            statue(x,y)
            vines(x-10,y-18,7)
        temple(256,81,2)
    elif section==1:
        for y in (142,205):
            for x in range(-1,W,16):
                if 150<x<200 and y==142: continue
                hull(x,y,16,30,jade,r(2,3),8)
                for j in range(y+1,y+27,8):
                    bevel(x+1,j,14,7,jade,r(2,3))
                    rect(x+r(3,6),j+2,r(3,5),1,jade[r(2,4)])
                if r(0,2)==0:
                    vines(x,y-3,9)
                for j in (y-3,y+28):
                    bevel(x,j,16,5,jade,3)
            for x in (50,125,226,293):
                statue(x,y+3)
            vines(0,y+32,138)
            vines(212,y+32,108)
        # White water pours across the edge of an ancient weir.
        for x in range(84,186):
            y = 241 + int(2*sin(x/12))
            rect(x,y,1,r(34,43),river[r(2,5)])
            rect(x,y,1,r(10,30),river[r(4,7)])
            oval(x,y+r(35,46),r(3,7),r(2,4),river[r(4,7)])
    else:
        temple(212,195,6)
        temple(66,129,2)
        for x,y in [(312,63),(135,270),(248,312),(18,291)]:
            statue(x,y)
        for x in (133,250): vines(x,213,33)
        for x,y in [(132,245),(251,68),(287,278),(280,144),(158,237)]:
            canopy(x,y,13)


# 03. Copper basin
sand = ramp('7d3835 8c4036 9b4c39 a7553b b25e40 c26f4b d68357 e49660')
rock = ramp('351c31 4f2433 682e33 813935 984336 a5523a b66647 ce8156')
iron = ramp('24182b 39273a 543945 695159 846261 a7867a c8b097')


def pipe(x,y,length,vertical=False,p=iron):
    def strip(u,v,w,h,col):
        if vertical:
            rect(x+v,y+u,h,w,col)
        else:
            rect(x+u,y+v,w,h,col)
    strip(4,3,length,11,p[0])
    for i,col in enumerate([0,3,5,4,3,2,1,1,0]):
        strip(0,i,length,1,p[col])
    for j in range(1,length-2,21):
        strip(j,-1,4,11,p[1])
        strip(j,-1,1,10,p[4])
        strip(j+1,0,2,3,p[3])


def caution(x,y,w):
    rect(x,y,w,6,iron[0])
    for k in range(0,w-6,6):
        line(x+k,y+5,x+k+4,y+1,brass[4],2)
        dot(x+k+3,y+1,brass[5])


def refinery(x,y):
    hull(x,y,81,88,iron,2)
    for i in (0,1):
        hull(x+3+45*i,y+18,28,63,iron,3)
        vents(x+7+45*i,y+22,19,24,iron)
        tank(x+16+45*i,y+60,12,iron)
    for u in (x+5,x+51):
        caution(u,y+73,25)
    for j in range(3):
        pipe(x+31+6*j,y,84,True,copper if j==2 else steel)
    hull(x+4,y,71,18,copper,3,3)
    for j in range(3):
        vents(x+8+22*j,y+5,18,8,iron)
    for i in (0,1):
        x1,y1=x+7+i*62,y+16
        for j in range(30):
            p = copper if j//6%2 else steel
            rect(x1,y1-j,8,1,p[1])
            rect(x1+1,y1-j,4,1,p[4])
            dot(x1+2,y1-j,p[5])
        oval(x1+4,y1-30,4,2,iron[0],iron[5])


def desert(section):
    s = field(36,12)+.44*field(12,5)+.18*field(4,2)
    dune = np.sin(15*T+X/19 + field(64)*2.1) + .84*s
    arr = colors(sand,3.5 + 1.05*dune+.35*field(2))
    bend = 25*np.sin(T)+43*np.sin(T*2)
    outcrop = np.abs(X-153-bend) -104 + field(28)*23 + field(10)*9 + field(4)*3
    face = 1.8+field(8,36)+field(3,15)
    for i in range(26,-1,-1):
        occupied = np.roll(outcrop,i,axis=0)>0
        c = colors(rock,face + (26-i)/17 + .3*(i%5==1))
        if i==0:
            c = colors(rock,5 + .75*dune)
            c[(outcrop>0)&(outcrop<2.8)] = rock[7]
        arr[occupied] = c[occupied]
    canvas(arr)
    for _ in range(1100):
        x,y = r(0,W-1),r(3,H-4)
        if outcrop[y,x]>=0: continue
        a = 2 if r(0,10)==0 else 1
        rect(x,y,a+1,a,rock[4])
        rect(x,y-1,a,1,sand[6])
    if section==0:
        pipe(-12,272,348)
        pipe(-12,283,348)
        for x in (22,212):
            pipe(x+16,141,143,True)
            hull(x,258,45,41,copper)
            tank(x+19,270,13)
        refinery(0,70)
        refinery(212,113)
        road(222,iron,None,-.32)
    elif section==1:
        for i in range(9):
            x = 27+i*32
            hull(x,99,32,177,iron,2)
            for j in range(101,270,16):
                rect(x+1,j,29,2,iron[1])
                dot(x+3,j,iron[4])
        for y in (176,192,208):
            pipe(-2,y,340,False,steel)
        for x in (12,223):
            for y in (52,223):
                refinery(x,y)
        for i in range(3):
            for j in range(2):
                tank(121+i*35,102+j*32,15,steel)
        hull(95,236,124,23,iron,2)
        caution(103,245,108)
        for x in range(0,W+7,37):
            hull(x,264,36,41,iron,3,10)
            vents(x+6,274,22,21,iron)
        road(305,iron,None,-.04)
    else:
        hull(-8,120,333,111,iron,2)
        for x in range(-29,338,52):
            hull(x,124,49,97,iron,3,7)
            for y in (128,194):
                vents(x+5,y,38,21,iron)
            for i in range(5):
                bevel(x+5+i*8,153,6,36,iron,2)
            for j in (149,184): caution(x+3,j,43)
        for x in (12,220):
            for y in (57,210):
                hull(x,y,84,80,iron,3,13)
                for a in (9,60):
                    for b in (9,62):
                        bevel(x+a,y+b,13,9,copper,3)
                for i in range(4):
                    ring(x+42,y+40,35-i*4,iron[1],4)
                    ring(x+42,y+40,35-i*4,iron[4],2,177,345)
                for a in range(0,360,30):
                    ring(x+42,y+40,32,iron[0],8,a,a+6)
                    ring(x+42,y+40,30,brass[4],3,a,a+6)
                oval(x+42,y+40,20,20,iron[0])
                oval(x+42,y+40,13,13,steel[2],steel[5])
                oval(x+40,y+38,10,10,steel[3])
                oval(x+38,y+35,7,6,copper[3])
                oval(x+36,y+33,4,3,copper[4])
        for x in (100,199): pipe(x,56,251,True)
        for y in (53,238):
            hull(113,y,84,48,copper)
            for x in range(119,185,24):
                vents(x,y+8,20,30,iron)
            caution(122,y+39,66)
        for x in (99,183):
            for y in (97,259):
                hull(x,y,27,27,iron,2)
                tank(x+11,y+8,9,steel)


# 04. The midnight metropolis
midnight = ramp('090c22 0f1431 161e48 253265 344b7c 5675a0 80a6c4')
orchid = ramp('0e0c26 191437 291b4e 3c295f 553574 784d92 ac6eac')
aqua = ramp('0b1432 0f2040 13315c 134b7c 116da0 279ac4 54d7e4')
peony = ramp('110d29 281331 462143 662057 972764 cd3978 e980a2')


def neon(x,y,w,h,p):
    rect(x-1,y-1,w+2,h+2,p[3])
    rect(x,y,w,h,p[5])
    rect(x,y,w,1,p[6])


def roof(x,y,w,h,depth,p,glow):
    # The three exposed faces pick up a different color from the city.
    rect(x+6,y+depth,w+3,h+8,midnight[0])
    rect(x,y+h,w,depth,p[0])
    rect(x+w-7,y+h,6,depth,p[1])
    for i in range(x+3,x+w-8,5):
        for j in range(y+h+3,y+h+depth-2,5):
            if r(0,4):
                rect(i,j,3,2,glow[r(2,5)])
                if r(1,6)==1:
                    rect(i,j,3,1,brass[4])
    bevel(x,y,w,h,p,2)
    bevel(x+2,y+2,w-4,h-4,p,2)
    if w>16 and h>14:
        a, b = x+5, y+5
        vents(a,b,w//3,h//2,p)
        if w>33:
            hull(a+w//3+4,b,w//3,h//2,p,2,2)
            for j in range(2):
                line(a+w//3+7+j*3,b+3,a+w//3+7+j*3,b+h//3,p[1])
        if r(0,2)==1:
            rect(a,b-10,2,12,p[0])
            rect(a,b-10,1,7,p[5])
            dot(a,b-10,peony[6])
    if w>60:
        # Rooftop helipads.
        u,v = x+w*2//3,y+h//2
        oval(u,v,18,16,p[1],glow[5])
        for j in (-6,5): rect(u+j,v-8,3,17,glow[4])
        rect(u-4,v-1,10,3,glow[4])
        for a in range(0,360,90):
            t=a*pi/180
            neon(u+int(22*cos(t)),v+int(19*sin(t)),2,2,glow)
        neon(x+5,y+h-9,w-12,2,glow)
    if r(0,2):
        neon(x,y+h-1,w,1,glow)
    elif depth>16:
        neon(x+w-5,y+h+1,2,depth-2,glow)


def mast(x,y):
    # Skyport disk with radial glass panels.
    for k in range(72):
        a = k*2*pi/72
        x0,y0 = round(70*cos(a)),round(50*sin(a))
        x1,y1 = round(42*cos(a)),round(30*sin(a))
        line(x+x0,y+y0,x+x1,y+y1,midnight[1],6)
        line(x+x0,y+y0,x+x1,y+y1,aqua[3],1)
    for b in range(5,-1,-1):
        oval(x,y+b*4,63,45,midnight[1],aqua[4 if b%2 else 6])
    for i in range(23):
        a = i*2*pi/23
        x0,y0 = x+round(58*cos(a)),y+round(42*sin(a))
        line(x0,y0,x,y,orchid[3],5)
        line(x0,y0,x,y,orchid[2])
        rect(x0-1,y0,3,2,peony[6])
    for i in range(5):
        oval(x,y-5*i,37-i*4,25-i*3,orchid[2],peony[4 if i%2 else 6])
    for k in range(33):
        a = 17-k//2
        rect(x-a,y-22-k,2*a,1,midnight[1])
        rect(x-a+1,y-22-k,a,1,midnight[3])
        for d in range(-a+3,a-2,5):
            dot(x+d,y-22-k,aqua[5])
    oval(x,y-55,14,6,orchid[2],peony[5])
    line(x,y-57,x,y-90,midnight[0],4)
    line(x-1,y-57,x-1,y-90,peony[5],1)
    for j in (60,65,70):
        rect(x-3,y-j,7,2,aqua[5])
    rect(x-1,y-90,3,2,peony[6])


def rail(x,y,n):
    hull(x,y,31,n,midnight,2)
    for i in range(y+1,y+n,5):
        rect(x+3,i,25,2,midnight[0])
    for i in (5,11,19,25):
        rect(x+i,y,1,n,midnight[4])
    for i in (x,x+28):
        for j in range(y+1,y+n-10,22):
            neon(i,j,2,15,peony)
    for j in (y+14,y+n-92):
        a = x+3 if j==y+14 else x+17
        for k in range(3):
            hull(a,j+k*26,10,24,midnight,4,1)
            vents(a+2,j+k*26+4,6,13,midnight)
        rect(a+1,j+3,8,2,aqua[6])
        rect(a+1,j+73,8,2,peony[5])


def billboard(x,y,glow):
    hull(x,y,42,45,midnight,2)
    rect(x+3,y+2,36,40,glow[1])
    for i in range(4,42,2):
        rect(x+4,y+i,34,1,glow[2])
    for i in range(2):
        neon(x+1,y+i*43,40,1,glow)
    # Winged star / airline logo.
    for d in (-1,1):
        for i in range(3):
            line(x+21+5*d,y+20+i*4,x+21+(16-i*3)*d,y+14+i*5,glow[5],2)
    for i in range(-6,7):
        h = 1+(6-abs(i))**2//4
        rect(x+21+i,y+21-h,1,2*h+1,glow[6])


def city(section):
    arr = colors(midnight,1.5+.7*field(64,38)+field(3,5)*.55)
    canvas(arr)
    for y in range(-32,418,48):
        for x in range(-13,335,40):
            rnd.seed(5113*((y-16)%H)+x)
            for i in (0,1):
                roof(x+i*17,y,16,r(16,25),r(7,16),pick([midnight,orchid]),pick([aqua,peony]))
            for j in range(3):
                rect(x+r(2,29),y+42,3,1,pick([brass[5],peony[5],aqua[5]]))
                rect(x+36,y+r(4,30),1,4,pick([peony[4],aqua[4]]))
    rnd.seed(617+section)
    # One block around each seam is shared, the skyline differs elsewhere.
    for y in range(52,287,56):
        for x in range(-18,344,54):
            if (section==0 and abs(x-128)<48) or (section==1 and 96<x<220): continue
            roof(x+r(-8,8),y+r(-9,9),r(34,53),r(23,44),r(16,34),
                 pick([midnight,orchid]),pick([aqua,peony]))
    if section==0:
        rail(122,31,294)
        road(159,midnight,(aqua[6],peony[6]),.38)
        roof(173,64,67,72,89,orchid,aqua)
        billboard(185,55,peony)
        roof(14,202,73,51,70,midnight,peony)
        billboard(30,184,aqua)
    elif section==1:
        for i in (70,226):
            rail(i,31,298)
        road(158,midnight,(aqua[6],peony[6]),-.32)
        road(308,midnight,(aqua[6],peony[6]),-.32)
        for x in (28,268):
            roof(x,105,52,54,78,orchid,peony)
            billboard(x+5,96,peony)
        mast(159,225)
    else:
        for y in (95,250):
            road(y,orchid,(aqua[6],peony[6]),.16)
        roof(194,36,108,77,73,midnight,aqua)
        roof(14,187,93,85,73,orchid,peony)
        mast(57,152)
        mast(227,258)
        rail(142,26,316)
    # Scatter light from the emissive signs and windows onto the streets.
    rgb = np.asarray(scene).astype(float)
    mask = np.clip((rgb.max(axis=2)-103)/105,0,1)
    halo = np.pad(rgb*mask[:,:,None],((12,12),(0,0),(0,0)),mode='wrap')
    blurred = np.asarray(Image.fromarray(halo.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)))
    canvas(np.clip(rgb*.94 + blurred[12:-12]*1.36 + [1,1,6],0,236))


# 05. Planet limb and derelict orbital yard
night = ramp('060a1a 090f24 10162e 151c3c 1c244b 252a5b 32336b 49417f 63568a')
world = ramp('0d1432 101f49 0f2e5e 124175 1a5d92 2179ab 48a1c3 85c7db b6deea')
landmass = ramp('111c33 12293b 1b394a 205058 30605b 407768 698761 8ea678')
cobalt = ramp('0b1027 161e3d 22335f 30487f 4060a7 6684c3 9fb3da')
aluminum = ramp('10132b 1d2442 313858 50597c 6a7898 8f9db9 b8c6d2')


def stars(array,red=False):
    canvas(array)
    for i in range(640):
        x,y = r(0,W-1),r(1,H-2)
        p = pick([copper,peony,orchid]) if red else pick([orchid,cobalt,aluminum])
        if i%41==0:
            line(x-1,y,x+1,y,p[3])
            line(x,y-1,x,y+1,p[4])
            dot(x,y,p[6])
        else:
            dot(x,y,p[r(1,5)])


def satellite(x,y,wide):
    for dx in range(-wide,wide):
        hull(x+dx*18,y-11,17,24,cobalt,2,2)
        for i in range(5):
            for j in range(3):
                bevel(x+dx*18+1+5*j,y-10+i*4,5,4,cobalt,2)
    rect(x-wide*18,y,wide*36,1,aluminum[4])
    hull(x-9,y-16,19,34,aluminum,3,4)
    vents(x-6,y+3,12,12,cobalt)
    rect(x-9,y-8,19,3,brass[4])
    oval(x,y-13,11,8,aluminum[4],aluminum[2])
    oval(x,y-15,11,8,aluminum[2],aluminum[5])
    line(x,y-16,x+8,y-30,aluminum[4],2)
    rect(x+7,y-31,3,3,brass[4])


def debris(x,y,a):
    p = pick([steel,cobalt,aluminum])
    pts = [(x+round(cos(i)*a*r(52,107)/100),y+round(sin(i)*a*r(52,107)/100))
           for i in range(7)]
    poly(pts,p[1],p[0])
    for i in range(6):
        poly([pts[i],pts[i+1],(x-a//4,y-a//4)],p[r(1,4)])
    line(*pts[3],*pts[4],p[5])


def wreck(x,y):
    # Two jagged halves of a battleship, a cloud of ripped-off hull plates.
    p = aluminum
    for d in (-1,1):
        def lobe(pts,c,edge=None):
            poly([(x+d*a,y+b) for a,b in pts],c,edge)
        lobe([(0,-143),(18,-141),(40,-45),(80,-20),(104,29),(48,7),
              (31,18),(0,-6)],p[2],p[0])
        lobe([(0,-126),(15,-124),(29,-65),(40,-45),(0,-15)],p[3],p[4])
        lobe([(0,45),(28,37),(67,66),(57,137),(25,122),(0,145)],p[2],p[0])
        lobe([(12,55),(55,83),(48,125),(0,115)],p[3],p[4])
        lobe([(41,-37),(79,-8),(88,14),(39,-14)],p[3],p[4])
        line(x+d*47,y-26,x+d*82,y,p[1],3)
        for i in range(3):
            v = x+d*(19+i*6)
            line(v,y-74+i*6,v,y-12,p[0],4)
            line(v-1,y-74+i*6,v-1,y-12,p[3])
        for i in range(4):
            u = x+d*(i*14+5)
            hull(u-6,y+103,13,r(25,43),p,2,4)
            vents(u-4,y+108,8,14,p)
        for i in range(14):
            u,v = x+d*r(0,43),y+r(43,62)
            hull(u-4,v-3,r(5,10),r(9,18),p,r(2,3),2)
        hull(x+19*d-8,y-97,14,22,copper,3,2)
        vents(x+19*d-6,y-94,10,14,p)
    hull(x-14,y-125,29,99,p,2,6)
    hull(x-9,y-103,19,33,p,3,3)
    vents(x-8,y-58,16,30,p)
    for i in range(30):
        a = r(-40,39)
        u,v = x+a,y+r(-18,4)
        hull(u-4,v,r(5,10),r(9,18),p,r(2,3),2)
    for i in range(27):
        u,v=x+r(-49,53),y+r(4,47)
        debris(u,v,r(3,9))
        if i%5==0:
            line(u,v,u+1,v+3,brass[4],2)
            dot(u,v,brass[6])


def station(x,y):
    p = aluminum
    for i in range(8):
        a = i*pi/4
        u,v = x+round(cos(a)*140),y+round(sin(a)*140)
        for j,w in ((0,16),(2,14),(3,10),(1,7),(4,2)):
            line(x,y,u,v,p[j],w)
    for layer in (147,113,75):
        ring(x,y+4,layer,p[0],18)
        for i,w in enumerate((16,14,11,7,4,2)):
            ring(x,y,layer-i,p[2+i%3],w)
        for a in range(0,360,15):
            ring(x,y,layer,p[1],17,a,a+1)
            ring(x,y,layer-6,p[2],5,a+3,a+12)
            ring(x,y,layer-6,cobalt[5],2,a+6,a+10)
            if layer!=75:
                ring(x,y,layer-11,brass[4],2,a,a+5)
    for i in range(8):
        a = (i+.5)*pi/4
        u,v = x+round(141*cos(a)),y+round(141*sin(a))
        hull(u-6,v-7,13,15,p)
        bevel(u-4,v-5,9,9,brass)
        rect(u-3,v-3,6,5,p[1])
    for i in range(8):
        u,v = x+round(113*cos(i*pi/4)), y+round(113*sin(i*pi/4))
        hull(u-15,v-14,29,26,p)
        hull(u-12,v-11,23,19,steel)
        vents(u-9,v-8,17,13,p)
        for d in (-1,1):
            rect(u+d*12-1,v-11,2,20,copper[3])
            rect(u+d*12-1,v-11,2,4,copper[5])
        rect(u-7,v+7,13,1,aqua[5])
    oval(x,y,44,44,p[1],p[5])
    for i in range(8):
        a = (i+.5)*pi/4
        u,v = x+round(cos(a)*38), y+round(sin(a)*38)
        line(x,y,u,v,p[3],13)
        line(x,y,u,v,p[2],8)
        line(x,y,u,v,p[4],2)
    for i,c in enumerate([p[1],p[4],p[2],aqua[4],p[3],p[0],p[1],p[0]]):
        oval(x,y-5,25-2*i,25-2*i,c)


def orbit(section):
    dust = 1.2*field(56)+.5*field(13)+.32*field(4)+.13*field(1)
    band = np.sin(T+X/74+dust*.24)
    stars(colors(night,.8+3*band**6+2*dust))
    if section==0:
        # A large off-axis sphere. Warp the weather at grazing angles.
        x,y = X+98,Y-191
        dist = np.hypot(x,y)
        z = np.sqrt(np.maximum(0,198**2-dist**2))
        lon = np.arctan2(x,z)
        u = ((lon*190).astype(int))%W
        v = ((y*(1+.15*x/198)+192).astype(int))%H
        noise = field(48)+.43*field(15)+.23*field(4)+.1*field(1)
        terrain = noise[v,u]
        brightness = .5+2.8*((x-98)/100)+.8*z/168-y/117
        arr = np.where((terrain>.1)[:,:,None],
                       colors(landmass,terrain*2+brightness+1),
                       colors(world,terrain*.7+brightness+1))
        lat = v+(5*np.sin(u/21)+4*terrain).astype(int)
        weather = (field(24,7)+.53*field(10,3)+.25*field(2))[lat%H,u]
        haze = colors(world,6+brightness*.6)
        alpha = np.clip((weather-.27)*1.33,0,.78)
        arr = arr*(1-alpha[:,:,None])+haze*alpha[:,:,None]
        layer = np.asarray(scene)
        arr = np.where((dist>=198)[:,:,None],layer,arr)
        alpha = np.exp(-np.abs(dist-198)/4.5)*(.84-.16*y/168)
        alpha[dist>212] = 0
        canvas(arr*(1-alpha[:,:,None])+alpha[:,:,None]*colors(world,9-np.abs(dist-198)/2))
        satellite(189,97,3)
        satellite(244,267,4)
        for _ in range(16):
            debris(r(168,314),r(30,358),r(1,5))
    elif section==1:
        for _ in range(115):
            x = r(1,W-1)
            debris(x, r(114,311)-x//4,r(1,10))
        background = scene.copy()
        canvas(np.zeros((H,W,3),dtype=np.uint8))
        wreck(159,189)
        ship = scene.rotate(-24)
        background.paste(ship,(0,0),ship.convert('L').point(lambda i:255 if i else 0))
        canvas(np.asarray(background))
        for _ in range(48):
            debris(r(27,W-23),r(168,237),r(1,9))
    else:
        station(160,194)
        satellite(12,90,2)
        satellite(304,297,2)


# 06. The solar citadel
plasma = ramp('130e25 22112e 351333 4a1538 641939 7c1e38 962539 ac343a c24740 d36546 e68a54')
ebony = ramp('0f0a1b 1b1229 281c35 392644 523351 79475c a86668')
gold = ramp('241127 402035 64303c 8d453b b0613e d99954 f3c775')
ember = ramp('30132e 551334 831536 a42131 c93d36 e56646 f0ae6c')


def facet(x,y,w,h,p):
    poly([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],p[1])
    tri = [(x,y),(x,y-h),(x-w,y)]
    poly(tri,p[5])
    poly([(x,y),(x,y-h),(x+w,y)],p[4])
    poly([(x,y),(x,y+h),(x-w,y)],p[3])
    for d in (-1,1):
        line(x+d*w,y,x,y+h,p[0])


def pillar(x,y,a):
    p = ebony
    for j in range(5):
        k = 30-j*4
        facet(x,y-j*8,k,round(k*.75),p if j%2 else gold)
    poly([(x-16,y-32),(x-12,y-a+9),(x,y-a-21),(x+12,y-a+9),(x+16,y-32),(x,y-14)],p[1],p[0])
    poly([(x-15,y-32),(x-12,y-a+9),(x,y-a-21),(x,y-16)],p[3],gold[3])
    for k in (-1,1):
        for j in (0,1,3):
            line(x+(7+2*j)*k,y-34,x+(6+j)*k,y-a+12,p[1+j])
        line(x+16*k,y-32,x,y-19,gold[5])
        line(x+17*k,y-39,x,y-26,gold[4])
        line(x+12*k,y-a+8,x,y-a+19,gold[4])
    facet(x,y-a+10,8,19,gold)
    facet(x,y-a+10,5,14,ember)
    rect(x,y-a+2,1,12,ember[6])


def seal(x,y,radius):
    p = ebony
    for w in range(radius,0,-18):
        oval(x,y,w,w,p[1],p[0])
        for i,c in enumerate((gold[5],gold[3],p[2],p[3],gold[1])):
            if w>i: ring(x,y,w-i,c)
        for a in range(0,360,15):
            ring(x,y,max(1,w-6),gold[3],5,a,a+11)
            ring(x,y,max(1,w-5),gold[5],1,a,a+11)
    for i in range(12):
        a = i*pi/6
        u,v = x+round(cos(a)*radius*.78),y+round(sin(a)*radius*.78)
        line(x,y,u,v,p[0],12)
        line(x,y,u,v,p[3],8)
        line(x,y,u,v,gold[3],4)
        line(x,y,u,v,gold[5])
        facet(u,v,8,11,ember)
    facet(x,y,30,41,p)
    facet(x,y,24,33,gold)
    facet(x,y,17,26,p)
    facet(x,y,10,20,ember)


def wing(x,y,d):
    # Overlapping feather-like vanes. The two edges catch reflected fire.
    for i in range(6):
        a,b = x-d*i*5,y+i*24
        def face(points,p):
            poly([(a+d*u,b+v) for u,v in points],p)
        face([(0,-36),(56,-19),(91,-42),(64,6),(0,38)],ebony[0])
        face([(0,-36),(56,-19),(91,-42),(56,-11),(0,2)],ebony[3])
        face([(0,0),(56,-14),(91,-42),(62,-5),(0,29)],ebony[2])
        face([(0,-11),(43,-19),(71,-27),(41,-14),(0,-4)],gold[3])
        face([(0,-11),(43,-19),(71,-27),(41,-16)],gold[5])
        face([(2,15),(51,-4),(71,-15),(52,7),(2,25)],gold[3])
        line(a+2*d,b+15,a+51*d,b-4,gold[5])
        line(a+60*d,b-12,a+91*d,b-42,gold[5])
        facet(a+22*d,b-4,5,7,ember)


def eclipse(x,y):
    u,v = X-x,Y-y
    r0 = np.hypot(u,v)
    theta = np.arctan2(v,u)
    turbulence = field(25)+.46*field(7)+.28*field(2)
    burst = .22*np.sin(64*theta)+.29*np.sin(29*theta)+.36*np.sin(17*theta)+.53*np.sin(7*theta)
    edge = 83-r0+3*turbulence
    f = np.clip(1+edge/61+.15*burst+.08*turbulence,0,1)
    outer = colors(plasma,9.8+edge/8+1.5*turbulence+burst)
    inner = colors(ebony,.87+turbulence+(r0/83)**10*4)
    glow = np.where((r0>80)[:,:,None],outer,inner)
    canvas(glow*f[:,:,None]+np.asarray(scene)*(1-f[:,:,None]))
    for a in range(0,360,15):
        ring(x,y,104,gold[0],9,a,a+12)
        ring(x,y,105,gold[3],5,a,a+12)
        ring(x,y,106,gold[5],1,a,a+12)
        ring(x,y,100,ember[4],2,a+1,a+6)
    for a in range(0,360,45):
        theta = a*pi/180
        u,v = x+round(100*cos(theta)),y+round(100*sin(theta))
        facet(u,v,8,17,ebony)
        facet(u,v,5,12,gold)


def citadel(section):
    gas = field(58)+.45*field(22)+.24*field(7)+.13*field(2)
    streamers = np.cos(T*2+X/37+gas*2)+np.sin(T*3-X/45+gas)
    stars(colors(plasma,3+1.8*gas+1.55*streamers),True)
    if section==0:
        for j in range(3):
            a = 112+j*95
            for x in range(-16,W+20,31):
                hull(x,a,31,34,ebony,3,8)
                facet(x+15,a+16,13,15,gold)
                facet(x+15,a+16,10,12,ebony)
            for x in (33,287):
                pillar(x,a+24,83)
        for x in (83,237):
            pillar(x,249,131)
    elif section==1:
        for y in range(43,349,28):
            for x in range(0,333,38):
                facet(x,y,36,29,ebony)
                facet(x,y,15,21,gold)
                facet(x,y,11,18,ebony)
        seal(160,192,136)
        for d in (-1,1):
            wing(160+d*143,118,-d)
            pillar(160+d*111,340,91)
            pillar(160+d*111,134,81)
    else:
        eclipse(160,190)
        for d in (-1,1):
            wing(160+d*174,123,-d)
            for i in range(6):
                u = 160+d*(i*24+13)
                facet(u,48+i*2,16,25,ebony)
                facet(u,48+i*2,8,18,gold)
                facet(u,336-i*2,16,25,ebony)
                facet(u,336-i*2,8,18,gold)
            pillar(160+d*143,317,116)


def skylight(n):
    # Cool moving shadows over the three terrestrial routes. A few discrete
    # bands reserve enough palette entries for hand-shaded metal and stone.
    rnd.seed(n*835)
    coverage = field(88,63)+.65*field(36,24)+.22*field(10)+.07*field(3)
    bands = np.clip(np.floor(coverage*1.42+1.52),0,3)
    f = bands[:,:,None]/14
    canvas(np.asarray(scene)*(1-f)+[9,18,49]*f)


def compile_map(n, paint):
    stack = Image.new('RGB',(W,H*3))
    for section in range(3):
        rnd.seed(n)
        paint(section)
        if n<=3:
            skylight(n)
        stack.paste(scene,(0,section*H))
    indexed = stack.quantize(128,dither=Image.Dither.NONE)
    palette = bytes((v*63+127)//255 for v in indexed.getpalette()[:384]).ljust(384,b'\0')
    raw = np.asarray(indexed).reshape((3,H,W))
    assert raw.max()<128
    assert np.all(raw[:,:4,:]==raw[:1,:4,:]) and np.all(raw[:,-4:,:]==raw[:1,-4:,:]), n
    Path(f'dist/MAP{n}.BIN').write_bytes(palette+(raw+128).tobytes())


def main():
    Path('dist').mkdir(exist_ok=True)
    Path('build').mkdir(exist_ok=True)
    preview = Image.new('RGB',(W*3,H*6))
    maps = (ocean,jungle,desert,city,orbit,citadel)
    for i,generator in enumerate(maps,1):
        if not sys.argv[1:] or str(i) in sys.argv[1:]:
            compile_map(i,generator)
        path = Path(f'dist/MAP{i}.BIN')
        if path.exists():
            data = path.read_bytes()
            pal = np.frombuffer(data[:384],dtype=np.uint8).reshape(128,3)
            indices = np.frombuffer(data[384:],dtype=np.uint8).reshape(3,H,W)
            row = np.concatenate(pal[indices-128]*4,axis=1)
            preview.paste(Image.fromarray(row),(0,(i-1)*H))
    preview.save('build/terrain.png')


if __name__=='__main__':
    main()
