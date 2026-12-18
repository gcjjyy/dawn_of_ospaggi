from pathlib import Path
from struct import unpack_from
def read(name):
    return Path('dist',name).read_bytes()

for name in ['LOGO','TITLE','ENDING','ROUTE']+[f'RAD{i}' for i in range(1,8)]:
    data=read(name+'.VGA')
    assert len(data)==64768 and max(data[:768])<=63
    assert data[:48]==read('COMMON.BIN')[:48]
    if name.startswith('RAD'):
        assert data[:288]==read('RAD1.VGA')[:288]
        assert min(data[768:768+96*320])>=96
        assert data[768+96*320:]==bytes([1])*(320*104)
assert len(read('COMMON.BIN'))==384
for stage in range(1,7):
    data=read('MAP%d.BIN'%stage)
    assert len(data)==369024 and max(data[:384])<=63
    assert min(data[384:])>=128
    sections=[data[384+i*122880:384+(i+1)*122880] for i in range(3)]
    for section in sections:
        assert sections[0][:1280]==section[:1280]
        assert sections[0][-1280:]==section[-1280:]
for name,count in [('ACTOR',56),('BOSS',25),('TYPE',64),('FACE',4)]:
    data=read(name+'.PAK')
    assert 2*count<len(data)<=64000
    pos=2*count
    for index in range(count):
        assert pos==unpack_from('<H',data,index*2)[0]
        w,h=data[pos:pos+2]
        assert w and h
        if name=="FACE": assert w==h==84
        pos+=2
        for y in range(h):
            end=0
            while data[pos]!=255:
                x,n=data[pos:pos+2]
                assert end<=x and n and x+n<=w
                end=x+n
                pos+=2
                assert 0<min(data[pos:pos+n]) and max(data[pos:pos+n])<128
                if name=="FACE": assert 16<=min(data[pos:pos+n]) and max(data[pos:pos+n])<96
                pos+=n
            pos+=1
    assert pos==len(data)
import re
text=Path('game/radio.c').read_text()
pages=text.split('script[]={')[1].split('};')[0]
lines=re.findall(r'"([^"]+)"',pages)
offsets=list(map(int,text.split('first[]={')[1].split('}')[0].split(',')))
assert len(offsets)==8 and offsets[0]==0 and offsets[-1]*3==len(lines)
assert all(a<b for a,b in zip(offsets,offsets[1:]))
for line in lines:
    assert all(32<=ord(c)<96 or 'a'<=c<='z' or '가'<=c<='힣' for c in line)
    assert sum(6 if c.isascii() else 16 for c in line)<=206,line
print('PASS 11 scenes, 19 messages, 18 scrolling sections, 149 PAK entries')
