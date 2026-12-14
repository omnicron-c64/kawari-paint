"""Execute the shipped 6502 bytes against a focused MMIO model.

This is not a VIC/SID timing emulator. VICE/hardware checks remain separate.
"""
import json
import hashlib
from pathlib import Path
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[1]
SYMS=json.loads((ROOT/'build/symbols.json').read_text())
PRG=(ROOT/'build/kawari-paint.prg').read_bytes()

class Memory:
    def __init__(self,size=512*1024,kawari=True,minor=20,coprocessor=True,prepare=True):
        self.under_io=bytearray(4096); self.ram=bytearray(65536); self.vram=bytearray(65536)
        self.reu=bytearray(size); self.enabled=False; self.magic=[]
        self.floating=255
        self.kawari=kawari;self.minor=minor;self.pots=[64,64]
        self.overlay=bytearray(256);self.overlay[0x83]=1;self.overlay[0x84]=minor
        self.port1=255;self.port2=255;self.keys={};self.transfers=[]
        self.video_control_writes=[]; self.blit_source=None;self.blits=0;self.fills=0
        self.worker_cpu=None;self.worker_credit=0;self.worker_steps=0;self.math_calls=[]
        self.worker_frozen=False;self.coprocessor=coprocessor
        self.ram[0x801:0x801+len(PRG)-2]=PRG[2:]
        self.ram[0xc100:0xc800]=PRG[2+0x4000-0x801:2+0x4700-0x801]
        self.under_io[:]=PRG[2+0x4700-0x801:2+0x5700-0x801]
        self.ram[0xf000:0xf800]=PRG[2+0x5700-0x801:2+0x5f00-0x801]
        self.ram[0xbd00:0xc000]=PRG[2+0x5f00-0x801:2+0x6200-0x801]
        self.ram[0xf800:0xff00]=PRG[2+0x6200-0x801:2+0x6900-0x801]
        extra=PRG[2+0x6900-0x801:2+0x7000-0x801]
        self.ram[0x200:0x2e0]=extra[:224]
        self.ram[0x334:0x6c0]=extra[0x134:0x4c0]
        self.ram[0xcf00:0xd000]=extra[0x500:0x600]
        self.ram[0xff00:0xfffa]=extra[0x600:0x6fa]
        self.ram[0xe800:0xf000]=PRG[2+0x7000-0x801:2+0x7800-0x801]
        self.ram[0x4000:0x8400]=bytes(0x4400)
        self.ram[0x7800:0x801+len(PRG)-2]=PRG[2+0x7800-0x801:]
        self.ram[1]=0x35
        if prepare and size>=512*1024:
            # The UI relocation is delayed until packed boot sources are cached.
            self.ram[0x4000:0x4700]=PRG[2+0x4000-0x801:2+0x4700-0x801]
            self.ram[0x5f00:0x6200]=PRG[2+0x5f00-0x801:2+0x6200-0x801]
            run(self,'reu_detect');run(self,'reu_kernel_init')
            for ident,filename,offset in ((7,'palette-editor.bin',0xc000),(8,'brush-module.bin',0x7400)):
                raw=(ROOT/'build'/filename).read_bytes();base=self.ram[SYMS['reu_arena_bank']]*65536+offset
                self.reu[base:base+len(raw)]=raw;self.ram[SYMS['cold_cached']+ident-7]=1
            self.ram[0x4000:0xbd00]=bytes(32000)
            self.vram[0x600:0x2540]=bytes([255])*8000
    def tick(self,cycles):
        if self.worker_cpu is None or self.overlay[0x22]&9 or self.worker_frozen:return
        self.worker_credit+=cycles*16
        while self.worker_credit>0:
            before=self.worker_cpu.processorCycles;self.worker_cpu.step();self.worker_steps+=1
            self.worker_credit-=self.worker_cpu.processorCycles-before
    def __getitem__(self,a):
        if 0xd000<=a<=0xdfff and self.ram[1]&7 not in (5,6,7):return self.under_io[a-0xd000]
        if a==0xdc00:return self.ram[a] if self.ram[0xdc02]==255 else self.port2
        if a==0xdc01:
            if self.ram[0xdc02]==255:return self.keys.get(self.ram[0xdc00],255)&self.port1
            if self.ram[0xdc00] in (0x40,0x7f):return self.keys.get(0x7f,255)&self.port1
            return self.port1
        if a in (0xd419,0xd41a):return self.pots[a-0xd419]
        if a in (0xd03b,0xd03e):
            if not self.enabled:return 255
            port=0 if a==0xd03b else 1;base=0xd039+3*port
            ad=self.ram[base]+256*self.ram[base+1]
            if self.ram[0xd03f]&32 and ad<256:
                if 0x20<=ad<=0x2b and not self.coprocessor:return 0
                return self.overlay[ad]
            ad=(ad+self.ram[0xd035+port])&65535
            v=self.vram[ad];self.advance(port);return v
        if 0xdf00<=a<=0xdf0a and not self.reu:return 255
        return self.ram[a]
    def __setitem__(self,a,v):
        v&=255
        if 0xd000<=a<=0xdfff and self.ram[1]&7 not in (5,6,7):
            self.under_io[a-0xd000]=v;return
        if a in (0xd011,0xd037):self.video_control_writes.append((a,v))
        if a==0xd03f:
            self.magic=(self.magic+[v])[-4:]
            if self.magic==list(b'VIC2') and self.kawari:self.enabled=True;v=0
        self.ram[a]=v
        if a==0xd033 and self.enabled:
            first=self.ram[0xd02f]*256+self.ram[0xd030];second=self.ram[0xd031]*256+self.ram[0xd032]
            self.math_calls.append((v,first,second));self.ram[0xd033]=0
            if v==0:result=first*second
            elif v==1 and second:result=((first%second)<<16)|(first//second)
            else:self.ram[0xd033]=1;return
            self.ram[0xd02f:0xd033]=result.to_bytes(4,'big')
        if a in (0xd03b,0xd03e) and self.enabled:
            if a==0xd03b and self.ram[0xd03f]&15==15:
                r=self.ram
                desc=(r[0xd035]*256+r[0xd036],r[0xd039]+256*r[0xd03a],r[0xd03c],r[0xd03d])
                if v==4:
                    count=r[0xd035]+256*r[0xd036];start=r[0xd039]+256*r[0xd03a]
                    for i in range(count):self.vram[(start+i)&65535]=r[0xd03c]
                    r[0xd035]=0;r[0xd036]=0;self.fills+=1
                elif v==32:self.blit_source=(*desc,r[0xd02f]*256+r[0xd030],r[0xd031]*256+r[0xd032])
                elif v==64:
                    sp,sx,sy,ss,w,h=self.blit_source;dp,dx,dy,ds=desc;flags=r[0xd02f]
                    pixels=[]
                    for yy in range(h):
                        for xx in range(w):
                            ad=(sp+(sy+yy)*ss+(sx+xx)//2)&65535
                            pixels.append((self.vram[ad]>>(0 if (sx+xx)&1 else 4))&15)
                    for yy in range(h):
                        for xx in range(w):
                            c=pixels[yy*w+xx]
                            if flags&8 and c==flags>>4:continue
                            ad=(dp+(dy+yy)*ds+(dx+xx)//2)&65535;shift=0 if (dx+xx)&1 else 4
                            self.vram[ad]=(self.vram[ad]&(255^(15<<shift)))|(c<<shift)
                    r[0xd03d]=0;self.blits+=1
                return
            port=0 if a==0xd03b else 1;base=0xd039+3*port
            ad=self.ram[base]+256*self.ram[base+1]
            if self.ram[0xd03f]&32 and ad<256:
                if 0x20<=ad<=0x2b and not self.coprocessor:return
                previous=self.overlay[ad];self.overlay[ad]=v
                if ad==0x22:
                    if v&1:self.worker_cpu=None;self.worker_credit=0
                    elif previous&1:self.worker_cpu=MPU(memory=self.vram,pc=self.overlay[0x20]+256*self.overlay[0x21])
                return
            ad=(ad+self.ram[0xd035+port])&65535
            self.vram[ad]=v;self.advance(port)
        if a==0xdf01 and self.reu:
            r=self.ram;c=r[0xdf02]+256*r[0xdf03]
            e=r[0xdf04]+256*r[0xdf05]+65536*r[0xdf06]
            n=r[0xdf07]+256*r[0xdf08] or 65536
            for i in range(n):
                # A 256KB 1764 decodes 512KB: its upper half floats.
                ad=(e+(0 if r[0xdf0a]&64 else i))%(512*1024 if len(self.reu)==256*1024 else len(self.reu))
                ca=(c+(0 if r[0xdf0a]&128 else i))&65535
                if v&3==0:
                    self.floating=r[ca]
                    if ad<len(self.reu):self.reu[ad]=self.floating
                elif v&3==1:
                    if ad<len(self.reu):self.floating=self.reu[ad]
                    r[ca]=self.floating
            if v&3==1:
                ad=(e+n)%(512*1024 if len(self.reu)==256*1024 else len(self.reu))
                if ad<len(self.reu):self.floating=self.reu[ad]
            self.transfers.append((v,c,e,n))
    def advance(self,port=0):
        if (self.ram[0xd03f]>>(2*port))&3==1:
            base=0xd039+3*port
            ad=(self.ram[base]+256*self.ram[base+1]+1)&65535
            self.ram[base]=ad&255;self.ram[base+1]=ad>>8

def run(m,label,limit=2000000,drain=True,a=None,x=None,y=None):
    cpu=MPU(memory=m,pc=SYMS[label]);cpu.sp=0xfd
    if a is not None:cpu.a=a
    if x is not None:cpu.x=x
    if y is not None:cpu.y=y
    m.ram[0x1fe:0x200]=bytes([0xfe,0x02])
    for _ in range(limit):
        if cpu.pc==0x02ff:
            if drain and label in ('flip_brush_x','flip_brush_y','rotate_brush','grow_brush','shrink_brush','resize_brush'):
                for _ in range(121):
                    if not get(m,'worker_busy'):break
                    run(m,'worker_poll',drain=False)
                assert not get(m,'worker_busy'),'Async worker did not settle'
            return cpu
        before=cpu.processorCycles
        cpu.step()
        m.tick(cpu.processorCycles-before)
    raise AssertionError('Instruction budget exceeded: '+label)

def get(m,s):
    a=SYMS[s];return m.ram[a]
def word(m,s):
    a=SYMS[s];return m.ram[a]+256*m.ram[a+1]
def put(m,s,v):
    a=SYMS[s];m.ram[a]=v&255;m.ram[a+1]=(v>>8)&255
def display(m):
    base=get(m,'canvas_base')*256
    return bytes(m.vram[base:base+32000])

def pixel(m,x,y):return (m.vram[get(m,'canvas_base')*256+y*160+x//2]>>(0 if x&1 else 4))&15

def document(m):return bytes(m.ram[0x4000:0xbd00])

def read_string(m,address):
    if not address:return ''
    end=m.ram.find(0,address,address+100)
    return bytes(m.ram[address:end]).decode('ascii')

def composed(m):
    from framebuffer import compose
    if not get(m,'ui_visible'):return document(m)
    return compose(document(m),(ROOT/'build/ui.bin').read_bytes(),foreground=get(m,'foreground'),
                   background=get(m,'background'),tool=get(m,'tool'),eraser=get(m,'eraser'),
                   reu=bool(get(m,'reu_present')),input_mode=get(m,'input_mode'),brush_mode=get(m,'brush_mode'),brush_error=get(m,'brush_error'),brush_busy=bool(get(m,'worker_busy')),
                   labels=(ROOT/'build/brush-labels.bin').read_bytes(),custom_selected=bool(get(m,'ui_custom_selected')),builtin_shape=get(m,'ui_builtin_shape'),pen_radius=get(m,'pen_radius'),dotted=bool(get(m,'ui_dotted')),menu=get(m,'ui_menu'),air_density=get(m,'air_density'),notice=read_string(m,word(m,'ui_notice')),joy_step=get(m,'joy_step'),capacity=word(m,'capacity'),undo_count=word(m,'undo_count'),total_slots=word(m,'reu_total_slots'),shade_mode=bool(get(m,'shade_mode')))

def set_byte(m,label,value):m.ram[SYMS[label]]=value
def doc_pixel(m,x,y):
    v=m.ram[0x4000+y*160+x//2]
    return (v>>(0 if x&1 else 4))&15
def reference_line(a,b):
    x,y=a;tx,ty=b;dx=abs(tx-x);dy=-abs(ty-y);sx=1 if x<tx else -1;sy=1 if y<ty else -1;err=dx+dy;out=set()
    while True:
        out.add((x,y))
        if (x,y)==(tx,ty):return out
        e2=2*err
        if e2>=dy:err+=dy;x+=sx
        if e2<=dx:err+=dx;y+=sy
def cache(m):return [[(m.ram[0xe000+y*32+x//2]>>(0 if x&1 else 4))&15 for x in range(get(m,'brush_width'))] for y in range(get(m,'brush_height'))]
def seed_brush(m,rows):
    set_byte(m,'brush_width',len(rows[0]));set_byte(m,'brush_height',len(rows));set_byte(m,'brush_valid',1)
    set_byte(m,'brush_stride',(len(rows[0])+1)//2);set_byte(m,'brush_error',0)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            a=0xe000+y*32+x//2
            m.ram[a]=(m.ram[a]&15)|(c<<4) if x%2==0 else (m.ram[a]&240)|c
    run(m,'sync_brush')

def main():
    checks=[]
    disk=(ROOT/'build/kawari-paint.d64').read_bytes()
    sectors=[0]+[21]*17+[19]*7+[18]*6+[17]*5
    def offset(t,s):return (sum(sectors[1:t])+s)*256
    assert len(disk)==174848
    d=offset(18,1);assert disk[d+2]==0x82
    assert disk[d+5:d+21].rstrip(b'\xa0')==b'KAWARI-PAINT'
    track,sector=disk[d+3:d+5];extracted=bytearray();visited=set()
    while track:
        assert (track,sector) not in visited and sector<sectors[track]
        visited.add((track,sector));p=offset(track,sector);next_t,next_s=disk[p:p+2]
        extracted+=disk[p+2:p+256] if next_t else disk[p+2:p+1+next_s]
        track,sector=next_t,next_s
    assert bytes(extracted)==PRG
    assert int.from_bytes(disk[d+30:d+32],'little')==len(visited)
    checks.append('D64 closed PRG directory, sector chain, and extracted bytes match build')
    for kb in (0,128,256,512,1024,2048,4096,8192,16384):
        m=Memory(kb*1024)
        if kb:
            for bank in range(kb//64):m.reu[bank*65536]=(bank*13+7)&255
        before=bytes(m.reu)
        run(m,'reu_detect')
        assert word(m,'capacity')==kb//32,(kb,word(m,'capacity'))
        assert get(m,'reu_present')==bool(kb)
        assert bytes(m.reu)==before,'Capacity probe must restore bytes'
        checks.append(f'REU probe {kb}KB restores original memory')
    for present,minor,target in ((False,20,'error_stop'),(True,19,'error_stop'),(True,20,'ready')):
        m=Memory(kawari=present,minor=minor);cpu=MPU(memory=m,pc=SYMS['entry'])
        m.ram[0x4700:0xbd00]=bytes([0xa5])*(0xbd00-0x4700)
        m.ram[0xc100:0xc800]=bytes([0xa5])*0x700
        m.under_io[:]=bytes([0xa5])*0x1000
        m.ram[0xf000:0xf800]=bytes([0xa5])*0x800
        m.ram[0x4000:0x7000]=PRG[2+0x4000-0x801:2+0x7000-0x801]
        for _ in range(1000000):
            if cpu.pc==SYMS[target]:break
            cpu.step()
        else:raise AssertionError('Boot did not reach '+target)
        if target=='ready':
            assert display(m)==composed(m) and not any(document(m))
            assert bytes(m.under_io)==PRG[2+0x4700-0x801:2+0x5700-0x801], 'Geometry bank relocation'
            for lo,hi in [(0xf000,SYMS['ui_text_x']),(SYMS['ui_menu_labels'],0xf800)]:
                assert m.ram[lo:hi]==PRG[2+0x5700-0x801+lo-0xf000:2+0x5700-0x801+hi-0xf000], 'Resident UI/geometry relocation'
            assert m.ram[0xbd00:0xc000]==PRG[2+0x5f00-0x801:2+0x6200-0x801], 'Toolbox events relocation'
            assert m.overlay[0x22]==1,'Startup must hold a leftover graphics coprocessor in reset'
    checks.append('Startup gates hardware, stops the graphics coprocessor and composes UI without contaminating document')
    m=Memory();m.enabled=True;set_byte(m,'ui_visible',0)
    for x,y in ((0,0),(1,0),(255,90),(256,90),(319,199)):
        a=y*160+x//2;m.vram[a]=m.ram[0x4000+a]=0x69
        put(m,'px',x);m.ram[SYMS['py']]=y;m.ram[SYMS['ink']]=3
        run(m,'plot');assert pixel(m,x,y)==3
        assert pixel(m,x^1,y)==(9 if x%2==0 else 6)
        assert m.vram[a]==m.ram[0x4000+a]
    checks.append('Packed pixels preserve adjacent nibble and CPU shadow at boundaries')
    for x,d,expected in ((0,-1,0),(319,1,319),(255,1,256),(256,-1,255),(2,-31,0),(310,31,319)):
        put(m,'pointer_x',x);cpu=MPU(memory=m,pc=SYMS['move_x']);cpu.a=d&255;cpu.sp=0xfd
        m.ram[0x1fe:0x200]=bytes([0xfe,2])
        while cpu.pc!=0x2ff:cpu.step()
        assert word(m,'pointer_x')==expected
    for y,d,expected in ((0,-1,0),(199,1,199),(90,-1,89),(190,31,199),(2,-31,0)):
        m.ram[SYMS['pointer_y']]=y;cpu=MPU(memory=m,pc=SYMS['move_y']);cpu.a=d&255;cpu.sp=0xfd
        while cpu.pc!=0x2ff:cpu.step()
        assert get(m,'pointer_y')==expected,(y,d,get(m,'pointer_y'))
    checks.append('Pointer clamps correctly across byte boundary and screen edges')
    m.ram[SYMS['input_mode']]=0;put(m,'pointer_x',100);m.ram[SYMS['pointer_y']]=100
    m.pots=[126,126];run(m,'mouse_baseline');m.pots=[0,0];run(m,'input')
    assert word(m,'pointer_x')==101 and get(m,'pointer_y')==99
    m.pots=[126,126];run(m,'input')
    assert word(m,'pointer_x')==100 and get(m,'pointer_y')==100
    checks.append('1351 modulo wrap and Y direction')
    m.port1=0xef;before=m.ram[0x4000:0xbd00];run(m,'keyboard')
    assert get(m,'old_key')==0 and m.ram[0x4000:0xbd00]==before
    checks.append('Mouse fire cannot trigger keyboard clear command')
    m.port1=255;m.ram[SYMS['input_mode']]=1;m.port2=0xe7
    put(m,'pointer_x',140);m.ram[SYMS['pointer_y']]=90
    run(m,'input');assert word(m,'pointer_x')==141 and get(m,'buttons')==1
    checks.append('Joystick right and fire')
    m=Memory();m.enabled=True;run(m,'reu_detect')
    for color in range(6):
        m.ram[0x4000:0xbd00]=bytes([color])*32000;run(m,'snapshot')
    assert word(m,'undo_count')==4
    for color in (5,4,3,2):
        run(m,'undo')
        assert document(m)==bytes([color])*32000 and display(m)==composed(m)
    assert word(m,'undo_count')==0
    checks.append('128KB undo ring wraps and restores four newest snapshots in order')
    m=Memory(16*1024*1024);m.enabled=True;run(m,'reu_detect')
    put(m,'next_slot',256);m.ram[0x4000]=0x7b;run(m,'snapshot')
    assert m.reu[0x800000]==0x7b and word(m,'next_slot')==257
    run(m,'undo');assert m.ram[0x4000]==0x7b
    checks.append('16MB undo addresses upper banks with 16-bit slot index')
    # Native dispatch, including a line crossing X=255 and its undo.
    m=Memory();m.enabled=True;run(m,'reu_detect');m.ram[0x4000:0xbd00]=bytes(32000)
    put(m,'pointer_x',254);m.ram[SYMS['pointer_y']]=90;m.ram[SYMS['buttons']]=1
    run(m,'dispatch');put(m,'pointer_x',260);m.ram[SYMS['pointer_y']]=93;run(m,'dispatch')
    assert pixel(m,254,90)==1 and pixel(m,260,93)==1 and word(m,'undo_count')==1
    run(m,'undo');assert not any(document(m)) and display(m)==composed(m)
    checks.append('Pencil gesture saves once, connects endpoints, and undoes')
    m=Memory();m.enabled=True;run(m,'upload')
    m.ram[SYMS['background']]=3
    run(m,'clear_canvas')
    assert document(m)==bytes([0x33])*32000 and display(m)==composed(m)
    checks.append('Clear fills full document with background while preserving UI overlay')
    # Every octant, degenerate point, and the full 9-bit X range.
    for a,b in [((0,0),(319,199)),((300,180),(1,190)),((20,190),(40,0)),
                ((319,199),(0,0)),((40,0),(20,190)),((1,190),(300,180)),
                ((4,4),(4,4)),((0,199),(319,199)),((319,0),(319,199)),
                ((254,90),(260,93)),((80,55),(40,40))]:
        m=Memory();m.enabled=True;set_byte(m,'ui_visible',0)
        put(m,'draw_x',a[0]);set_byte(m,'draw_y',a[1]);put(m,'target_x',b[0]);set_byte(m,'target_y',b[1]);m.ram[SYMS['ink']]=1
        run(m,'line');expected=reference_line(a,b)
        actual={(x,y) for y in range(200) for x in range(320) if doc_pixel(m,x,y)}
        assert actual==expected,(a,b,len(actual),len(expected))
    checks.append('Bresenham matches reference in all octants, including 9-bit X and degenerate lines')
    m=Memory();m.enabled=True;run(m,'reu_detect');run(m,'upload')
    original=document(m);set_byte(m,'tool',3);set_byte(m,'buttons',1)
    put(m,'pointer_x',40);set_byte(m,'pointer_y',40);run(m,'dispatch')
    put(m,'pointer_x',80);set_byte(m,'pointer_y',40);run(m,'dispatch')
    assert document(m)==original and all(pixel(m,x,40)==15 for x in range(40,81))
    put(m,'pointer_x',80);set_byte(m,'pointer_y',55);run(m,'dispatch')
    assert document(m)==original and get(m,'preview_active')==1
    set_byte(m,'buttons',0);run(m,'dispatch')
    assert get(m,'preview_active')==0 and word(m,'undo_count')==1
    actual={(x,y) for y in range(200) for x in range(320) if doc_pixel(m,x,y)}
    assert actual==reference_line((40,40),(80,55))
    run(m,'undo');assert document(m)==original and display(m)==composed(m)
    checks.append('Line marquee is continuous, reversible, commits once on release, and undoes')
    set_byte(m,'tool',4);set_byte(m,'background',7);set_byte(m,'buttons',2)
    put(m,'pointer_x',80);set_byte(m,'pointer_y',60);run(m,'dispatch')
    put(m,'pointer_x',40);set_byte(m,'pointer_y',40);run(m,'dispatch')
    set_byte(m,'buttons',0);run(m,'dispatch')
    expected={(x,y) for y in range(40,61) for x in range(40,81) if x in (40,80) or y in (40,60)}
    actual={(x,y) for y in range(200) for x in range(320) if doc_pixel(m,x,y)}
    assert actual==expected and all(doc_pixel(m,x,y)==7 for x,y in expected)
    checks.append('Reverse-drag rectangle uses the originally pressed background button color')
    m=Memory();m.enabled=True;run(m,'upload')
    set_byte(m,'buttons',2);put(m,'pointer_x',293);set_byte(m,'pointer_y',178);run(m,'dispatch')
    assert get(m,'background')==5 and get(m,'foreground')==1 and not any(document(m))
    set_byte(m,'buttons',0);run(m,'dispatch');set_byte(m,'buttons',1);put(m,'pointer_x',311);set_byte(m,'pointer_y',170);run(m,'dispatch')
    assert get(m,'foreground')==3 and display(m)==composed(m)
    checks.append('Left/right palette selection changes foreground/background without painting UI into document')
    m=Memory();m.enabled=True;run(m,'upload');m.keys={0x7f:0xef};run(m,'keyboard')
    assert get(m,'ui_visible')==0,'Space must not be mistaken for mouse fire'
    run(m,'keyboard');assert get(m,'ui_visible')==0,'Held key must not toggle repeatedly'
    m.keys={};run(m,'keyboard');m.keys={0x7f:0xef};run(m,'keyboard');assert get(m,'ui_visible')==1
    checks.append('Space toggles UI once per press despite shared row-7/fire wiring')
    m=Memory();m.enabled=True;m.ram[0x4000:0xbd00]=bytes([0x69])*32000
    run(m,'upload');before=document(m);run(m,'toggle_ui');assert display(m)==before
    put(m,'px',0);set_byte(m,'py',0);m.ram[SYMS['ink']]=3;run(m,'plot')
    before=document(m);run(m,'toggle_ui');assert document(m)==before and display(m)==composed(m)
    run(m,'toggle_ui');assert display(m)==before and pixel(m,0,0)==3
    checks.append('Full-canvas toggle preserves obscured pixels and permits drawing at image edges')
    m=Memory();m.enabled=True;set_byte(m,'ui_visible',0);set_byte(m,'pen_radius',3);set_byte(m,'ui_builtin_shape',0)
    put(m,'px',0);set_byte(m,'py',0);m.ram[SYMS['ink']]=6;run(m,'dot')
    actual={(x,y) for y in range(200) for x in range(320) if doc_pixel(m,x,y)}
    assert actual=={(x,y) for x in range(4) for y in range(4)}
    checks.append('7x7 pen footprint clips safely at the full-canvas top-left edge')
    m=Memory();m.enabled=True;run(m,'upload');set_byte(m,'background',2)
    pattern=[[2,1,3,2,4],[5,2,6,7,8],[9,10,2,11,12]]
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):
            put(m,'px',10+xx);set_byte(m,'py',20+yy);m.ram[SYMS['ink']]=c;run(m,'plot')
    put(m,'anchor_x',14);set_byte(m,'anchor_y',22);put(m,'end_x',10);set_byte(m,'end_y',20)
    run(m,'capture_brush');assert cache(m)==pattern and get(m,'brush_key')==2 and m.blits==0
    assert m.ram[0xd035]==0 and m.ram[0xd036]==0 and display(m)==composed(m)
    checks.append('Brush pickup resets both port indices before UI redraw, with no stray canvas writes')
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):
            assert (m.vram[0xfa00+yy*get(m,'brush_stride')+xx//2]>>(0 if xx&1 else 4))&15==c
    checks.append('Reverse rectangular pickup records CPU brush and packs canonical pixels into VRAM')
    put(m,'px',101);set_byte(m,'py',51);set_byte(m,'buttons',1);m.ram[SYMS['ink']]=1;run(m,'stamp_brush')
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):assert doc_pixel(m,101+xx,51+yy)==(0 if c==2 else c)
    assert m.blits==1 and display(m)==composed(m)
    checks.append('Odd-X transparent brush stamp uses hardware path and keeps CPU shadow synchronized')
    set_byte(m,'background',8);run(m,'render_status');set_byte(m,'buttons',2);put(m,'px',120);set_byte(m,'py',51);run(m,'stamp_brush')
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):assert doc_pixel(m,120+xx,51+yy)==(0 if c==2 else 8)
    assert get(m,'brush_key')==2 and display(m)==composed(m)
    checks.append('Right-button stamp preserves captured transparency key and paints current background silhouette')
    set_byte(m,'brush_mode',1);set_byte(m,'foreground',14);run(m,'render_status')
    set_byte(m,'buttons',1);put(m,'px',140);set_byte(m,'py',60);blits=m.blits;run(m,'stamp_brush')
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):assert doc_pixel(m,140+xx,60+yy)==(0 if c==2 else 14)
    assert m.blits==blits and display(m)==composed(m)
    set_byte(m,'brush_mode',0);run(m,'render_status')
    checks.append('Color brush mode paints foreground silhouette with transparency and visible mode label')
    set_byte(m,'buttons',1);put(m,'px',272);set_byte(m,'py',180);blits=m.blits;run(m,'stamp_brush')
    assert m.blits==blits and any(doc_pixel(m,x,y)!=0 for y in range(180,183) for x in range(274,277))
    assert display(m)==composed(m)
    checks.append('Partially hidden MATTE brush paints beneath the UI without overwriting chrome or wrapping rows')
    seed_brush(m,pattern);run(m,'flip_brush_x');assert cache(m)==[row[::-1] for row in pattern]
    run(m,'flip_brush_y');assert cache(m)==[row[::-1] for row in pattern[::-1]]
    seed_brush(m,[[1,2,3,4],[5,6,7,8]]);run(m,'rotate_brush');assert cache(m)==[[5,1],[6,2],[7,3],[8,4]]
    checks.append('Horizontal/vertical flips and clockwise 90-degree rotation preserve rectangular brush data')
    seed_brush(m,[[1,2],[3,4]]);set_byte(m,'tool',1);run(m,'grow_brush')
    assert cache(m)==[[1,1,2,2],[1,1,2,2],[3,3,4,4],[3,3,4,4]]
    run(m,'shrink_brush');assert cache(m)==[[1,2],[3,4]]
    seed_brush(m,[[1]*32 for _ in range(32)]);run(m,'grow_brush');assert get(m,'brush_width')==32 and get(m,'brush_height')==32
    checks.append('Nearest-neighbor double/half rejects transforms exceeding packed-brush capacity')
    tail=bytes(m.vram[0xfa00:]);before=document(m);run(m,'snapshot')
    m.ram[0x4000]=0x77;run(m,'undo');assert document(m)==before and bytes(m.vram[0xfa00:])==tail
    assert get(m,'vram_undo_valid')==0
    checks.append('No-REU single-level VRAM undo preserves the separate tail-resident brush')
    put(m,'pointer_x',10);set_byte(m,'pointer_y',20);run(m,'eyedropper');assert get(m,'foreground')==2
    checks.append('Eyedropper reads artwork indices rather than UI or stale hardware readback')
    # Exact geometry measured from the user's TC64 dump: a 37x32 brown
    # outline at (134,76)..(170,107), selected with a 52x46 grab box.
    m=Memory(0);m.enabled=True;run(m,'upload')
    for y in range(76,108):
        for x in range(134,171):
            if x in (134,170) or y in (76,107):
                put(m,'px',x);set_byte(m,'py',y);m.ram[SYMS['ink']]=9;run(m,'plot')
    before=document(m)
    put(m,'anchor_x',127);set_byte(m,'anchor_y',70);put(m,'end_x',178);set_byte(m,'end_y',115)
    run(m,'capture_brush')
    assert (get(m,'brush_width'),get(m,'brush_height'),get(m,'brush_stride'))==(52,46,26)
    pattern=[[9 if (x in (7,43) and 6<=y<=37) or (y in (6,37) and 7<=x<=43) else 0 for x in range(52)] for y in range(46)]
    assert cache(m)==pattern and get(m,'brush_error')==0
    put(m,'px',63);set_byte(m,'py',73);set_byte(m,'buttons',1);run(m,'stamp_brush')
    assert all(doc_pixel(m,x,y)==9 for y in range(79,111) for x in range(70,107) if x in (70,106) or y in (79,110))
    assert display(m)==composed(m)
    checks.append('TC64-reported 52x46 grab stamps every side of the complete brown rectangle')
    run(m,'rotate_brush');rotated=[list(row) for row in zip(*pattern[::-1])]
    assert cache(m)==rotated and (get(m,'brush_width'),get(m,'brush_height'))==(46,52)
    checks.append('Large rectangular brush rotates without cropping or exceeding its packed allocation')
    old_cache=cache(m);old_tail=bytes(m.vram[0xfa00:]);old_doc=document(m)
    put(m,'anchor_x',4);set_byte(m,'anchor_y',14);put(m,'end_x',100);set_byte(m,'end_y',100);run(m,'capture_brush')
    assert get(m,'brush_error')==1 and cache(m)==old_cache and bytes(m.vram[0xfa00:])==old_tail and document(m)==old_doc
    assert display(m)==composed(m)
    put(m,'end_x',67);set_byte(m,'end_y',77);run(m,'capture_brush')
    assert get(m,'brush_error')==1 and cache(m)==old_cache
    checks.append('Oversized dimensions or packed area show TOO BIG and preserve the complete prior brush')
    seed_brush(m,[[(x+y)&15 for x in range(64)] for y in range(48)])
    tail=bytes(m.vram[0xfa00:]);before=document(m);run(m,'snapshot');m.ram[0x4000]=0x78;run(m,'undo')
    assert document(m)==before and bytes(m.vram[0xfa00:])==tail
    assert len(tail)==1536 and tail[-1]!=0
    checks.append('Maximum 1536-byte brush remains intact beside the relocated full-frame VRAM undo buffer')
    # A floating brush must never enter document pixels, undo or native files.
    pattern=[[0,3,4,0,5],[6,0,7,8,0],[0,9,10,0,11]]
    for view,x,y,mode,erase in [(1,101,51,0,0),(1,272,180,0,0),(0,319,199,0,0),(1,5,14,1,0),(1,101,51,0,1)]:
        m=Memory(0);m.enabled=True;set_byte(m,'ui_visible',view)
        m.ram[0x4000:0xbd00]=bytes([0x12])*32000
        seed_brush(m,pattern);set_byte(m,'tool',1);set_byte(m,'foreground',14);set_byte(m,'background',13)
        set_byte(m,'brush_mode',mode);set_byte(m,'eraser',erase);run(m,'upload')
        before=document(m);frame=bytes(display(m));put(m,'pointer_x',x);set_byte(m,'pointer_y',y)
        expected=bytearray(frame)
        for yy,row in enumerate(pattern):
            for xx,c in enumerate(row):
                sx=x+xx;sy=y+yy
                if c==0 or sx>=320 or sy>=200 or view and not (4<=sx<=273 and 14<=sy<=181):continue
                color=13 if erase else 14 if mode else c
                a=sy*160+sx//2;s=0 if sx&1 else 4;expected[a]=(expected[a]&(255^(15<<s)))|(color<<s)
        run(m,'brush_preview_show')
        assert get(m,'brush_preview_active')==1 and document(m)==before and display(m)==expected,(view,x,y,mode,erase)
        blits=m.blits;run(m,'brush_preview_prepare');run(m,'brush_preview_show');assert m.blits==blits,'Stationary preview must not redraw'
        run(m,'brush_preview_hide');assert document(m)==before and display(m)==frame
    checks.append('Full-color floating brush clips at canvas/UI edges, previews Color/eraser, restores both boundary nibbles and never changes artwork')
    checks.append('Stationary floating brush avoids repeated blits and document transfers')
    m=Memory(0);m.enabled=True;seed_brush(m,pattern);set_byte(m,'tool',1);run(m,'upload')
    put(m,'pointer_x',101);set_byte(m,'pointer_y',51);run(m,'brush_preview_show');before=document(m)
    set_byte(m,'buttons',1);run(m,'dispatch');assert get(m,'brush_preview_active')==0 and document(m)!=before
    blits=m.blits;after=document(m);run(m,'dispatch');assert m.blits==blits and document(m)==after
    run(m,'undo');assert document(m)==before and display(m)==composed(m)
    checks.append('Click commits the floating brush once, holding still does not repeat stamps, and undo restores exact artwork')
    m=Memory(0);m.enabled=True;seed_brush(m,pattern);set_byte(m,'tool',1);run(m,'upload')
    put(m,'pointer_x',101);set_byte(m,'pointer_y',51);run(m,'brush_preview_show')
    set_byte(m,'pointer_x',130);run(m,'brush_preview_prepare');assert display(m)==composed(m)
    run(m,'brush_preview_show');run(m,'choose_pen');assert get(m,'brush_preview_active')==0 and display(m)==composed(m)
    checks.append('Moving or switching tools removes the previous brush image without trails')
    m=Memory(0);m.enabled=True;set_byte(m,'ui_visible',0)
    seed_brush(m,[[(x+y)%15+1 for x in range(52)] for y in range(46)])
    m.ram[0x4000:0xbd00]=bytes([0x12])*32000;run(m,'upload');put(m,'px',63);set_byte(m,'py',73);set_byte(m,'buttons',1)
    cycles=run(m,'stamp_brush').processorCycles
    assert cycles<80000 and display(m)==document(m),cycles
    checks.append(f'52x46 hardware stamp updates packed CPU shadow within 80000 modeled CPU cycles ({cycles}); hardware blitter latency excluded')
    from native_format import encode,decode
    from binascii import crc_hqx
    m=Memory();m.enabled=True
    palette=bytes((i*17+3)%64 for i in range(48))
    for i in range(16):m.overlay[0x40+i*4:0x44+i*4]=palette[i*3:i*3+3]+bytes([0xa7])
    set_byte(m,'foreground',5);set_byte(m,'background',9);run(m,'build_file_header')
    assert bytes(m.ram[0xc800:0xc840])==encode(bytes(32000),palette,5,9)[:64]
    assert m.ram[0xd03f]==0
    for i in range(16):m.overlay[0x40+i*4:0x43+i*4]=bytes(3)
    run(m,'apply_file_palette')
    assert bytes(c for i in range(16) for c in m.overlay[0x40+i*4:0x43+i*4])==palette
    assert all(m.overlay[0x43+i*4]==0xa7 for i in range(16))
    checks.append('Native header captures/restores all RGB components without changing unused registers or persistence')
    run(m,'crc_init')
    for value in b'123456789':
        cpu=MPU(memory=m,pc=SYMS['crc_update']);cpu.a=value;cpu.sp=0xfd;m.ram[0x1fe:0x200]=bytes([0xfe,2])
        while cpu.pc!=0x2ff:cpu.step()
    assert word(m,'io_crc')==0x29b1==crc_hqx(b'123456789',0xffff)
    checks.append('Native CRC16 matches independent CCITT-FALSE check vector')
    valid=bytes(m.ram[0xc800:0xc840])
    for index,value in ((0,0),(4,2),(5,3),(6,0),(8,0),(10,1),(12,16),(13,16),(14,1),(15,1),(16,64)):
        m.ram[0xc800:0xc840]=valid;m.ram[0xc800+index]=value;set_byte(m,'disk_result',0)
        cpu=run(m,'validate_header');assert cpu.p&1 and get(m,'disk_result')==4,(index,value)
    m.ram[0xc800:0xc840]=valid;cpu=run(m,'validate_header');assert not cpu.p&1
    checks.append('Native validator rejects unsupported layout, dimensions, lengths, inks, reserved fields and RGB ranges')
    for name,valid_name in (('ART-01_A',True),('',False),('TOO-LONG-NAME',False),('@0:ART',False),('ART,S,W',False),('A*',False),('a',False)):
        m.ram[SYMS['name_buffer']:SYMS['name_buffer']+len(name)]=name.encode();set_byte(m,'name_length',len(name))
        cpu=run(m,'validate_filename');assert bool(cpu.p&1)!=valid_name,name
    checks.append('Native filename validation excludes DOS commands, wildcard paths and overlength names')
    raw=encode(bytes((i*13)&255 for i in range(32000)),palette,5,9)
    assert decode(raw)['palette']==palette
    for bad in (raw[:-1],raw+b'X',raw[:100]+bytes([raw[100]^1])+raw[101:]):
        try:decode(bad)
        except ValueError:pass
        else:raise AssertionError('Host native decoder accepted damaged file')
    m.ram[0xc800:0xc840]=raw[:64];m.vram[:32000]=raw[64:-2]
    m.ram[0x4000:0xbd00]=bytes([0x77])*32000;put(m,'undo_count',7);run(m,'commit_file')
    assert document(m)==raw[64:-2] and get(m,'disk_commit')==1 and word(m,'undo_count')==0
    assert get(m,'foreground')==5 and get(m,'background')==9
    checks.append('Validated load commit copies staged artwork, restores inks and starts clean history')
    report={'prg_sha256':hashlib.sha256(PRG).hexdigest(),'passed':len(checks),'checks':checks,'scope':'py65 execution / focused MMIO model; not timing validation'}
    (ROOT/'build/test-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
