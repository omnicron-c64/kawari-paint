"""Hand-drawn Workbench 1.3-inspired arrow; transparent plus three colors."""
from PIL import Image
ROWS=[
'KKKKKKKKKK......',
'KWWWWWWWWK......',
'KWRRRRRRWK......',
'KWRRRRRWWK......',
'KWRRRRWWKK......',
'KWRRRRRWK.......',
'KWRRRRRWWK......',
'KWRRKKRRWWK.....',
'KWRK.KKRRWWK....',
'KWWK..KKRRWWK...',
'KKKK...KKRRWWK..',
'........KKRRWWK.',
'.........KKRRWWK',
'..........KKRRWK',
'...........KKWWK',
'............KKKK']

def build_pointer(out):
    def plane(chars):
        raw=bytearray()
        for y in range(21):
            bits=''.join('1' if c in chars else '0' for c in (ROWS[y] if y<16 else '.'*16))+('0'*8)
            raw+=int(bits,2).to_bytes(3,'big')
        return bytes(raw)+b'\0'
    (out/'pointer.bin').write_bytes(plane('KR')+plane('K')+plane('W')+plane('R'))
    im=Image.new('RGBA',(24,21))
    for y,row in enumerate(ROWS):
        for x,c in enumerate(row):
            if c!='.':im.putpixel((x,y),{'K':(16,16,24,255),'W':(244,241,223,255),'R':(222,35,18,255)}[c])
    im.resize((240,210),Image.Resampling.NEAREST).save(out/'pointer-preview.png')
