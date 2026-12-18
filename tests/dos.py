"""Check images read back from VGA by DAWN /TEST, not just the input assets."""
from pathlib import Path
import sys

drive = Path(sys.argv[1] if len(sys.argv)>1 else 'build/check')
report = (drive/'RESULT.TXT').read_text().splitlines()
assert report[-1].startswith('PASS '), report[-1]
stages = [list(map(int, row.split())) for row in report[2:-1]]
assert [row[0] for row in stages]==list(range(1,7))
for stage,frames,ticks,late,peak,kills,graze,hits,mid in stages:
    assert frames and ticks and kills and not hits, stage
    assert 0<mid<=frames and late<=frames, stage

def region(pixels,x,y,w,h):
    return b''.join(pixels[j*320+x:j*320+x+w] for j in range(y,y+h))

# The four expressions must actually reach video memory. White dialogue
# pixels on every line also detect a capture made before the typewriter ends.
expressions = set()
messages = set()
for chapter,count in enumerate((3,2,3,3,2,3,3),1):
    background = (drive/f'RAD{chapter}.VGA').read_bytes()
    for page in range(1,count+1):
        name = f'R{chapter}{page}.RAW'
        raw = (drive/name).read_bytes()
        assert len(raw)==64768 and raw[:768]==background[:768],name
        pixels = raw[768:]
        assert region(pixels,0,76,320,18)==region(background[768:],0,76,320,18),name
        portrait = region(pixels,11,106,84,84)
        assert min(portrait)>=16 and max(portrait)<96,name
        expressions.add(portrait)
        for y in (123,142,161):
            assert region(pixels,103,y,206,14).count(2)>20,name
        messages.add(region(pixels,103,123,206,52))
assert len(messages)==19 and len(expressions)==4
if report[0]=='mode full':
    pixels = (drive/'H6.RAW').read_bytes()[768:]
    for i,ink in enumerate((4,4,2)):
        assert region(pixels,286+10*i,28,8,7)==bytes([ink])*56
    frames = sum(row[1] for row in stages)
    seconds = sum(row[2] for row in stages)*4256/1193182
    mid = sum(row[-1] for row in stages)
    print(f'Full updates {frames/seconds:.2f} Hz, including partial updates {(frames+mid)/seconds:.2f} Hz')
print('PASS 19 VGA messages, 4 expressions, 6 no-hit stages with partial updates')
