"""Build VGA radio scenes with a shared 80-colour portrait palette."""
from pathlib import Path
from struct import pack
from PIL import Image

size = 84
height = 96
ui = Path('dist/COMMON.BIN').read_bytes()[:48]
faces = Image.open('art/ospaggi.png').convert('RGB')
faces = faces.resize((size*2,size*2),Image.Resampling.LANCZOS).quantize(80)
palette = ui + bytes(c//4 for c in faces.getpalette()[:240])
index = bytearray()
data = bytearray()
for i in range(4):
    x,y = i%2*size,i//2*size
    index.extend(pack('<H',8+len(data)))
    data.extend((size,size))
    for row in range(y,y+size):
        data.extend((0,size))
        data.extend(16+n for n in faces.crop((x,row,x+size,row+1)).tobytes())
        data.append(255)
Path('dist/FACE.PAK').write_bytes(index+data)

def scene(n,source):
    sky = source.resize((320,height), Image.Resampling.LANCZOS).quantize(160)
    colors = palette+bytes(c//4 for c in sky.getpalette()[:480])
    pixels = bytes(96+n for n in sky.tobytes())+bytes([1])*(320*(200-height))
    assert len(colors)==768
    Path(f'dist/RAD{n}.VGA').write_bytes(colors+pixels)

for group,name in enumerate(['commA','commB']):
    strips = Image.open('art/'+name+'.png').convert('RGB')
    w,h = strips.size
    for j in range(3):
        scene(1+group*3+j,strips.crop((0,j*h//3+3,w,(j+1)*h//3-3)))
dawn = Image.open('art/ending.png').convert('RGB')
w,h = dawn.size
scene(7,dawn.crop((0,h//4,w,3*h//4)))
