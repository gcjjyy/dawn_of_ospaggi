"""Draw the Ospaggi flight line and FX, and compile PC Kid span sprites."""
from pathlib import Path
from struct import pack
from random import Random
from math import sin,cos,pi,hypot
from PIL import Image, ImageDraw

# First 16 entries are shared HUD inks. Each of the following eight-stop
# material ramps goes from reflected shadow to a polished specular highlight.
palette = bytes.fromhex("""
000000 09071b ffffff 32faff ffdb3d ff3643 3975ef ff8626 b688ff 16193a 49ffae ff57bb c2d6ff 354468 678aca 9cb9dc
141730 242846 3a4160 596485 7b8caf a2bad9 d4e6f6 f7ffff
18183d 1c2860 243a89 2e58c7 417ff6 63adff a3dcff e0faff
231137 431532 761437 ac1b36 e32b37 ff5336 ff9269 ffe4c5
351234 671f2f 9c3622 cc5b13 f68a12 ffc62e ffe878 fff9db
120e27 1c1835 2e2946 423a56 62536a 88788c b7abb4 e8dddb
0c1637 0b3256 09568a 0a82b6 12bbdc 27efff 9cffff edffff
17162f 1c313f 22534c 267e50 3cb24b 80e345 cbff68 f1ffcc
20113a 44175c 732086 9f25a2 dc3fb6 ff52bd ff99db ffedfc
2b1430 48223a 6a3341 94504b b0735b d59865 f5bd87 fff0c6
1b1639 352263 4e318c 663ec0 915dfa ba83ff dcbaff fef2ff
0e1832 122845 114659 0b6b77 079f92 1ae4b5 74ffda e8ffef
390d32 70132f ae1825 df320e ff560c ff8f09 ffd942 fffea6
161531 222247 313360 444c80 626fa2 8b9aca b5c4f1 e3f1ff
2a1728 472634 6d3841 934d4b c36c49 f98f56 ffb473 ffebba
""")
assert len(palette)==384
K,W=1,2
S,B,R,G,D,C,L,P,A,V,T,F,N,H=range(16,128,8)

def write_palette():
    Path('build').mkdir(exist_ok=True)
    Path('build/common.pal').write_bytes(palette)


# Model in whole pixels, X offsets measured from centerline, Y from top.
# Draw both halves in the same pass so highlights can face the port side.
class Hull:
    def __init__(self,w,h):
        self.im=Image.new('P',(w,h))
        self.x=w//2
        self.d=ImageDraw.Draw(self.im)
        self.im.putpalette(palette)

    def p(self,x,y,c):
        self.d.point((self.x+x,y),c)
    def box(self,x,y,u,v,c):
        self.d.rectangle((self.x+min(x,u),min(y,v),self.x+max(x,u),max(y,v)),c)
    def disk(self,x,y,r,s,c):
        self.d.ellipse((self.x+x-r,y-s,self.x+x+r,y+s),c)
    def poly(self,c,*points):
        self.d.polygon([(self.x+x,y) for x,y in points],c)
    def line(self,c,*points):
        self.d.line([(self.x+x,y) for x,y in points],c)
    def rim(self,col=K):
        pix=self.im.load()
        w,h=self.im.size
        ink=[(x,y) for x in range(w) for y in range(h) if pix[x,y]]
        for x,y in ink:
            for i,j in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if 0<=i<w and 0<=j<h and pix[i,j]==0:pix[i,j]=col
        return self.im
    def reflect(self):
        self.im.paste(self.im.crop((0,0,self.x,self.im.height)).transpose(Image.Transpose.FLIP_LEFT_RIGHT),(self.x+1,0))
    def cylinder(self,x,y,r,h,c=S):
        self.box(x-r-1,y,x+r+1,y+h-1,K)
        levels={1:[5,3,1],2:[3,6,4,2,1],3:[2,5,6,4,3,2,1],4:[2,4,5,6,4,4,3,2,1],
                5:[2,4,5,6,5,4,4,3,2,2,1],6:[2,4,5,6,5,5,4,4,3,3,2,2,1]}[r]
        for i,l in enumerate(levels):
            a=x-r+i
            self.box(a,y,a,y+h-1,c+l)
    def button(self,x,y,r,c=R):
        self.disk(x,y,r+1,r+1,K)
        self.disk(x,y,r,r,c+2)
        self.disk(x,y,r-1,r-1,c+4)
        if r>1:
            self.disk(x,y-1,r-2,r-2,c+6)
        self.p(x-1 if r>1 else x,y-1 if r>1 else y,W)
    def vent(self,x,y,w,h,c=N):
        self.box(x,y,x+w-1,y+h-1,K)
        for i in range(y+1,y+h-1,2):
            self.box(x,i,x+w-1,i,c+2)
            self.p(x,i,c+4)
        self.box(x,y+h,x+w-1,y+h,c+5)
    def dome(self,x,y,r,c):
        # Ring around instrument or optical node, one-pixel rivets
        for v in range(-r,r+1):
            for u in range(-r,r+1):
                R0=hypot(u,v)
                if R0<=r+0.35:
                    n=2+int(3*(r-R0)/r)-(u+v)//(r//2+1)
                    if R0>r-.65:n=1 if u+v>0 else 5
                    if -r*.75<u<-r*.25 and -r*.65<v<-r*.25:n=7
                    self.p(x+u,y+v,c+min(7,max(1,n)))

def half(g,design,mapping):
    for y,row in enumerate(design.split()):
        assert len(row)==g.x+1,(len(row),row)
        for x,k in enumerate(row):
            if k!='.':g.p(x-g.x,y,mapping[k])
    g.reflect()

def player(roll):
    g=Hull(25,23)
    # Foreshorten a single wing when banking, leave the fuselage readable
    ink={'w':W,'u':S+6,'s':B+6,'d':B+4,'b':B+3,'k':B+1,'n':S+2,
         'c':C+5,'a':C+6,'j':C+3,'r':R+4,'p':R+6,'h':R+2,'g':G+5,'x':K}
    half(g,"""
    ............w
    ............w
    ...........su
    ...........uw
    ...........uw
    ..........suw
    .......w..wkk
    .......u..wja
    .......u.suca
    .......b.wwjc
    .......wuwnjj
    ......uwdbwkk
    .p...uwwdbbwu
    .r..uwwsdkkww
    .rsuuwsknxkbu
    .rwwskkwnxdsw
    .rdbkkrwubbdw
    .hk..rpwhxbdu
    ....rpwkhxnkw
    ....rhxkcn..b
    ...rh..cc....
    ...h.........
    """,ink)
    if roll:
        bank=Hull(25,23)
        src=g.im.load()
        for y in range(22):
            for x in range(-12,13):
                k=src[x+12,y]
                if k:
                    if x<-2:
                        bank.p(round((x+2)*.60)-2, y+round((-x-2)*.25),k)
                    elif x>2:
                        bank.p(x,y-round((x-2)*.32),k)
                    else:
                        bank.p(x,y,k)
        g=bank
    img=g.rim()
    return img.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if roll==2 else img

