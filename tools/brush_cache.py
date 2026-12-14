"""CPU custom brush: high nibble first, fixed 32-byte row, 2048-byte cache."""
def pack(rows,key=0,initial=None):
    raw=bytearray(initial if initial is not None else bytes(2048))
    assert len(raw)==2048
    for y,row in enumerate(rows):
        for x in range(0,len(row),2):
            raw[y*32+x//2]=(row[x]<<4)|(row[x+1] if x+1<len(row) else key)
    return raw

def unpack(raw,width,height):
    return [[(raw[y*32+x//2]>>(0 if x&1 else 4))&15 for x in range(width)] for y in range(height)]
