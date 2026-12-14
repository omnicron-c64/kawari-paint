"""Execute actual requester and conversion bytes; independent integer oracle."""
import hashlib,json,math
from py65.devices.mpu6502 import MPU
import test as t
from test_geometry import setup

class PaletteCore(t.Memory):
    """Read latch refreshes on address writes; optional RGB/YUV banks."""
    def __init__(self,rgb=True,yuv=True):
        super().__init__(size=512*1024);self.rgb_writable=rgb;self.yuv_writable=yuv;self.palette_latch=0
    def __getitem__(self,a):
        if a==0xd03b and self.enabled and self.ram[0xd03f]&32 and self.ram[0xd03a]==0:
            return self.palette_latch
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        address=self.ram[0xd039]+256*self.ram[0xd03a]
        if a==0xd03b and self.enabled and self.ram[0xd03f]&32:
            if (0x40<=address<0x80 and not self.rgb_writable) or (0xa0<=address<0xd0 and not self.yuv_writable):return
        super().__setitem__(a,v)
        if a in (0xd039,0xd03a) and self.enabled and self.ram[0xd03f]&32:
            address=self.ram[0xd039]+256*self.ram[0xd03a]
            if address<256:self.palette_latch=255 if 0x40<=address<0x80 and not self.rgb_writable else self.overlay[address]

def until(m,label,stop,x=0):
    cpu=MPU(memory=m,pc=t.SYMS[label]);cpu.sp=0xfd;cpu.x=x
    m.ram[0x1fe:0x200]=bytes([0xfe,2])
    for _ in range(1500000):
        if cpu.pc==t.SYMS[stop]:return
        before=cpu.processorCycles;cpu.step();m.tick(cpu.processorCycles-before)
    raise AssertionError((label,stop,'timeout'))

def expected(rgb,black=25):
    r,g,b=rgb;y=(77*r+150*g+29*b+128)//256
    u=abs(b-y)*126//256;v=abs(r-y)*225//256
    low,high=sorted((u,v));angle=round(math.atan((low*64//high)/64)*128/math.pi) if high else 0
    if v>u:angle=64-angle
    if b<y:angle=128-angle
    if r<y:angle=-angle
    mag=math.isqrt(u*u+v*v);amp=min(15,(mag*50+31)//63)
    luma=black+((round(255*(y/63)**0.45)*(63-black)+128)//256)
    return luma,angle%256,amp

def main():
    checks=[]
    for reu in (False,True):
        m=setup(reu,True);t.seed_brush(m,[[2,0,3],[4,5,6]])
        rgb=bytes((i*11+7)%64 for i in range(48))
        for c in range(16):m.overlay[64+4*c:67+4*c]=rgb[c*3:c*3+3]
        m.overlay[0xa0:0xd0]=bytes((i*7+3)&63 for i in range(48))
        original=bytes(m.overlay);doc=t.document(m);brush=t.cache(m)
        t.run(m,'snapshot');history=bytes(m.reu[:t.get(m,'reu_arena_bank')*65536])
        until(m,'palette_editor','pal_loop')
        for slot in range(16):
            t.set_byte(m,'pal_slot',slot)
            for channel,value in enumerate((0,31,63)):
                t.put(m,'pointer_x',96+value*2);until(m,'pal_slider','pal_loop',x=channel)
                assert m.overlay[64+slot*4+channel]==value
            assert tuple(m.overlay[a+slot] for a in (0xa0,0xb0,0xc0))==expected((0,31,63))
        t.run(m,'pal_cancel_key',limit=5000000)
        assert bytes(m.overlay[64:128])==original[64:128]
        assert bytes(m.overlay[0xa0:0xd0])==original[0xa0:0xd0]
        assert t.document(m)==doc and t.cache(m)==brush
        assert bytes(m.reu[:len(history)])==history
        assert t.display(m)==t.composed(m)
        until(m,'palette_editor','pal_loop');t.set_byte(m,'pal_slot',7)
        t.put(m,'pointer_x',222);until(m,'pal_slider','pal_loop',x=0)
        t.run(m,'pal_accept_key',limit=5000000);assert m.overlay[64+28]==63
        t.run(m,'build_file_header');assert m.ram[0xc810+21]==63
        checks.append(f'All 16 live RGB/YUV slots, accept/header persistence, exact RGB/YUV cancel and artwork/brush/history preservation REU={"16MB" if reu else "512KB"}')
    m=setup(False,True);t.run(m,'pal_yuv_probe')
    for rgb in [(r,g,b) for r in (0,1,15,31,47,63) for g in (0,15,31,63) for b in (0,15,31,63)]:
        m.overlay[64:67]=bytes(rgb);t.set_byte(m,'pal_slot',0);t.run(m,'pal_yuv_slot')
        assert tuple(m.overlay[a] for a in (160,176,192))==expected(rgb),(rgb,expected(rgb))
    checks.append('96 RGB vectors match independent YUV/luma/angle/amplitude integer oracle, including neutrals and all quadrants')
    for rgb,yuv in ((False,True),(True,False)):
        m=PaletteCore(rgb,yuv);m.enabled=True;t.run(m,'vram_init');t.run(m,'upload')
        m.overlay[0x80]=32;m.overlay[0xa0:0xd0]=bytes(range(48));original=bytes(m.overlay[0xa0:0xd0])
        shadow=bytes(m.ram[t.SYMS['pal_rgb_shadow']:t.SYMS['pal_rgb_shadow']+64])
        until(m,'palette_editor','pal_loop');assert t.get(m,'pal_rgb_present')==rgb and t.get(m,'pal_yuv_on')==yuv
        t.set_byte(m,'pal_slot',3)
        for channel,value in enumerate((63,31,0)):
            t.put(m,'pointer_x',96+value*2);until(m,'pal_slider','pal_loop',x=channel)
        t.run(m,'build_file_header');assert m.ram[0xc810+9:0xc810+12]==bytes([63,31,0])
        if yuv:assert tuple(m.overlay[a+3] for a in (160,176,192))==expected((63,31,0),32)
        else:assert bytes(m.overlay[0xa0:0xd0])==original
        t.run(m,'pal_cancel_key',limit=5000000);assert bytes(m.overlay[0xa0:0xd0])==original
        if not rgb:assert bytes(m.ram[t.SYMS['pal_rgb_shadow']:t.SYMS['pal_rgb_shadow']+64])==shadow
    checks.append('YUV-only and RGB-only cores: reversible bank detection, hardware-style stale read latches, RGB working palette, native header and exact cancellation')
    report={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks,'scope':'native 6510 execution in focused MMIO model; analog matching requires hardware'}
    (t.ROOT/'build/palette-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