def drone():
    g=Hull(19,17)
    half(g,"""
    ..r.......
    ..h.......
    ..hrp.....
    .ghhrp..sw
    .yrdhhpssu
    ..hrrbnbbb
    ...brpnkhh
    ...wspprrr
    ...sdxgrpw
    ....sxhwhb
    ....dxnhhk
    ...sw.xbcc
    ...ub..bca
    ...b....bj
    .........k
    """,{'r':R+4,'h':R+2,'p':R+6,'d':D+3,'g':G+6,'y':G+4,'b':S+1,'n':S+3,'w':W,'s':S+5,'u':S+6,'k':K,'x':K,'c':C+4,'a':C+6,'j':C+3})
    return g.rim()

def fighter():
    g=Hull(25,19)
    half(g,"""
    ..d..........
    ..ro.........
    ..orp...k....
    ..drro..su.bb
    ...rrrp.swssu
    ...oorropsbbd
    ...dowoprddor
    ....bdyrrropp
    ....bboorpopw
    ...y..ddpppsb
    ...p..xxgoryy
    ...b....xhsyp
    ........xhbbs
    .........hhdu
    ..........dor
    ..........brp
    ...........br
    ............d
    """,{'r':F+4,'h':D+3,'p':H+6,'o':F+3,'d':R+2,'g':G+6,'y':G+5,'b':S+1,'w':W,'s':S+5,'u':S+6,'k':K,'x':K})
    return g.rim()

def dart():
    g=Hull(17,17)
    g.poly(T+2,(-7,1),(-2,4),(0,14))
    g.poly(T+5,(-7,1),(-3,5),(-1,13))
    g.line(T+6,(-7,1),(-4,5),(-2,9))
    g.poly(S+4,(-3,6),(-5,13),(-1,9))
    g.line(S+6,(-3,6),(-5,12))
    g.reflect()
    g.cylinder(0,3,2,8,V)
    g.line(V+6,(-2,10),(0,15),(2,10))
    g.button(0,7,2,G)
    g.p(0,10,K)
    return g.rim()

