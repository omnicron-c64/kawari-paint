"""Execute the required-REU kernel against bounded, independent data oracles."""
import json,hashlib
from py65.devices.mpu6502 import MPU
import test as t
from test_palette import until,expected as yuv_expected
from test_tools import set_pixel

def boot(kb):
    m=t.Memory(kb*1024,prepare=False);m.reu[:]=bytes([0xa5])*len(m.reu)
    m.ram[0x801:0x8400]=t.PRG[2:];cpu=MPU(memory=m,pc=t.SYMS['entry'])
    for _ in range(3000000):
        if cpu.pc in (t.SYMS['ready'],t.SYMS['startup_halt']):return m,cpu.pc==t.SYMS['ready']
        before=cpu.processorCycles;cpu.step();m.tick(cpu.processorCycles-before)
    raise AssertionError(('boot timed out',kb))

def base(m,owner):return t.get(m,'reu_arena_bank')*65536+m.ram[t.SYMS['reu_obj_start']+owner]*8192
def setup(kb=512):
    m=t.Memory(kb*1024);m.enabled=True;t.run(m,'vram_init');t.run(m,'upload');return m
def layers(m):return bytes(m.reu[base(m,2):base(m,6)])
def frame(m):assert t.display(m)==t.composed(m)
def io(m,owner,cpu,offset,length,command=0x90):
    for k,v in [('rk_cpu',cpu),('rk_object_offset',offset),('rk_length',length)]:t.put(m,k,v)
    return t.run(m,'reu_object_dma',a=owner,x=command)

