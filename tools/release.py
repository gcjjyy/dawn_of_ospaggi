"""Package DOS files and sources without player saves, emulators or build caches."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os
os.chdir(Path(__file__).resolve().parents[1])
game=['DAWN.EXE','DEMO.KEY','FONT.TXT','README.TXT','COMMON.BIN',
      'ACTOR.PAK','BOSS.PAK','TYPE.PAK','LOGO.VGA','ROUTE.VGA','TITLE.VGA','ENDING.VGA']
game+=["FACE.PAK"]+[f"RAD{i}.VGA" for i in range(1,8)]
game+=[f'MAP{i}.BIN' for i in range(1,7)]
game+=[f'ST0{i}.OPL' for i in range(8)]
files=[Path('dist',name) for name in game]
assert all(p.is_file() and p.stat().st_size for p in files)
def archive(name,entries):
    archive_path=Path(name)
    temporary=archive_path.with_suffix('.tmp')
    with ZipFile(temporary,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for src,dest in entries:
            z.write(src,dest)
    with ZipFile(temporary,'r') as z:
        assert z.testzip() is None
    temporary.replace(archive_path)
    print(name,archive_path.stat().st_size,'bytes')
archive('DAWN.ZIP',[(p,'DAWN/'+p.name) for p in files])
for folder in ('art','engine','game','tests','tools','media'):
    files+=sorted(p for p in Path(folder).rglob('*') if p.is_file()
                  and p.suffix.lower() not in ('.mp4','.pyc','.err'))
files+=list(map(Path,['README.md','ENGINE.md','build.sh','run.sh','dosbox.conf',
                      'requirements.txt','DOS.TXT','.gitignore','.gitattributes','DAWN.ZIP']))
archive('DAWN-SOURCE.zip',[(p,'dawn_of_ospaggi/'+str(p)) for p in files])
