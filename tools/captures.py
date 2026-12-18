from pathlib import Path
from PIL import Image
import sys
folder=Path(sys.argv[1] if len(sys.argv)>1 else 'build/check')
out=Path(sys.argv[2] if len(sys.argv)>2 else 'build')
out.mkdir(exist_ok=True,parents=True)
for file in sorted(folder.glob('*.RAW')):
    raw=file.read_bytes()
    if len(raw)!=64768: continue
    img=Image.frombytes('P',(320,200),raw[768:])
    img.putpalette(bytes(round(v*255/63) for v in raw[:768]))
    img.resize((960,600), Image.Resampling.NEAREST).save(out/(file.stem.lower()+'.png'))