def bomber():
    g=Hull(37,27)
    for x in (-13,-9,-5):
        g.cylinder(x,3-(-x//5),1,4,D)
        g.p(x,3-(-x//5),F+4)
    g.poly(D+2,(-17,7),(-11,3),(-5,3),(0,7),(0,17),(-6,18),(-17,13))
    g.poly(L+3,(-17,7),(-10,3),(-5,3),(0,7),(0,14),(-16,11))
    g.line(L+5,(-17,7),(-10,3),(-5,3),(0,7))
    g.line(L+1,(-14,10),(-5,12))
    g.line(L+4,(-14,9),(-5,11))
    g.box(-15,6,-11,6,G+5)
    g.cylinder(-10,8,2,11,L)
    g.box(-11,10,-9,11,D+1)
    g.box(-11,13,-9,13,L+1)
    g.box(-11,17,-9,17,L+5)
    g.box(-11,19,-9,19,D+1)
    g.cylinder(-15,13,1,4,S)
    g.line(D+1,(-7,7),(-7,15),(-4,21),(0,20))
    g.poly(L+4,(-6,5),(-4,4),(0,6),(0,23),(-6,16))
    g.line(L+6,(-6,5),(-6,14),(-3,18))
    g.reflect()
    g.cylinder(0,5,3,16,L)
    g.vent(-2,7,5,5)
    g.dome(0,20,5,D)
    g.dome(0,20,4,L)
    g.button(0,20,3,R)
    return g.rim()

def turret():
    g=Hull(23,23)
    g.poly(D+1,(-10,6),(-5,1),(0,1),(0,19),(-5,19),(-10,14))
    g.line(D+4,(-9,6),(-5,2),(0,2))
    for y in (6,9,12):
        g.box(-10,y,-6,y+1,A+3);g.box(-10,y,-9,y,A+5)
    g.line(A+5,(-9,15),(-5,18),(-2,18))
    g.reflect()
    g.dome(0,10,8,N)
    for x in (-3,3):
        g.cylinder(x,12,1,10,S)
        g.box(x-1,18,x+1,18,D+1)
    g.dome(0,9,6,A)
    g.line(A+2,(-4,8),(4,8))
    g.button(0,10,3,F)
    return g.rim()

def mine():
    g=Hull(19,19)
    for a in range(8):
        t=a*pi/4
        x=int(round(cos(t)*7));y=int(round(sin(t)*7))+9
        g.disk(x,y,1,1,V+4)
        g.p(x,y,G+6)
    g.dome(0,9,6,V)
    g.disk(0,9,4,4,K)
    g.button(0,9,3,P)
    return g.rim()

def elite():
    g=Hull(39,31)
    g.poly(S+1,(-16,3),(-10,1),(-5,9),(0,6),(0,25),(-17,21))
    g.poly(V+3,(-17,4),(-12,1),(-7,9),(-10,13),(-18,15))
    g.line(V+5,(-17,4),(-12,1),(-7,9))
    g.line(V+6,(-17,7),(-12,4))
    g.line(G+5,(-17,9),(-11,5))
    g.poly(V+4,(-18,15),(-9,8),(-5,9),(-12,15))
    g.line(V+6,(-18,15),(-9,8))
    g.poly(V+2,(-18,16),(-11,15),(-14,24),(-17,26))
    g.line(V+5,(-18,16),(-17,26),(-16,20))
    g.line(G+5,(-17,16),(-14,16))
    g.cylinder(-10,13,1,10,S)
    g.box(-11,17,-9,18,N+1)
    g.cylinder(-6,5,2,13,D)
    g.poly(V+5,(-7,6),(-6,3),(-4,6),(-4,11),(-7,9))
    g.line(V+7,(-7,6),(-7,9))
    g.poly(N+4,(-7,19),(-4,7),(0,5),(0,26),(-6,22))
    g.line(N+6,(-7,19),(-4,7),(0,5))
    g.vent(-6,15,2,5)
    g.line(V+3,(-5,23),(0,29))
    g.reflect()
    g.cylinder(0,8,2,16,V)
    g.dome(0,15,4,N)
    g.button(0,15,3,P)
    g.box(-1,22,1,22,G+5)
    g.line(V+6,(-1,24),(0,28),(1,24))
    return g.rim()

def midboss():
    g=Hull(63,43)
    for x in (-23,-13):
        g.cylinder(x,3,3,30,D)
        for y in range(3,34,4):
            g.box(x-3,y,x+3,y,S+2)
        g.box(x-2,1,x+2,3,F+3)
        g.box(x-1,1,x+1,2,G+6)
    g.poly(N+1,(-30,17),(-19,7),(-8,8),(-6,3),(0,3),(0,32),(-30,25))
    g.poly(R+3,(-30,17),(-17,7),(-8,9),(-9,17),(-30,21))
    g.line(R+6,(-30,17),(-17,7),(-8,9))
    g.line(R+5,(-30,18),(-17,8))
    g.line(R+1,(-30,21),(-16,17),(-9,17))
    g.line(G+5,(-30,20),(-17,12))
    g.line(R+4,(-30,23),(-14,21))
    g.cylinder(-24,13,2,11,R)
    g.box(-25,14,-23,15,G+5)
    g.vent(-25,17,3,4)
    g.cylinder(-20,21,1,12,S)
    g.box(-21,26,-19,27,R+3)
    g.box(-21,31,-19,31,K)
    g.cylinder(-14,7,3,17,R)
    g.box(-16,8,-12,9,G+5)
    g.vent(-16,11,5,9,R)
    g.dome(-14,23,5,S)
    g.button(-14,23,3,F)
    g.cylinder(-13,28,2,9,S)
    g.box(-15,32,-11,32,N+1)
    g.box(-14,36,-12,36,K)
    g.line(S+5,(-6,3),(-6,12),(-10,18),(-7,27))
    g.poly(R+3,(-6,4),(0,3),(0,37),(-6,34),(-8,27))
    g.line(R+5,(-5,5),(-6,19))
    g.line(R+6,(-7,26),(-6,33),(0,40))
    g.line(G+5,(-6,30),(0,35))
    g.cylinder(-6,1,1,6,S)
    g.reflect()
    g.cylinder(0,3,3,12,R)
    g.vent(-2,5,5,7)
    g.dome(0,19,9,N)
    g.dome(0,19,7,S)
    g.dome(0,19,5,R)
    g.button(0,19,3,G)
    g.box(-3,30,3,30,R+5)
    g.box(-1,34,1,38,R+4)
    return g.rim()

def jet(i):
    g=Hull(9,9)
    for x in (-2,2):
        g.poly(B+3,(x-2,0),(x+2,0),(x,8-2*i))
        g.poly(C+5,(x-1,0),(x+1,0),(x,6-2*i))
        g.box(x,0,x,3-i,W)
    return g.im

def pod():
    g=Hull(11,11)
    g.dome(0,5,4,B)
    g.cylinder(0,1,1,7,S)
    g.button(0,5,2,C)
    g.p(0,9,C+5)
    return g.rim()

def shot(i):
    g=Hull(7,21 if i==1 else 13)
    if i==0:
        g.poly(F+4,(0,0),(2,3),(2,7),(0,12),(-2,7),(-2,3))
        g.poly(G+5,(0,1),(-1,3),(-1,7),(0,10),(1,7),(1,3))
        g.box(0,2,0,7,W)
        g.box(-1,4,1,5,W)
    if i==1:
        g.poly(B+4,(0,0),(2,2),(2,14),(0,20),(-2,14),(-2,2))
        g.box(-1,2,1,17,C+5)
        g.box(0,1,0,18,W)
        g.box(-2,4,2,5,C+6)
        g.box(-1,4,1,5,W)
    if i==2:
        g.poly(T+5,(0,0),(3,4),(0,12),(-3,4))
        g.disk(0,4,2,3,L+6)
        g.disk(0,4,1,2,W)
        g.box(0,5,0,9,C+6)
        g.p(0,11,T+6)
    return g.im

def bullet(i):
    r=3+(i==2)
    g=Hull(2*r+1,2*r+1)
    c,b=[(R,P+6),(F,G+6),(P,V+6)][i]
    g.disk(0,r,r,r,c+1)
    g.disk(0,r,r-1,r-1,c+4 if i!=1 else G+5)
    g.disk(0,r,r-2,r-2,b)
    g.box(-1,r-1,0,r,W)
    g.p(1,r,W)
    if i==2:g.box(0,2,0,6,W)
    return g.im

def missile():
    g=Hull(7,11)
    g.cylinder(0,2,1,5,S)
    g.p(0,0,G+6)
    g.box(-1,1,1,1,R+5)
    g.box(-1,2,1,2,R+4)
    g.p(-2,6,R+4);g.p(2,6,R+4)
    g.box(-1,7,1,7,F+5)
    g.box(0,7,0,10,G+5);g.p(0,7,W)
    return g.rim()

def item(i):
    g=Hull(15,15)
    c=[F,C,L,P,B,G,V][i]
    g.poly(c+4,(-4,1),(4,1),(6,3),(6,11),(4,13),(-4,13),(-6,11),(-6,3))
    g.line(c+6,(-6,10),(-6,3),(-4,1),(4,1))
    g.line(W,(-5,3),(-4,2),(-2,2))
    g.line(c+2,(-4,13),(4,13),(6,11),(6,4))
    g.poly(c+1,(-3,2),(3,2),(5,4),(5,10),(3,12),(-3,12),(-5,10),(-5,4))
    g.box(-4,4,4,10,c+2)
    g.box(-4,4,4,5,c+3)
    g.box(-4,9,4,10,c+1)
    glyphs=[
        '10001 10001 10001 10101 10101 11111 01010',
        '11000 11000 11000 11000 11000 11111 11111',
        '11110 11001 11001 11110 11000 11000 11000',
        '11110 11001 11001 11110 11001 11001 11110',
        '0011100 0011100 1111111 1111111 1111111 0011100 0011100',
        '0001000 0011100 1111111 0111110 0011100 0110110 0100010',
        '10001 11011 11111 10101 10001 10001 10001'
    ]
    for shift in (1,0):
        for y,row in enumerate(glyphs[i].split()):
            for x,b in enumerate(row):
                if b=='1':g.p(x-len(row)//2,y+4+shift,K if shift else (W if y<5 else c+6))
    return g.rim()

def gem():
    g=Hull(7,7)
    g.poly(G+4,(0,0),(3,3),(0,6),(-3,3))
    g.disk(0,3,2,2,G+6)
    g.box(0,1,0,4,W);g.box(-1,3,1,3,W)
    return g.im

def core(i):
    g=Hull(15,15)
    g.dome(0,7,7,D)
    for x,y in [(-4,3),(4,3),(-4,11),(4,11)]:
        g.p(x,y,G+6 if i else F+4)
    g.disk(0,7,5,5,K)
    g.disk(0,7,4,4,R+4)
    g.disk(0,7,3,3,F+5+i)
    g.disk(0,7,1+i,2+i,W)
    g.box(-2-i,7,2+i,7,G+6 if not i else W)
    return g.im

def boom(i):
    g=Hull(31,31)
    # A persistent family of fireballs expands through a shockwave and
    # breaks apart into hot flecks. Quantized bands keep the fire luminous.
    rng=Random(229)
    if i<=2:
        r=[6,10,14][i]
        g.d.ellipse((15-r,15-r,15+r,15+r),outline=G+6 if i==0 else F+5)
        for j in range(10):
            t=j*.628+0.26
            x=round((r+2)*cos(t));y=round((r+2)*sin(t))
            g.line(G+6,(0,15),(x,y+15))
    clouds=[(0,0,[4,6,8,7,3,0][i])]
    for j in range(13):
        t=j*2*pi/13+rng.uniform(-.12,.12)
        d=rng.uniform(.47,1)*[4,7,10,11,13,14][i]
        r=rng.uniform(.47,1)*[3,5,6,6,4,2][i]
        clouds.append((round(d*cos(t)),round(d*sin(t)),round(r)))
    for j in range(4):
        for u,v,r in clouds:
            h=r-j
            if h<0 or not r:continue
            color=[[F+4,G+5,G+7,W],[R+4,F+5,G+7,W],[F+3,F+5,F+6,G+7],
                   [R+2,F+4,F+5,F+7],[D+2,R+3,F+5,G+6],[D+3,F+4,F+6,F+6]][i][j]
            if h:g.disk(u,v+15,h,h,color)
            else:g.p(u,v+15,color)
    if i==0:
        g.box(0,5,0,25,W);g.box(-9,15,9,15,W)
    if i>=2:
        for k in range(14):
            t=k*2*pi/14+rng.uniform(-.2,.2)
            d=rng.uniform(11,16)
            g.p(round(cos(t)*d),15+round(sin(t)*d),G+6 if i<5 else F+5)
    return g.im

def spark(i):
    g=Hull(11,11)
    for j in range(8):
        t=j*pi/4
        x=round(cos(t)*5);y=round(sin(t)*5)
        g.line(G+6 if i!=1 else C+6,(round(x*i*.48),5+round(y*i*.48)),(x,5+y))
    if i<2:g.disk(0,5,2-i,2-i,W)
    return g.im

def cannon(g,x,y,h,c=S):
    g.cylinder(x,y,2,h,c)
    for v in (y+2,y+h-5):
        g.box(x-2,v,x+2,v,c+1)
        g.box(x-2,v+1,x+2,v+1,c+5)
    g.box(x-1,y+h-1,x+1,y+h-1,K)

def turret_at(g,x,y,c=N,r=6):
    g.dome(x,y,r+1,D)
    for dx in (-2,2):
        g.cylinder(x+dx,y+3,1,r+1,S)
        g.box(x+dx-1,y+r+1,x+dx+1,y+r+1,S+1)
    g.dome(x,y,r,c)
    g.box(x-r+1,y-1,x+r-1,y+1,c+1)
    g.box(x-r+2,y-1,x+r-2,y,c+3)
    g.button(x,y,2,R)

def reactor(g,c=N):
    g.dome(0,32,12,D)
    g.dome(0,32,11,c)
    g.disk(0,32,9,9,K)
    for a in range(12):
        x=round(cos(pi*a/6)*10)
        y=32+round(sin(pi*a/6)*10)
        g.p(x,y,c+6 if a%3 else G+6)
    g.im.paste(core(0),(40,25))

def carrier():
    g=Hull(95,65)
    # Lower keel, catamaran hulls, outboard engine pods and shutters.
    g.poly(N+1,(-45,19),(-34,9),(-16,11),(0,4),(0,54),(-15,51),(-46,36))
    g.poly(B+3,(-45,22),(-34,10),(-29,15),(-29,28),(-45,32))
    g.line(B+5,(-45,22),(-34,10),(-29,15))
    g.line(B+6,(-45,23),(-34,11))
    g.line(G+5,(-44,26),(-34,16))
    g.line(S+6,(-45,34),(-20,30))
    g.line(N+3,(-45,35),(-21,43))
    for x,y in [(-41,16),(-34,11),(-11,5)]:
        g.cylinder(x,y,2,23,N)
        g.box(x-2,y,x+2,y+1,S+4)
        g.vent(x-1,y+4,3,10)
        g.box(x-1,y+2,x+1,y+2,C+5)
        g.cylinder(x,y+19,1,8,S)
        g.box(x-1,y+24,x+1,y+24,S+1)
    g.cylinder(-20,6,6,47,N)
    g.box(-24,3,-16,7,N+2)
    g.box(-23,2,-17,4,C+3)
    g.box(-22,2,-18,2,C+6)
    for x in (-27,-13):
        g.cylinder(x,10,1,39,S)
        for y in range(13,48,7):
            g.box(x-1,y,x+1,y,N+1)
            g.p(x,y-1,R+5)
    cannon(g,-18,41,17)
    cannon(g,-24,39,16)
    # Long flight deck and runway numerals
    g.poly(N+5,(-26,9),(-23,6),(-17,6),(-14,9),(-14,47),(-17,51),(-24,51),(-26,47))
    g.box(-25,9,-15,47,N+2)
    g.box(-24,8,-16,48,N+3)
    for x in (-24,-16):
        g.box(x,9,x,46,N+5)
        g.box(x,16,x,21,G+5)
        g.box(x,40,x,44,G+5)
    for y in range(10,43,5):
        g.box(-20,y,-20,y+2,S+6)
    for y in (10,44):
        g.line(S+6,(-23,y+3),(-20,y),(-17,y+3))
    for y in (25,27,29):g.box(-23,y,-17,y,N+2)
    g.vent(-23,31,7,5)
    g.line(R+5,(-23,49),(-17,49))
    turret_at(g,-35,31,B,5)
    g.poly(S+1,(-11,16),(0,4),(0,61),(-6,55),(-12,47))
    g.line(S+5,(-11,16),(-7,9),(0,7))
    g.poly(B+3,(-9,17),(0,9),(0,60),(-6,54),(-10,45))
    g.line(B+5,(-9,17),(-9,45),(-6,54))
    g.line(S+6,(-8,18),(-8,45),(-6,51))
    g.line(G+5,(-6,51),(0,56))
    g.reflect()
    g.cylinder(0,7,4,49,N)
    g.vent(-3,10,7,7)
    g.box(-5,17,5,18,D+1)
    g.box(-4,17,4,17,C+5)
    g.box(-3,47,3,48,S+1)
    g.box(-2,47,2,47,R+5)
    g.box(-2,53,2,56,S+6)
    reactor(g,B)
    return g.rim()

def insect():
    g=Hull(95,65)
    # Overlapping scythe legs. The long upturned prongs make a different
    # silhouette even from the top of the screen.
    for x,y,u,v,w,z in [(-8,18,-27,13,-42,3),(-10,27,-35,18,-46,35),
                          (-11,31,-32,33,-43,52),(-11,37,-28,47,-20,63)]:
        g.line(K,(x,y),(u,v),(w,z))
        g.poly(A+1,(x,y-3),(u,v-3),(u,v+4),(x,y+4))
        g.line(A+4,(x,y-2),(u,v-2))
        g.poly(L+3,(u-2,v),(u+3,v),(w,z))
        g.line(L+6,(u-2,v),(w,z))
        g.line(L+1,(u+3,v),(w,z))
        g.dome(u,v,5,T)
        g.button(u,v,2,G)
    g.poly(T+1,(-36,5),(-30,9),(-9,9),(-3,15),(-9,31),(-35,26))
    g.poly(L+3,(-36,5),(-29,10),(-11,11),(-5,15),(-18,24),(-33,21))
    g.line(L+6,(-36,5),(-29,10),(-12,11),(-7,14))
    g.line(L+5,(-34,9),(-29,12),(-14,13))
    g.line(L+2,(-34,13),(-22,19),(-15,18))
    g.line(G+6,(-34,14),(-22,20),(-15,19))
    for x,y in [(-30,17),(-27,19),(-24,20)]:
        g.line(T+1,(x,y),(x+1,y+3))
    g.poly(L+2,(-31,30),(-17,21),(-6,24),(-7,40),(-17,46),(-30,46))
    g.line(T+1,(-30,31),(-27,43),(-15,41))
    g.line(L+5,(-31,30),(-17,21),(-6,24))
    g.line(L+5,(-31,34),(-28,43),(-21,42))
    g.line(G+5,(-31,36),(-28,45),(-18,44))
    g.dome(-21,31,8,L)
    g.dome(-21,31,5,T)
    g.button(-21,31,3,F)
    # Mandibles and sickles
    g.poly(T+1,(-17,38),(-8,42),(-9,53),(-6,61),(-16,53))
    g.line(G+5,(-16,43),(-13,53),(-6,61))
    g.line(G+7,(-16,45),(-12,53),(-7,59))
    g.line(L+3,(-13,45),(-10,51),(-9,55))
    g.reflect()
    for y,r in [(8,6),(13,8),(19,10),(25,12)]:
        g.dome(0,y,r,D)
        g.dome(0,y,r-1,L)
        g.line(L+2,(-r+2,y),(0,y-4),(r-2,y))
        g.line(G+6,(-r+2,y+1),(0,y-3),(r-2,y+1))
    g.dome(0,44,10,T)
    g.dome(0,45,8,L)
    for x in (-5,5):g.button(x,46,3,P)
    g.line(T+1,(-2,49),(0,52),(2,49))
    reactor(g,T)
    return g.rim()

def tank():
    g=Hull(95,65)
    g.poly(D+1,(-45,17),(-28,14),(-17,7),(0,4),(0,55),(-23,53),(-45,48))
    g.box(-43,20,-29,43,A+2)
    for x,y,h in [(-39,11,43),(-27,4,55),(-14,7,44)]:
        g.box(x-6,y,x+6,y+h,K)
        g.box(x-4,y-1,x+4,y+h+1,D+2)
        for t in range(y+1,y+h,4):
            g.box(x-5,t,x+5,t+2,D+3)
            g.box(x-4,t,x+4,t,D+5)
            g.box(x-4,t+2,x+4,t+2,D+2)
            g.p(x-3,t,D+6);g.p(x+3,t,D+6)
    g.poly(A+3,(-46,21),(-41,15),(-32,15),(-32,46),(-44,46),(-46,42))
    g.line(A+6,(-46,21),(-41,15),(-33,15))
    g.line(A+1,(-45,21),(-33,21))
    g.line(A+5,(-45,22),(-33,22))
    for y in (25,29,33,37):
        g.line(G+5,(-45,y),(-42,y-2))
        g.line(A+1,(-45,y+1),(-42,y-1))
    g.cylinder(-27,11,5,38,A)
    g.box(-31,14,-23,15,R+3)
    g.vent(-30,18,7,13,A)
    g.box(-31,34,-23,34,A+1)
    for x in (-29,-25):cannon(g,x,38,14)
    turret_at(g,-27,37,A,6)
    turret_at(g,-37,27,A,5)
    g.cylinder(-14,7,4,43,A)
    g.vent(-16,10,5,11)
    g.box(-18,24,-10,24,G+6)
    g.box(-18,25,-10,25,A+1)
    g.box(-18,27,-10,27,A+1)
    g.cylinder(-13,36,3,27,S)
    g.box(-16,54,-10,55,N+1)
    g.box(-16,56,-10,56,S+6)
    g.box(-15,61,-11,62,K)
    g.cylinder(-13,32,4,13,A)
    g.box(-17,40,-9,41,D+1)
    g.box(-17,42,-9,43,G+5)
    g.box(-8,11,0,53,A+2)
    g.reflect()
    g.cylinder(0,8,6,43,A)
    g.vent(-4,10,9,8)
    for y in (19,45,49):
        g.box(-6,y,6,y,A+1)
        g.box(-5,y+1,5,y+1,A+6)
    g.box(-3,46,3,47,K)
    g.box(-2,46,2,46,R+5)
    reactor(g,A)
    return g.rim()

def moth():
    g=Hull(95,65)
    g.poly(V+1,(-46,2),(-24,6),(-10,17),(-8,24),(-13,35),(-43,29))
    g.poly(V+2,(-19,35),(-40,37),(-33,48),(-16,59),(-18,46),(-6,39))
    g.line(V+6,(-46,2),(-24,6),(-10,17))
    g.line(V+4,(-46,2),(-43,29),(-13,35))
    g.line(P+5,(-44,4),(-27,7),(-13,18))
    g.poly(V+3,(-41,8),(-29,12),(-15,23),(-15,28),(-35,23))
    g.poly(V+4,(-41,8),(-30,12),(-21,19),(-35,15))
    g.line(V+6,(-41,8),(-29,12),(-15,23))
    g.line(V+5,(-41,8),(-35,23),(-15,28))
    g.line(V+3,(-45,9),(-39,24),(-22,31))
    g.line(C+4,(-44,18),(-40,26),(-23,32))
    g.line(P+5,(-39,37),(-21,35),(-13,39))
    g.line(V+6,(-39,38),(-35,44),(-17,58))
    g.poly(V+4,(-34,40),(-16,38),(-22,46),(-20,52))
    g.line(C+5,(-32,41),(-23,43),(-21,40))
    g.line(V+1,(-34,40),(-24,45),(-20,52))
    g.dome(-26,23,7,V)
    g.dome(-26,23,5,D)
    g.button(-26,23,3,T)
    for x,y in [(-40,28),(-37,29),(-34,30),(-30,43),(-27,45),(-24,47)]:
        g.p(x,y,P+6)
    # Segmented swept arms
    g.cylinder(-12,19,2,28,V)
    for y in range(20,44,4):g.box(-14,y,-10,y,V+1)
    g.line(P+6,(-12,21),(-12,32))
    g.poly(V+3,(-14,4),(-3,14),(-1,31),(-9,25))
    g.line(C+6,(-14,4),(-3,14),(-1,31))
    g.line(P+4,(-13,6),(-9,19))
    g.line(P+4,(-11,46),(-9,53),(-4,57))
    g.reflect()
    g.cylinder(0,13,5,39,V)
    g.dome(0,19,7,V)
    g.button(0,19,3,T)
    for y in range(44,51,3):
        g.line(V+1,(-5,y-1),(0,y+1),(5,y-1))
        g.line(V+6,(-5,y),(0,y+2),(5,y))
    g.poly(V+4,(-5,51),(0,63),(5,51))
    g.line(C+5,(0,53),(0,62))
    reactor(g,V)
    return g.rim()

def dreadnought():
    g=Hull(95,65)
    g.poly(D+1,(-46,30),(-37,14),(-23,17),(-12,8),(0,4),(0,59),(-26,46),(-40,44))
    # Hot drive bells
    for x,y in [(-37,16),(-26,6),(-13,8)]:
        g.cylinder(x,y,4,24,D)
        for v in (y+2,y+5,y+9):
            g.box(x-4,v,x+4,v,N+1)
            g.box(x-3,v+1,x+3,v+1,S+3)
        g.box(x-3,y-1,x+3,y+1,F+4)
        g.box(x-2,y-2,x+2,y,G+6)
    g.poly(N+2,(-46,29),(-41,21),(-31,19),(-34,39),(-44,46))
    g.line(S+6,(-46,29),(-41,21),(-31,19))
    g.line(S+4,(-46,29),(-44,46),(-34,39))
    g.line(R+5,(-44,30),(-40,24),(-31,22))
    g.line(N+4,(-43,31),(-40,26),(-31,23))
    g.line(N+1,(-43,34),(-37,29),(-32,28))
    g.vent(-41,33,5,7)
    g.cylinder(-29,15,5,35,S)
    g.box(-34,16,-24,16,S+1)
    g.box(-34,20,-24,21,N+1)
    g.box(-34,22,-24,23,R+4)
    g.box(-34,36,-24,36,S+1)
    g.box(-34,39,-24,39,S+2)
    g.vent(-31,26,5,7)
    g.cylinder(-29,44,3,11,D)
    g.box(-30,45,-28,51,R+4)
    g.box(-29,45,-29,50,G+6)
    g.cylinder(-19,13,2,28,D)
    for y in range(15,36,3):g.box(-21,y,-17,y,N+1)
    for x in (-19,-14):cannon(g,x,36,21)
    turret_at(g,-16,34,N,7)
    g.poly(S+3,(-11,14),(-4,3),(0,3),(0,59),(-8,54),(-11,42))
    g.line(S+6,(-11,14),(-4,3),(0,3))
    g.line(S+5,(-10,16),(-6,10),(-5,23))
    g.line(N+1,(-10,23),(-6,15),(-5,23))
    g.line(R+5,(-10,20),(-6,12))
    g.line(S+1,(-10,44),(-5,47),(-5,55))
    g.line(S+6,(-10,45),(-6,48),(-6,54))
    g.reflect()
    g.cylinder(0,4,4,58,D)
    g.vent(-3,8,7,11)
    g.box(-3,20,3,21,R+4)
    g.box(-2,20,2,20,R+6)
    g.box(-3,46,3,61,K)
    g.box(-2,47,2,60,R+4)
    g.box(-1,48,1,59,F+5)
    g.box(0,48,0,58,G+6)
    reactor(g,S)
    return g.rim()

def phoenix():
    g=Hull(95,65)
    # Halo of solar fire under the wings
    for r,c in [(28,R+3),(27,G+6),(26,F+4),(24,G+5)]:
        g.d.ellipse((47-r,32-r,47+r,32+r),outline=c)
    for a in range(16):
        t=a*pi/8
        x=round(cos(t)*26)
        y=32+round(sin(t)*26)
        g.dome(x,y,2,G)
    # Layers of gilded flight feathers
    wing=[(-15,33,-27,61),(-19,31,-37,54),(-23,28,-43,46),(-25,23,-46,36),
          (-23,22,-46,25),(-20,21,-45,14),(-17,23,-40,4),(-15,24,-31,1)]
    for j,(x,y,u,v) in enumerate(wing):
        dy=round(4*(v-y)/24)
        dx=round(4*(u-x)/24)
        m=(x+u)//2;n=(y+v)//2
        g.poly(R+1,(x+6,y),(x+dy,y-dx),(m+dy,n-dx),(u,v),(m-dy,n+dx),(x-dy,y+dx))
        g.poly(R+4,(x,y),(m+dy,n-dx),(u,v),(m-dy,n+dx))
        g.poly(F+5,(x,y),(m-dy,n+dx),(u,v))
        g.line(G+6,(x,y),(m-dy,n+dx),(u,v))
        g.line(G+5,(m,n),(u,v))
        g.line(R+2,(m+dy,n-dx),(u,v))
    g.poly(R+2,(-34,10),(-20,17),(-8,29),(-14,43),(-32,33))
    g.line(G+6,(-34,10),(-20,17),(-8,29))
    g.line(R+5,(-31,14),(-20,19),(-10,29))
    g.line(G+5,(-32,16),(-27,28),(-14,40))
    g.line(R+4,(-33,17),(-30,31),(-14,43))
    g.dome(-20,28,9,R)
    g.dome(-20,28,7,G)
    g.dome(-20,28,5,D)
    g.button(-20,28,3,C)
    # Crest and tail quills
    g.poly(G+3,(-16,3),(-4,14),(0,24),(-10,20))
    g.line(G+7,(-16,3),(-4,14),(0,24))
    g.line(R+4,(-14,8),(-9,17),(-4,21))
    g.poly(G+3,(-16,39),(-6,34),(0,42),(-18,61),(-13,45))
    g.line(G+6,(-16,39),(-12,45),(-18,61))
    g.line(R+4,(-13,46),(-17,58),(-6,44))
    g.line(G+6,(-8,46),(-11,61),(-3,47))
    g.reflect()
    g.poly(R+3,(0,1),(-7,17),(0,31),(7,17))
    g.line(G+6,(-6,17),(0,1),(6,17))
    g.line(G+5,(0,5),(0,18))
    g.dome(0,19,7,G)
    g.button(0,19,4,P)
    g.dome(0,43,9,R)
    for x in (-5,5):g.button(x,46,3,G)
    g.poly(G+4,(-5,47),(0,63),(5,47),(0,43))
    g.line(G+7,(-5,47),(0,43),(5,47))
    g.line(G+6,(0,44),(0,62))
    reactor(g,G)
    return g.rim()

# Sector II/VI: jointed carapaces, energy lenses and cutting mandibles.
def beetle():
    g=Hull(19,17)
    g.poly(T+2,(-8,2),(-2,6),(-4,11),(-7,10))
    g.line(T+6,(-8,2),(-3,6))
    g.line(T+4,(-8,4),(-3,8))
    g.line(G+5,(-7,8),(-4,10))
    g.line(L+6,(-6,12),(-3,10),(-2,15))
    g.reflect()
    g.dome(0,7,5,T)
    g.dome(0,7,4,L)
    g.button(0,8,3,P)
    return g.rim()

def wasp():
    g=Hull(25,19)
    g.poly(V+3,(-11,3),(-6,2),(-2,7),(-2,12),(-6,12),(-11,15))
    g.line(V+6,(-11,3),(-6,2),(-2,7))
    g.line(P+5,(-10,4),(-5,7))
    g.line(V+1,(-11,9),(-5,9))
    g.line(C+5,(-11,10),(-5,10))
    g.line(V+5,(-11,14),(-6,11))
    g.reflect()
    g.poly(V+5,(-3,10),(0,17),(3,10))
    for y,r in [(5,3),(8,4),(11,4)]:
        g.dome(0,y,r,T)
    g.button(0,11,2,G)
    return g.rim()

def hornet():
    g=Hull(17,17)
    g.line(G+5,(-6,1),(-3,7),(-7,13))
    g.poly(F+3,(-6,1),(-2,4),(-2,9),(-6,13),(-4,7))
    g.line(G+6,(-6,1),(-2,4))
    g.reflect()
    g.dome(0,5,3,G)
    g.dome(0,9,4,H)
    g.line(G+6,(0,11),(0,15))
    g.button(0,9,2,T)
    return g.rim()

def queen():
    g=Hull(37,27)
    for x,y in [(-15,1),(-17,12),(-15,21)]:
        g.poly(V+2,(-2,8),(x,y),(x+3,y+4),(-2,15))
        g.line(V+6,(x,y),(-5,12))
    g.poly(T+3,(-15,5),(-4,8),(-1,13),(-4,19),(-14,16))
    g.line(T+6,(-15,5),(-4,8),(-1,13))
    g.line(T+1,(-15,10),(-4,13))
    g.line(G+5,(-14,11),(-4,14))
    g.dome(-10,12,5,T)
    g.button(-10,12,3,P)
    g.line(T+6,(-9,16),(-8,21),(-4,25))
    g.line(T+3,(-8,16),(-7,21),(-4,25))
    g.reflect()
    for y,r in [(5,4),(9,5),(13,6)]:
        g.dome(0,y,r,D)
        g.dome(0,y,r-1,V)
        g.line(V+1,(-r+2,y+1),(0,y-1),(r-2,y+1))
        g.p(0,y,G+5)
    g.dome(0,17,5,T)
    g.button(0,17,3,G)
    return g.rim()

def bud():
    g=Hull(23,23)
    for a in range(6):
        x=round(cos(a*pi/3)*8)
        y=round(sin(a*pi/3)*8)+10
        g.dome(x,y,3,T)
        g.button(x,y,1,L)
    g.dome(0,10,8,L)
    g.dome(0,10,6,D)
    g.cylinder(0,14,2,8,T)
    g.box(-2,18,2,18,T+1)
    g.button(0,10,4,P)
    return g.rim()

def spore():
    g=Hull(19,19)
    for a in range(8):
        x=round(cos(a*pi/4)*8)
        y=round(sin(a*pi/4)*8)
        g.poly(L+4,(x,9+y),(-y//3,9+x//3),(y//3,9-x//3))
        g.line(L+6,(0,9),(x,9+y))
    g.dome(0,9,5,T)
    g.button(0,9,3,G)
    return g.rim()

def mantis():
    g=Hull(39,31)
    g.poly(L+2,(-17,1),(-11,6),(-2,8),(-2,16),(-15,12))
    g.line(L+6,(-17,1),(-11,6),(-2,8))
    g.line(G+5,(-16,5),(-12,9),(-5,11))
    g.poly(T+2,(-18,14),(-11,10),(-3,16),(-11,20),(-15,19),(-7,29),(-15,25))
    g.line(T+6,(-18,14),(-11,10),(-3,16))
    g.line(T+4,(-18,15),(-14,23),(-7,29))
    g.line(G+5,(-15,19),(-7,29))
    g.dome(-10,16,5,T)
    g.button(-10,16,3,F)
    g.line(L+5,(-5,18),(-6,22),(-3,26))
    g.reflect()
    for y,r in [(6,4),(10,5),(14,6),(17,6)]:
        g.dome(0,y,r,T)
        g.dome(0,y,r-1,L)
        g.line(L+2,(-r+2,y+2),(0,y),(r-2,y+2))
    g.button(0,17,4,P)
    return g.rim()

def scarab():
    g=Hull(63,43)
    for u,v,x,y in [(-19,7,-29,2),(-21,14,-30,19),(-21,24,-28,35),(-14,29,-11,41)]:
        g.poly(T+2,(-4,16),(u-2,v),(x,y),(u+2,v+2),(-4,24))
        g.line(T+5,(-4,16),(u,v-2),(x,y))
        g.line(G+5,(u,v),(x,y))
        g.dome(u,v,3,G)
    g.poly(V+2,(-27,6),(-13,10),(-4,16),(-8,29),(-22,31))
    g.line(V+6,(-27,6),(-13,10),(-4,16))
    g.line(P+5,(-26,8),(-12,14),(-6,19))
    g.line(V+4,(-26,11),(-20,27),(-9,28))
    g.line(C+5,(-25,18),(-21,29),(-12,30))
    g.dome(-16,21,8,V)
    g.dome(-16,21,6,T)
    g.button(-16,21,4,G)
    g.line(G+5,(-11,27),(-10,34),(-4,41))
    g.line(G+7,(-10,27),(-9,34),(-4,41))
    g.reflect()
    for y,r in [(6,5),(10,7),(15,8),(20,9)]:
        g.dome(0,y,r,D)
        g.dome(0,y,r-1,T)
        g.line(T+2,(-r+2,y+2),(0,y-2),(r-2,y+2))
        g.line(G+5,(-r+2,y+3),(0,y-1),(r-2,y+3))
    g.dome(0,29,8,V)
    for x in (-4,4):g.button(x,30,2,C)
    g.dome(0,20,7,D)
    g.button(0,20,5,P)
    return g.rim()

# Sector III/V: segmented plating, safety markings and exposed machinery.
def scout():
    g=Hull(19,17)
    g.poly(A+2,(-8,6),(-4,3),(0,7),(0,12),(-7,11))
    g.line(A+5,(-8,6),(-4,3),(0,7))
    g.cylinder(-6,3,1,10,H)
    g.box(-7,5,-5,5,G+5)
    g.box(-7,9,-5,9,K)
    g.reflect()
    g.cylinder(0,2,2,13,A)
    g.box(-2,3,2,3,S+1)
    g.button(0,9,3,C)
    return g.rim()

def raider():
    g=Hull(25,19)
    g.poly(S+3,(-11,9),(-6,6),(-4,2),(0,5),(0,13),(-11,13))
    g.line(S+6,(-11,9),(-6,6),(-4,2))
    g.line(R+4,(-11,11),(-4,8))
    g.line(S+1,(-10,13),(-3,12))
    g.cylinder(-6,2,1,13,S)
    g.box(-7,6,-5,7,R+4)
    g.box(-7,10,-5,10,N+1)
    g.reflect()
    g.cylinder(0,4,2,13,H)
    g.vent(-1,5,3,4)
    g.button(0,11,2,F)
    return g.rim()

def torpedo():
    g=Hull(17,17)
    g.poly(F+3,(-7,2),(-4,3),(-1,7),(-1,15),(-7,7))
    g.line(G+6,(-7,2),(-2,7))
    g.line(F+1,(-7,6),(-2,11))
    g.reflect()
    g.cylinder(0,3,2,10,S)
    g.box(-2,5,2,5,G+5)
    g.box(-1,9,1,10,C+3)
    g.line(S+6,(-2,12),(0,15),(2,12))
    return g.rim()

def trawler():
    g=Hull(37,27)
    g.poly(A+2,(-17,12),(-14,4),(-6,5),(0,8),(0,22),(-17,18))
    g.line(A+6,(-17,12),(-14,4),(-6,5),(0,8))
    g.line(A+4,(-16,14),(-14,8),(-6,8))
    g.line(G+5,(-16,16),(-6,12))
    g.line(A+1,(-17,18),(-7,17))
    g.cylinder(-10,2,3,19,A)
    g.box(-12,1,-8,2,F+5)
    g.vent(-12,5,5,7,A)
    g.box(-13,14,-7,15,G+5)
    g.cylinder(-10,18,1,7,S)
    g.box(-11,22,-9,22,S+1)
    g.reflect()
    g.cylinder(0,5,5,16,A)
    g.vent(-3,7,7,6)
    g.dome(0,17,6,N)
    g.button(0,17,4,F)
    return g.rim()

def bunker():
    g=Hull(23,23)
    for x in (-8,8):
        g.cylinder(x,2,2,17,D)
        for y in range(3,18,3):
            g.box(x-2,y,x+2,y,S+4)
    g.cylinder(0,3,6,15,H)
    g.vent(-4,4,9,5)
    g.cylinder(0,12,2,10,S)
    g.box(-2,18,2,18,D+1)
    g.dome(0,11,6,A)
    g.button(0,11,3,F)
    return g.rim()

def charge():
    g=Hull(19,19)
    g.box(-8,6,8,12,D+2)
    g.box(-3,1,3,17,D+2)
    for x in (-6,6):
        g.box(x-1,7,x+1,11,G+5)
        g.box(-2,x+8,2,x+10,G+5)
    g.dome(0,9,6,S)
    g.button(0,9,4,R)
    return g.rim()

def vanguard():
    g=Hull(39,31)
    g.poly(S+2,(-18,10),(-11,3),(-5,6),(0,4),(0,22),(-17,25))
    g.line(S+6,(-18,10),(-11,3),(-5,6))
    g.line(S+4,(-18,12),(-11,5),(-5,8))
    g.line(R+4,(-18,15),(-11,8),(-6,10))
    g.line(S+1,(-18,18),(-8,14))
    g.line(S+4,(-18,19),(-8,15))
    g.vent(-16,19,4,4)
    g.cylinder(-9,5,2,18,H)
    g.box(-11,7,-7,8,G+5)
    g.box(-11,12,-7,12,S+1)
    g.cylinder(-9,19,1,9,S)
    g.box(-10,25,-8,25,K)
    g.reflect()
    g.cylinder(0,2,5,22,S)
    g.vent(-3,5,7,7)
    g.box(-5,13,5,14,R+4)
    g.dome(0,20,6,H)
    g.button(0,20,4,C)
    return g.rim()

def colossus():
    g=Hull(63,43)
    g.poly(A+2,(-30,15),(-23,7),(-8,9),(0,6),(0,35),(-30,27))
    g.line(A+6,(-30,15),(-23,7),(-8,9))
    g.line(A+4,(-30,17),(-22,10),(-9,12))
    g.line(G+5,(-30,22),(-24,15))
    g.line(A+1,(-30,25),(-24,18))
    g.cylinder(-20,3,5,29,A)
    g.box(-24,2,-16,4,F+4)
    g.box(-23,2,-17,2,G+6)
    g.vent(-23,7,7,10,A)
    g.box(-25,19,-15,20,G+5)
    cannon(g,-21,23,15)
    g.cylinder(-11,6,2,27,S)
    for y in range(8,30,5):
        g.box(-13,y,-9,y,N+1)
    g.cylinder(-5,8,2,31,H)
    g.reflect()
    g.cylinder(0,4,6,35,A)
    g.vent(-4,7,9,7,A)
    g.box(-6,30,6,31,G+5)
    g.box(-6,33,6,33,A+1)
    g.box(-4,38,4,40,S+1)
    for x in (-14,14):turret_at(g,x,23,S,5)
    g.dome(0,20,9,D)
    g.dome(0,20,8,H)
    g.button(0,20,5,C)
    return g.rim()

def encode(img):
    out=bytearray(img.size)
    for y in range(img.height):
        row=img.crop((0,y,img.width,y+1)).tobytes()
        x=0
        while x<len(row):
            if not row[x]:
                x+=1
                continue
            start=x
            while x<len(row) and row[x]:x+=1
            out.extend((start,x-start))
            out.extend(row[start:x])
        out.append(255)
    return out

def bank(filename,imgs):
    index=bytearray()
    buf=bytearray()
    for img in imgs:
        index.extend(pack('<H',len(imgs)*2+len(buf)))
        buf.extend(encode(img))
    assert len(index)+len(buf)<=64000
    Path('dist',filename).write_bytes(index+buf)

def sheet(actors,bosses):
    img=Image.new('RGB',(384,342),'#25314e')
    def place(item,x,y):
        img.paste(item,(x,y),item.point(lambda i:255 if i else 0,mode='L'))
    for row,y in [(actors[:14],25),(actors[40:48],73),(actors[48:56],121),
                  (actors[14:28],158),(actors[28:40],188)]:
        gap=(384-sum(item.width for item in row))/(len(row)+1)
        x=gap
        for item in row:
            place(item,round(x),y-item.height//2)
            x+=item.width+gap
    for i,item in enumerate(bosses):
        place(item,17+128*(i%3),206+67*(i//3))
    img.resize((1536,1368),Image.Resampling.NEAREST).save('build/sprites.png')

def shadow(img):
    # Dropped scanlines suggest a translucent shadow without a read/modify/write
    # blitter or a second palette lookup on the 386.
    out=Image.new('P',img.size)
    for y in range(0,img.height,2):
        for x in range(img.width):
            if img.getpixel((x,y)): out.putpixel((x,y),1)
    return out

def rail(phase):
    g=Hull(17,92)
    for y in range(92):
        edge=6+int(2*sin(y*pi/23+phase*pi))
        g.box(-edge,y,edge,y,R+3)
        g.box(1-edge,y,edge-1,y,F+4)
        g.box(-3,y,3,y,F+6)
        g.box(-1,y,1,y,W)
    return g.im

def trail(mode):
    g=Hull(5,19)
    for y in range(19):
        if mode==0:
            g.box(-1,y,1,y,26 if y<11 else 25)
            g.p(0,y,C+5-y//4)
        else:
            g.p(0,y,C+6-y//3)
            if y<12:
                g.p(-1,y,B+4-y//4)
                g.p(1,y,B+4-y//4)
    return g.im

def main():
    write_palette()
    actors=[]
    header=['/* Generated by tools/sprites.py */','#ifndef ART_H','#define ART_H']
    def add(name,imgs):
        header.append('#define S_'+name+' '+str(len(actors)))
        actors.extend(imgs)
    add('PLAYER',map(player,range(3)))
    add('JET',map(jet,range(2)))
    add('POD',[pod()])
    add('ENEMY',[drone(),fighter(),dart(),bomber(),turret(),mine(),elite(),midboss()])
    add('SHOT',map(shot,range(3)))
    add('BULLET',map(bullet,range(3)))
    add('MISSILE',[missile()])
    add('ITEM',map(item,range(7)))
    add('BOOM',map(boom,range(6)))
    add('SPARK',map(spark,range(3)))
    add('GEM',[gem()])
    add('CORE',map(core,range(2)))
    add('ENEMY1',[beetle(),wasp(),hornet(),queen(),bud(),spore(),mantis(),scarab()])
    add('ENEMY2',[scout(),raider(),torpedo(),trawler(),bunker(),charge(),vanguard(),colossus()])
    assert len(actors)<=64  # TYPE.PAK occupies 64..127
    header.append('#define S_BOSS0 128')
    bosses=[carrier(),insect(),tank(),moth(),dreadnought(),phoenix()]
    header.extend(['#define S_SHADE 134','#define S_RAIL 149','#define S_TRAIL 151'])
    fx=[shadow(i) for i in bosses+[actors[0]]+actors[6:14]]
    fx.extend([rail(0),rail(1),trail(0),trail(1)])
    Path('game/art.h').write_text('\n'.join(header+['#endif','']))
    bank('ACTOR.PAK',actors)
    bank('BOSS.PAK',bosses+fx)
    sheet(actors,bosses)

if __name__=='__main__':
    main()
