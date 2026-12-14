"""KBR1 interchange: high-nibble-first pixels and brush-local RGB palette."""
from binascii import crc_hqx

def encode(rows,key=0,handle=0,palette=bytes(48)):
 h=len(rows);w=len(rows[0]) if h else 0;s=(w+1)//2
 if not (0<w<=64 and 0<h<=64 and s*h<=1536 and 0<=key<16 and 0<=handle<5):raise ValueError('Brush limits')
 if len(palette)!=48 or any(v>63 for v in palette):raise ValueError('Palette')
 if any(len(row)!=w or any(v<0 or v>15 for v in row) for row in rows):raise ValueError('Pixels')
 head=b'KBR1'+bytes((1,w,h,key,handle))+(s*h).to_bytes(2,'little')+bytes(5)+palette
 data=bytes((row[x]<<4)|(row[x+1] if x+1<w else key) for row in rows for x in range(0,w,2))
 body=head+data;return body+crc_hqx(body,0xffff).to_bytes(2,'little')
def decode(raw):
 if len(raw)<66 or raw[:5]!=b'KBR1\1':raise ValueError('Header')
 w,h,key,handle=raw[5:9];n=int.from_bytes(raw[9:11],'little');s=(w+1)//2
 if not(0<w<=64 and 0<h<=64 and n==s*h<=1536 and key<16 and handle<5):raise ValueError('Limits')
 if any(raw[11:16]) or any(v>63 for v in raw[16:64]):raise ValueError('Metadata')
 if len(raw)!=66+n or crc_hqx(raw[:-2],0xffff)!=int.from_bytes(raw[-2:],'little'):raise ValueError('Length/CRC')
 data=raw[64:-2];rows=[[(data[y*s+x//2]>>(0 if x&1 else 4))&15 for x in range(w)] for y in range(h)]
 return dict(rows=rows,key=key,handle=handle,palette=raw[16:64])
