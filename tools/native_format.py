"""Strict, independent host reader/writer for the KWP1 sequential format."""
from binascii import crc_hqx

FIXED=b'KWP1'+bytes([1,2,64,1,200,0,0,125])
SIZE=32066

def encode(pixels,palette,foreground=1,background=0):
    pixels=bytes(pixels);palette=bytes(palette)
    if len(pixels)!=32000 or len(palette)!=48 or any(c>63 for c in palette):raise ValueError('Invalid image or RGB palette')
    if not (0<=foreground<16 and 0<=background<16):raise ValueError('Invalid ink indices')
    body=FIXED+bytes([foreground,background,0,0])+palette+pixels
    return body+crc_hqx(body,0xffff).to_bytes(2,'little')

def decode(raw):
    raw=bytes(raw)
    if len(raw)!=SIZE:raise ValueError('Wrong native file length')
    if raw[:12]!=FIXED or any(raw[14:16]) or raw[12]>15 or raw[13]>15 or any(c>63 for c in raw[16:64]):raise ValueError('Unsupported/invalid header')
    if crc_hqx(raw[:-2],0xffff)!=int.from_bytes(raw[-2:],'little'):raise ValueError('Checksum mismatch')
    return {'foreground':raw[12],'background':raw[13],'palette':raw[16:64],'pixels':raw[64:-2]}
