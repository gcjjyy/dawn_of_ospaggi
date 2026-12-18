"""Compile common interior sprites into direct 386 pixel stores.

One separate 64 KiB code segment keeps room for the game in near code.
Clipped sprites, bosses and large guards still use the PAK interpreter.
"""
from pathlib import Path
import struct

ids = {line.split()[1]:int(line.split()[2]) for line in Path('game/art.h').read_text().splitlines()
       if line.startswith('#define S_')}
def entries(name,first):
    data=Path('dist',name+'.PAK').read_bytes()
    size=struct.unpack_from('<H',data)[0]
    for n in range(size//2):
        p=struct.unpack_from('<H',data,n*2)[0]
        yield first+n,data[p:]

sprites=dict(entries('ACTOR',0))
sprites.update(entries('BOSS',ids['S_BOSS0']))
body=['/* tools/blit.py, Open Watcom 386 tiny sprite routines */']
cases=[]
fast=[0]*384
# Player and normal foe shadows follow the six boss shadows.
ids['S_SMALL_SHADOW']=ids['S_SHADE']+6
for name,count in [('BULLET',3),('GEM',1),('SPARK',3),('JET',2),('SHOT',3),
                   ('TRAIL',2),('MISSILE',1),('POD',1),('CORE',2),
                   ('PLAYER',3),('BOOM',6),('RAIL',2),('SMALL_SHADOW',9),
                   ('ENEMY',7),('ENEMY1',7),('ENEMY2',7),('ITEM',7)]:
    for j in range(count):
        idx=ids['S_'+name]+j
        # Dense indices let Watcom emit a jump table instead of a linear search.
        fast[idx]=len(cases)+1
        src=sprites[idx]
        w,h=src[:2]
        p=2
        body.append('static void ink%d(unsigned seg,unsigned pos);'%idx)
        body.append('#pragma aux ink%d = '%idx+chr(92))
        def emit(s): body.append('    "'+s+'" '+chr(92))
        emit('push es')
        emit('mov es,ax')
        for row in range(h):
            while src[p]!=255:
                x,n=src[p:p+2]
                p+=2
                while n:
                    m=4 if n>=4 else 2 if n>=2 else 1
                    value=int.from_bytes(src[p:p+m],'little')
                    emit('mov %s ptr es:[di+%d],0%Xh'%({4:'dword',2:'word',1:'byte'}[m],row*320+x,value))
                    p+=m
                    n-=m
                    x+=m
            p+=1
        emit('pop es')
        body.append('    parm [ax] [di] modify exact [];')
        cases.append('        case %d: ink%d(seg,pos); return;'%(fast[idx],idx))
body.append('static const Byte compiled[SPRITE_LIMIT]={'+','.join(map(str,fast))+'};')
body.append('''#pragma code_seg("INKCODE","FAR_CODE")
static void __far small_sprite(int id,unsigned seg,unsigned pos)
{
    switch(id){
%s
    }
}
#pragma code_seg()'''%'\n'.join(cases))
Path('build/blit.h').write_text('\n'.join(body)+'\n')
