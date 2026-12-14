"""Strict, lossless KWP2 layered-project interchange codec.

The native 6502 implementation uses this byte contract. All integers are LE.
Coverage is MSB first, one bit per pixel; pixels are high-nibble first.
"""
from dataclasses import dataclass, field
import struct

PIXELS=32000
MASK=8000
HEADER=256

@dataclass(eq=True)
class Project:
    pixels: list[bytes] = field(default_factory=lambda:[bytes(PIXELS) for _ in range(4)])
    masks: list[bytes] = field(default_factory=lambda:[bytes([255])*MASK]+[bytes(MASK) for _ in range(3)])
    palette: bytes = bytes(48)
    yuv: bytes = bytes(48)
    yuv_present: bool = False
    active: int = 0
    visible: int = 1
    locked: int = 0
    order: bytes = bytes(range(4))
    names: list[bytes] = field(default_factory=lambda:[f'LAYER {i+1}'.encode().ljust(8,b' ') for i in range(4)])
    foreground: int = 1
    background: int = 0
    backdrop: int = 0

    range_index: int = 0
    gradient_mode: int = 0
    shade_mode: int = 0
    cycling: bool = False
    ranges: bytes = bytes((0,15,6,0))*4

    def validate(self):
        if self.range_index not in range(4) or self.gradient_mode not in range(3) or self.shade_mode not in range(2) or self.cycling not in (False,True):raise ValueError('palette settings')
        if len(self.ranges)!=16 or any(not (0<=lo<=hi<16 and 1<=rate<=60 and direction in (0,1)) for lo,hi,rate,direction in zip(*[iter(self.ranges)]*4)):raise ValueError('palette range')
        if len(self.pixels)!=4 or any(len(p)!=PIXELS for p in self.pixels): raise ValueError('pixel length')
        if len(self.masks)!=4 or any(len(p)!=MASK for p in self.masks): raise ValueError('mask length')
        if len(self.palette)!=48 or any(c>63 for c in self.palette): raise ValueError('RGB component')
        if len(self.yuv)!=48: raise ValueError('YUV length')
        if self.active not in range(4) or self.visible not in range(16) or self.locked not in range(16): raise ValueError('layer flags')
        if len(self.order)!=4 or sorted(self.order)!=list(range(4)): raise ValueError('order')
        if len(self.names)!=4 or any(len(n)!=8 or any(c<32 or c>95 for c in n) for n in self.names): raise ValueError('layer names')
        if any(c not in range(16) for c in (self.foreground,self.background,self.backdrop)): raise ValueError('color index')

def crc16(data):
    crc=65535
    for byte in data:
        crc^=byte<<8
        for _ in range(8):crc=((crc<<1)^0x1021)&65535 if crc&32768 else (crc<<1)&65535
    return crc

def pack(data):
    out=bytearray();i=0
    while i<len(data):
        n=1
        while n<128 and i+n<len(data) and data[i+n]==data[i]:n+=1
        if n>=3:
            out.extend((128+n-1,data[i]));i+=n;continue
        start=i;i+=n
        while i<len(data) and i-start<128:
            n=1
            while n<3 and i+n<len(data) and data[i+n]==data[i]:n+=1
            if n>=3:break
            i+=min(n,128-(i-start))
        out.append(i-start-1);out.extend(data[start:i])
    return bytes(out)

def unpack(data, pos, size):
    out=bytearray()
    while len(out)<size:
        if pos>=len(data):raise ValueError('truncated packet')
        control=data[pos];pos+=1;n=(control&127)+1
        if n>size-len(out):raise ValueError('packet exceeds stream')
        take=1 if control&128 else n
        if pos+take>len(data):raise ValueError('truncated packet data')
        out.extend(data[pos:pos+1]*n if control&128 else data[pos:pos+n]);pos+=take
    return bytes(out),pos

def encode(p):
    p.validate();h=bytearray(HEADER)
    h[:16]=b'KWP2'+bytes((2,2))+struct.pack('<HH',320,200)+bytes((4,p.active,p.visible,p.locked,p.foreground,p.background))
    h[16]=p.backdrop;h[17]=int(p.yuv_present);h[18:22]=p.order
    h[24:56]=b''.join(p.names);h[64:112]=p.palette;h[112:160]=p.yuv
    settings=bytes((p.range_index,p.gradient_mode,p.shade_mode,int(p.cycling)))+p.ranges
    if settings!=bytes(4)+bytes((0,15,6,0))*4:h[160:184]=b'PCR1'+settings
    out=h
    for pixels,mask in zip(p.pixels,p.masks):out+=pack(pixels)+pack(mask)
    return bytes(out)+struct.pack('<H',crc16(out))

def decode(data):
    if data[:4]==b'KWP1':return import_kwp1(data)
    if len(data)<258 or data[:11]!=b'KWP2\x02\x02\x40\x01\xc8\x00\x04':raise ValueError('unsupported header')
    if any(data[22:24]+data[56:64]+data[184:256]) or data[17]>1:raise ValueError('reserved header')
    settings=data[160:184]
    if any(settings) and settings[:4]!=b'PCR1':raise ValueError('palette extension')
    if crc16(data[:-2])!=int.from_bytes(data[-2:],'little'):raise ValueError('checksum')
    p=Project(active=data[11],visible=data[12],locked=data[13],foreground=data[14],background=data[15],backdrop=data[16],yuv_present=bool(data[17]),order=data[18:22],names=[data[24+i*8:32+i*8] for i in range(4)],palette=data[64:112],yuv=data[112:160]);pos=HEADER
    if settings[:4]==b'PCR1':p.range_index,p.gradient_mode,p.shade_mode,p.cycling=settings[4:8];p.ranges=settings[8:24]
    for i in range(4):
        p.pixels[i],pos=unpack(data[:-2],pos,PIXELS)
        p.masks[i],pos=unpack(data[:-2],pos,MASK)
    if pos!=len(data)-2:raise ValueError('trailing data')
    p.validate();return p

def composite(p, visible=None):
    p.validate();out=bytearray([p.backdrop*17])*PIXELS
    visible=p.visible if visible is None else visible
    for layer in p.order:
        if not visible&(1<<layer):continue
        for i,mask in enumerate(p.masks[layer]):
            for j in range(4):
                shift=6-j*2;pair=(mask>>shift)&3;k=i*4+j
                if pair==3:out[k]=p.pixels[layer][k]
                elif pair==2:out[k]=(out[k]&15)|(p.pixels[layer][k]&240)
                elif pair==1:out[k]=(out[k]&240)|(p.pixels[layer][k]&15)
    return bytes(out)

def export_kwp1(p):
    p.validate();h=b'KWP1'+bytes((1,2,64,1,200,0,0,125,p.foreground,p.background,0,0))+p.palette
    out=h+composite(p);return out+struct.pack('<H',crc16(out))

def import_kwp1(data):
    if len(data)!=32066 or data[:12]!=b'KWP1\x01\x02\x40\x01\xc8\x00\x00\x7d' or any(data[14:16]):raise ValueError('KWP1 header')
    if crc16(data[:-2])!=int.from_bytes(data[-2:],'little'):raise ValueError('KWP1 checksum')
    p=Project(palette=data[16:64],foreground=data[12],background=data[13]);p.pixels[0]=data[64:-2];p.validate();return p
