"""Build English arcade glyphs and the Korean dialogue subset for DOS."""
from pathlib import Path
import struct

# Seven rows, 5 bits per row. Character advance is six pixels.
glyphs={
'0':'0e11131519110e','1':'040c040404040e','2':'0e11010204081f','3':'1e01010e01011e',
'4':'02060a121f0202','5':'1f10101e01011e','6':'0e10101e11110e','7':'1f010204080808',
'8':'0e11110e11110e','9':'0e11110f01010e','A':'0e11111f111111','B':'1e11111e11111e',
'C':'0f10101010100f','D':'1e11111111111e','E':'1f10101e10101f','F':'1f10101e101010',
'G':'0f10101311110f','H':'1111111f111111','I':'0e04040404040e','J':'0702020212120c',
'K':'11121418141211','L':'1010101010101f','M':'111b1515111111','N':'11191915131311',
'O':'0e11111111110e','P':'1e11111e101010','Q':'0e11111115120d','R':'1e11111e141211',
'S':'0f10100e01011e','T':'1f040404040404','U':'1111111111110e','V':'111111110a0a04',
'W':'1111111515150a','X':'11110a040a1111','Y':'11110a04040404','Z':'1f01020408101f',
'.':'00000000000606',':':'00060600060600','-':'0000001f000000','/':'01010204081010',
'<':'02040810080402','>':'08040201020408','!':'04040404040004','+':'0004041f040400',
'?':'0e110102040004','*':'00150e1f0e1500','&':'0c12140815120d',"'":'04040800000000',
'=':'00001f001f0000',',':'00000000040408','(':'02040808080402',')':'08040202020408',
'%':'19190204081313','[':'0e08080808080e',']':'0e02020202020e','|':'04040404040404'}
bits=[bytes.fromhex(glyphs.get(chr(i),'00'*7)) for i in range(32,96)]
assert all(len(b)==7 and max(b)<32 for b in bits)
# SED 16x16 johab, same component tables and 14 scanlines as PC Kid.
font=struct.unpack('>5760H',Path('art/font/HANGUL.FNT').read_bytes())
form=Path('art/font/FORMS.BIN').read_bytes()
def hangul(ch):
    ab,t=divmod(ord(ch)-0xac00,28)
    a,b=divmod(ab,21)
    a+=1;b+=1
    i=(form[62+22*(t!=0)+b]*20+a)*16
    j=(160+form[20*(t!=0)+a]*22+b)*16
    k=(248+form[40+b]*28+t)*16
    rows=[font[i+y]|font[j+y]|font[k+y] for y in range(16)]
    rows[13]|=rows[14]
    return rows[:14]
codes=sorted({c for p in Path('game').glob('*.c') for c in p.read_text() if '가'<=c<='힣'})
def table(rows): return ',\n'.join('    {'+','.join(map(str,row))+'}' for row in rows)
Path('build/glyphs.h').write_text('''/* tools/letters.py */
static const Byte latin[64][7]={
%s
};
static const unsigned syllables[]={%s};
static const unsigned korean[][14]={
%s
};
'''%(table(bits),','.join(str(ord(c)) for c in codes),table(map(hangul,codes))))
# Blit hot HUD labels using white and ice-blue shadowed glyphs.
entries=[]
for rows in bits:
    out=bytearray([6,8])
    for y in range(8):
        line=[0]*6
        for x in range(5):
            if y and rows[y-1]&(16>>x): line[x+1]=1
            if y<7 and rows[y]&(16>>x): line[x]=2 if y<5 else 12
        x=0
        while x<6:
            if not line[x]:
                x+=1;continue
            start=x
            while x<6 and line[x]: x+=1
            out.extend([start,x-start,*line[start:x]])
        out.append(255)
    entries.append(out)
offsets=bytearray()
body=bytearray()
for e in entries:
    offsets.extend(struct.pack('<H',len(entries)*2+len(body)))
    body.extend(e)
Path('dist/TYPE.PAK').write_bytes(offsets+body)