def main():
    checks=[]
    for kb in (0,128,256):
        m,ok=boot(kb);assert not ok and bytes(m.reu)==bytes([0xa5])*len(m.reu)
        assert not t.get(m,'reu_kernel_ready') and not t.get(m,'module_load_count')
        assert bytes(m.ram[0x5c0:0x5c0+len(b'512 KB REU REQUIRED')])==bytes(c&63 for c in b'512 KB REU REQUIRED')
    checks.append('No REU, 128KB and 256KB stop at a legible minimum-memory message without allocating or changing REU contents')
    for kb in (512,1024,2048,4096,8192,16384):
        m,ok=boot(kb);assert ok and t.word(m,'reu_total_slots')==kb//32 and t.word(m,'capacity')==kb//32-10
        assert t.word(m,'reu_history_slots')==kb//32-10
        arena=t.get(m,'reu_arena_bank')*65536
        assert arena==(kb-320)*1024 and bytes(m.reu[:arena])==bytes([0xa5])*arena
        assert list(m.ram[t.SYMS['reu_page_owner']:t.SYMS['reu_page_owner']+40])==[1]*8+[2]*5+[3]*5+[4]*5+[5]*5+[6]*4+[7]*4+[0]*4
        for owner in range(2,6):
            p=base(m,owner);assert not any(m.reu[p:p+32000])
            assert m.reu[p+32000:p+40000]==bytes([255 if owner==2 else 0])*8000
            assert not any(m.reu[p+40000:p+40960])
        assert t.document(m)==bytes(32000);frame(m)
    checks.append('512KB through 16MB boot; pinned system/brush/composite regions and four complete 40KB layer records are disjoint from unchanged undo space')
    m=setup();before=bytes(m.reu);mapping=lambda:bytes(m.ram[t.SYMS['reu_page_owner']:t.SYMS['reu_page_owner']+40])
    for owner,n in ((0,1),(16,1),(8,0),(8,41),(1,1)):
        old=mapping();assert t.run(m,'reu_alloc',a=owner,y=n).p&1 and mapping()==old
    assert not t.run(m,'reu_alloc',a=8,y=1).p&1
    assert not t.run(m,'reu_alloc',a=9,y=2).p&1
    assert not t.run(m,'reu_alloc',a=10,y=1).p&1
    assert t.run(m,'reu_alloc',a=11,y=1).p&1
    assert not t.run(m,'reu_free',a=8).p&1 and not t.run(m,'reu_free',a=10).p&1
    old=mapping();assert t.run(m,'reu_alloc',a=11,y=2).p&1 and mapping()==old
    assert not t.run(m,'reu_free',a=9).p&1
    assert not t.run(m,'reu_alloc',a=11,y=4).p&1
    assert t.run(m,'reu_alloc',a=11,y=1).p&1
    for owner in range(1,8):assert t.run(m,'reu_free',a=owner).p&1
    m.ram[t.SYMS['reu_page_owner']+39]=12;old=mapping()
    assert t.run(m,'reu_free',a=11).p&1 and mapping()==old
    assert bytes(m.reu)==before
    m.ram[t.SYMS['reu_page_owner']+39]=11
    m.ram[t.SYMS['reu_obj_pages']+11]=1;old=mapping();assert t.run(m,'reu_free',a=11).p&1 and mapping()==old
    m.ram[t.SYMS['reu_obj_pages']+11]=0;assert t.run(m,'reu_alloc',a=11,y=1).p&1 and mapping()==old
    checks.append('First-fit allocation, duplicate/invalid requests, pinned frees, fragmentation, exhaustion and atomic rejection of inconsistent ownership')
    for kb in (512,16384):
        m=setup(kb);doc=bytes((i*29+i//160)&255 for i in range(32000));m.ram[0x4000:0xbd00]=doc
        original_layers=layers(m);arena=t.get(m,'reu_arena_bank')*65536;prefix=bytes(m.reu[:arena])
        for owner in range(2,6):
            assert not io(m,owner,0x4000,0,32000).p&1
            assert m.reu[base(m,owner):base(m,owner)+32000]==doc
            mask=bytes((i*17+owner)&255 for i in range(1792));m.ram[0xc800:0xcf00]=mask
            assert not io(m,owner,0xc800,32000,1792).p&1
            m.ram[0xc800:0xcf00]=bytes(1792)
            assert not io(m,owner,0xc800,32000,1792,0x91).p&1 and m.ram[0xc800:0xcf00]==mask
        before=bytes(m.reu);oldram=bytes(m.ram)
        for args in [(1,0x4000,0,1),(2,0x4000,0,0),(2,0x4000,40000,1),(2,0x4000,65535,2),(2,0xbcff,0,2),(2,0xcf00,0,1),(2,0xe7ff,0,2),(2,0xd000,0,1),(2,0x4000,0,32001),(15,0x4000,0,1)]:
            transfers=len(m.transfers);assert io(m,*args).p&1 and len(m.transfers)==transfers,args
            assert bytes(m.reu)==before and t.document(m)==doc
        assert bytes(m.reu[:arena])==prefix
        n=len(m.transfers);m.ram[t.SYMS['reu_obj_pages']+2]=1;assert io(m,2,0x4000,0,32000).p&1 and len(m.transfers)==n
        m.ram[t.SYMS['reu_obj_pages']+2]=5
    checks.append('Bounded four-layer pixel/mask transfers reach high REU banks; zero/wrapped lengths, layer padding, code/I/O buffers and module writes are rejected before DMA')
    for kb in (512,16384):
        m=setup(kb);t.seed_brush(m,[[2,0,3],[4,5,6]]);doc=bytes((i*7)&255 for i in range(32000));m.ram[0x4000:0xbd00]=doc;t.run(m,'upload')
        workspace=bytes((i*73+9)&255 for i in range(1792));m.ram[0xc800:0xcf00]=workspace
        guarded_layers=layers(m);brush=t.cache(m);t.run(m,'snapshot');history=bytes(m.reu[:t.get(m,'reu_arena_bank')*65536])
        for _ in range(3):
            t.run(m,'render_ui');assert m.ram[0xc800:0xcf00]==workspace
            until(m,'palette_editor','pal_loop');assert t.get(m,'module_active')==7
            transfers=len(m.transfers);assert io(m,3,0xcb00,0,1,0x91).p&1 and len(m.transfers)==transfers
            rgb=bytes(m.overlay[64:128]);yuv=bytes(m.overlay[160:208])
            t.set_byte(m,'pal_slot',2);t.put(m,'pointer_x',222);until(m,'pal_slider','pal_loop',x=0)
            t.run(m,'pal_cancel_key')
            assert not t.get(m,'module_active') and m.ram[0xc800:0xcf00]==workspace
            assert bytes(m.overlay[64:128])==rgb and bytes(m.overlay[160:208])==yuv
            assert t.document(m)==doc and t.cache(m)==brush;frame(m)
        assert layers(m)==guarded_layers and bytes(m.reu[:len(history)])==history
        t.run(m,'undo');assert t.document(m)==doc
    checks.append('Repeated palette-code/chrome-data switching restores all 1792 shared bytes across nested loads, exact RGB/YUV cancellation, brush, artwork, layers and undo')
    m=setup();workspace=bytes((i*53)&255 for i in range(1792));m.ram[0xc800:0xcf00]=workspace
    for bad in (0,3,255):
        n=len(m.transfers);assert t.run(m,'module_load',a=bad).p&1 and len(m.transfers)==n
    t.set_byte(m,'module_busy',1);t.set_byte(m,'module_id',1);assert t.run(m,'module_load',a=2).p&1 and t.get(m,'module_id')==1;t.set_byte(m,'module_busy',0)
    for ident,length in ((1,0),(1,1793),(2,1025),(2,1)):
        lo=t.SYMS['module_length_lo']+ident;hi=t.SYMS['module_length_hi']+ident;old=(m.ram[lo],m.ram[hi]);m.ram[lo]=length&255;m.ram[hi]=length>>8
        n=len(m.transfers);assert t.run(m,'module_load',a=ident).p&1 and len(m.transfers)==n and not t.get(m,'module_busy')
        m.ram[lo],m.ram[hi]=old
    t.set_byte(m,'reu_kernel_ready',0);n=len(m.transfers);t.run(m,'palette_editor');t.run(m,'render_ui');assert len(m.transfers)==n;t.set_byte(m,'reu_kernel_ready',1)
    initialized=bytes(m.reu);n=len(m.transfers);t.run(m,'reu_kernel_init');assert bytes(m.reu)==initialized and len(m.transfers)==n
    arena=t.get(m,'reu_arena_bank')*65536;m.reu[arena+0x800+17]^=1
    t.run(m,'palette_editor');assert t.get(m,'module_error')==3 and not t.get(m,'module_active') and m.ram[0xc800:0xcf00]==workspace
    m.reu[arena+0x800+17]^=1;m.reu[arena+23]^=1
    t.run(m,'render_ui');assert t.get(m,'module_error')==3 and m.ram[0xc800:0xcf00]==workspace
    m.reu[arena+23]^=1;t.run(m,'render_ui');assert not t.get(m,'module_error')
    checks.append('Invalid/busy module requests and corrupted cached code/data never execute; workspace survives failure and a repaired cache reloads')
    m=setup();guarded=bytes(m.reu[t.get(m,'reu_arena_bank')*65536:]);states=[]
    for i in range(10):
        m.ram[0x4000:0xbd00]=bytes([i])*32000;states.append(bytes([i])*32000);t.run(m,'snapshot')
    assert t.word(m,'undo_count')==6 and t.word(m,'next_slot')==4
    for expected in states[-6:][::-1]:t.run(m,'undo');assert t.document(m)==expected
    assert t.word(m,'undo_count')==0
    for label,value in [('slot',6),('slot',65535)]:
        t.put(m,label,value);n=len(m.transfers);assert t.run(m,'reu_setup').p&1 and len(m.transfers)==n
    for label,value in [('next_slot',6),('undo_count',7)]:
        t.put(m,'next_slot',0);t.put(m,'undo_count',0);t.put(m,label,value);n=len(m.transfers);t.run(m,'snapshot');assert len(m.transfers)==n
    # Scratch pages can change during rendering, but all owned object data must
    # stay unchanged by the undo ring.
    assert m.reu[base(m,2):]==guarded[base(m,2)-t.get(m,'reu_arena_bank')*65536:]
    checks.append('Six-slot minimum-memory undo wraps correctly; invalid ring/slot metadata cannot DMA into the reserved arena')
    report={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks,'scope':'Native 6510 execution and focused MMIO model; VICE verification separate'}
    (t.ROOT/'build/reu-kernel-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

