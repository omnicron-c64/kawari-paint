"""Independent Bezier/spray/pointer oracles and native gesture contracts."""
import hashlib,json,random
from pathlib import Path
import test as t
from test_geometry import setup,clipped
from test_tools import set_pixel
from test_ui import click,key
from pointer_assets import ROWS

def curve_trace(a,b,c):
    points=[tuple(((32-i)**2*a[d]+2*i*(32-i)*b[d]+i*i*c[d]+512)//1024 for d in (0,1)) for i in range(33)]
    return [p for start,end in zip(points,points[1:]) for p in sorted(t.reference_line(start,end),key=lambda p:abs(p[0]-start[0])+abs(p[1]-start[1]))]

def curve(a,b,c):return set(curve_trace(a,b,c))

def spray_trace(seed,center,radius,density,frames):
    out=[]
    def rand():
        nonlocal seed
        seed=(seed>>1)^(0xb400 if seed&1 else 0)
        return seed&255
    for _ in range(frames):
        for _ in range(density):
            x=(rand()&(2*radius-1))-radius;y=(rand()&(2*radius-1))-radius
            if x*x+y*y<=radius*radius:out.append((center[0]+x,center[1]+y))
    return out,seed

def spray(seed,center,radius,density,frames):
    out,seed=spray_trace(seed,center,radius,density,frames)
    return set(out),seed

def point(m,p,button=0):
    t.put(m,'pointer_x',p[0]);t.set_byte(m,'pointer_y',p[1]);t.set_byte(m,'buttons',button);t.run(m,'dispatch')

def check_pixels(m,points,color):
    doc=bytearray(32000)
    for x,y in clipped(points,False):set_pixel(doc,x,y,color)
    assert t.document(m)==doc,'Independent document oracle mismatch'
    assert t.display(m)==t.composed(m),'Display/UI differs from canonical artwork'

def main():
    checks=[]
    rng=random.Random(713)
    for visible in (False,True):
        for _ in range(24):
            m=setup(False,visible);t.set_byte(m,'tool',11);t.set_byte(m,'ink',7);t.run(m,'render_status')
            a,b,c=[(rng.randrange(4,274),rng.randrange(14,182)) for _ in range(3)] if visible else [(rng.randrange(320),rng.randrange(200)) for _ in range(3)]
            for name,p in [('anchor',a),('curve_control',b),('end',c)]:t.put(m,name+'_x',p[0]);t.set_byte(m,name+'_y',p[1])
            t.run(m,'draw_curve');check_pixels(m,curve(a,b,c),7)
    print('PASS group',len(checks)+1,flush=True);checks.append('48 randomized full-page/windowed Beziers match independent weighted-coordinate and Bresenham oracles')
    for reu in (False,True):
        m=setup(reu,True);t.set_byte(m,'tool',11);t.set_byte(m,'foreground',5);t.run(m,'render_status')
        point(m,(40,90),1);point(m,(230,90),1);assert not any(t.document(m))
        point(m,(230,90),0);assert t.get(m,'curve_stage')==1 and t.get(m,'preview_active') and not any(t.document(m))
        for p in [(120,30),(170,170),(80,25)]:point(m,p);assert not any(t.document(m))
        point(m,(120,30),1);point(m,(120,30),0);assert not t.get(m,'curve_stage') and not t.get(m,'preview_active')
        check_pixels(m,curve((40,90),(120,30),(230,90)),5);t.run(m,'undo');assert not any(t.document(m))
        point(m,(40,90),2);point(m,(230,90),2);point(m,(230,90),0);point(m,(100,30),2);point(m,(100,30),0);assert not any(t.document(m)) and t.display(m)==t.composed(m)
        point(m,(40,90),1);point(m,(230,90),1);point(m,(230,90),0);key(m,0x7f,0x80);assert not t.get(m,'preview_active') and t.display(m)==t.composed(m)
    print('PASS group',len(checks)+1,flush=True);checks.append('Two-stage curves preview without edits, commit one undoable gesture, cancel by right button and Run/Stop on both memory profiles')
    m=setup(False,True);t.seed_brush(m,[[2,0,3],[4,5,6]]);before=bytes(m.ram[0xe000:0xe800]);t.set_byte(m,'tool',11);t.set_byte(m,'ui_custom_selected',1)
    for name,p in [('anchor',(30,80)),('curve_control',(90,20)),('end',(180,100))]:t.put(m,name+'_x',p[0]);t.set_byte(m,name+'_y',p[1])
    t.set_byte(m,'ink',1);t.run(m,'render_status');t.run(m,'snapshot');t.run(m,'draw_curve');expected=bytearray(32000)
    for x,y in curve_trace((30,80),(90,20),(180,100)):
        for yy,row in enumerate([[2,0,3],[4,5,6]]):
            for xx,c in enumerate(row):
                if c:set_pixel(expected,x+xx,y+yy,c)
    assert t.document(m)==expected and t.display(m)==t.composed(m) and bytes(m.ram[0xe000:0xe800])==before
    t.run(m,'undo');assert not any(t.document(m))
    t.set_byte(m,'background',3)
    point(m,(30,80),2);point(m,(180,100),2);point(m,(180,100));point(m,(90,20));point(m,(90,20),1);point(m,(90,20))
    expected=bytearray(32000)
    for x,y in curve_trace((30,80),(90,20),(180,100)):
        for yy,row in enumerate([[2,0,3],[4,5,6]]):
            for xx,c in enumerate(row):
                if c:set_pixel(expected,x+xx,y+yy,3)
    assert t.document(m)==expected and bytes(m.ram[0xe000:0xe800])==before
    t.run(m,'undo');assert not any(t.document(m))
    print('PASS group',len(checks)+1,flush=True);checks.append('Bezier curves use the current transparent custom brush without changing its cache and undo exactly')
    for radius_index in range(4):
        for visible,center in [(True,(4,14)),(True,(273,181)),(False,(319,199)),(False,(0,0)),(True,(150,80))]:
            m=setup(False,visible);t.set_byte(m,'tool',12);t.set_byte(m,'foreground',6);t.set_byte(m,'air_nozzle',radius_index);t.set_byte(m,'air_density',3)
            t.run(m,'render_status');seed=t.word(m,'air_seed');frames=12
            for _ in range(frames):point(m,center,1)
            point(m,center,0);pixels,newseed=spray(seed,center,2<<radius_index,16,frames)
            check_pixels(m,pixels,6);assert t.word(m,'air_seed')==newseed;t.run(m,'undo');assert not any(t.document(m))
    for button in (1,2):
        m=setup(False,True);rows=[[2,0,3],[4,5,6]];t.seed_brush(m,rows);cache=bytes(m.ram[0xe000:0xe800]);t.set_byte(m,'ui_custom_selected',1);t.set_byte(m,'tool',12);t.set_byte(m,'background',3);t.set_byte(m,'air_density',2);t.run(m,'render_status');seed=t.word(m,'air_seed')
        for _ in range(20):point(m,(150,80),button)
        point(m,(150,80));expected=bytearray(32000)
        for x,y in spray_trace(seed,(150,80),8,8,20)[0]:
            for yy,row in enumerate(rows):
                for xx,c in enumerate(row):
                    if c:set_pixel(expected,x+xx,y+yy,3 if button==2 else c)
        assert t.document(m)==expected and t.display(m)==t.composed(m) and bytes(m.ram[0xe000:0xe800])==cache
        t.run(m,'undo');assert not any(t.document(m))
    m=setup(False,True);t.set_byte(m,'tool',12);t.set_byte(m,'pen_radius',1);t.set_byte(m,'ui_builtin_shape',0);t.run(m,'render_status');seed=t.word(m,'air_seed')
    for _ in range(12):point(m,(150,80),1)
    point(m,(150,80));expected=bytearray(32000)
    for x,y in spray_trace(seed,(150,80),8,4,12)[0]:
        for yy in range(y-1,y+2):
            for xx in range(x-1,x+2):set_pixel(expected,xx,yy,1)
    assert t.document(m)==expected and t.display(m)==t.composed(m)
    print('PASS group',len(checks)+1,flush=True);checks.append('20 spray cases plus current built-in/custom brush splats match an independent deterministic circular-nozzle oracle at all sizes, clipped edges and full canvas; each stroke undoes once')
    m=setup(False,True,bytes([0x77])*32000);t.set_byte(m,'tool',12);t.set_byte(m,'air_density',3);t.set_byte(m,'air_nozzle',2);t.run(m,'render_status');seed=t.word(m,'air_seed')
    for _ in range(20):point(m,(120,80),2)
    point(m,(120,80));expected=bytearray([0x77])*32000
    for x,y in spray(seed,(120,80),8,16,20)[0]:set_pixel(expected,x,y,0)
    assert t.document(m)==expected and expected!=bytes([0x77])*32000;t.run(m,'undo');assert t.document(m)==bytes([0x77])*32000
    print('PASS group',len(checks)+1,flush=True);checks.append('Right-button spray erases a painted region with the actual background color and restores it with undo')
    m=setup(False,True);click(m,304,65,2);assert t.get(m,'tool')==12 and t.get(m,'air_density')==2
    for _ in range(3):t.run(m,'grow_brush')
    assert t.get(m,'air_nozzle')==3
    t.run(m,'shrink_brush');assert t.get(m,'air_nozzle')==2
    assert t.display(m)==t.composed(m) and not any(t.document(m))
    key(m,0x7f,0x40);assert t.get(m,'tool')==11
    key(m,0xfd,0x04);assert t.get(m,'tool')==12
    click(m,108,5);assert t.get(m,'ui_menu')==3
    click(m,112,24);assert t.get(m,'brush_mode')==1 and not t.get(m,'preview_active') and not t.get(m,'ui_menu')
    t.set_byte(m,'tool',11);click(m,294,16,2);point(m,(50,50),1);point(m,(55,50),1);point(m,(55,50))
    assert t.get(m,'pen_radius')==3 and not t.get(m,'ui_resize_armed') and not t.get(m,'preview_active') and not any(t.document(m))
    print('PASS group',len(checks)+1,flush=True);checks.append('Curve Q / airbrush A and icons select, airbrush right-click cycles density, +/- changes nozzle size and status remains exact')
    for reu in (False,True):
        m=setup(reu,True);m.overlay[0x88]=3;t.run(m,'pointer_init')
        assert t.get(m,'pointer_cap')==2 and m.overlay[0xe0]==1 and m.ram[0xd015]==1 and m.ram[0x7f8]==0x1b
        addr=0xfd00 if reu else 0xff80
        assert m.vram[addr:addr+64]==bytes(a|b for a,b in zip(m.ram[0x740:0x780],m.ram[0x780:0x7c0])) and not any(m.vram[addr+64:addr+128])
        assert ((m.overlay[0xe8]+256*(m.overlay[0xe1]&1)+0x1b)&511)*128==addr
        assert m.overlay[0xd0]==0 and m.overlay[0xd1]==0x21
        if reu:
            assert m.ram[0xc0fd]==9
            t.seed_brush(m,[[1,2,3],[4,5,6]]);t.run(m,'rotate_brush');assert t.cache(m)==[[4,1],[5,2],[6,3]] and m.ram[0xc0fd]==9 and m.overlay[0xe0]==1
        else:
            undo=bytes(m.vram[0x7d00:0xfa00])
            t.seed_brush(m,[[2]*64 for _ in range(44)]);assert m.overlay[0xe0]==1
            t.seed_brush(m,[[2]*64 for _ in range(45)]);assert m.overlay[0xe0]==0
            rows=[[1+(x+y)%14 for x in range(64)] for y in range(48)];t.seed_brush(m,rows)
            assert m.overlay[0xe0]==0 and m.ram[0xd015]==7 and m.vram[0x7d00:0xfa00]==undo
            t.seed_brush(m,[[2,1,3],[1,2,3]]);assert m.overlay[0xe0]==1 and m.ram[0xd015]==1
        for x,y in [(0,0),(231,1),(232,199),(255,50),(256,100),(319,199)]:
            t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.run(m,'cursor');assert m.ram[0xd000]==m.ram[0xd002]==m.ram[0xd004]==(x+24)&255 and m.ram[0xd010]==(7 if x+24>=256 else 0)
        assert not any(t.document(m))
    print('PASS group',len(checks)+1,flush=True);checks.append('Enhanced pointer uses capability bit, correct extra-plane addressing/palette and separate REU reservation; maximum no-REU brush falls back without reducing brush/undo capacity')
    m=setup(False,True);t.run(m,'pointer_init');m.ram[0x6c0:0x7c0]=bytes([32])*256;t.run(m,'pointer_init');assert m.ram[0xd015]==7 and not t.get(m,'pointer_cap')
    for y,row in enumerate(ROWS):
        for x,c in enumerate(row):
            bit=1<<(7-x%8);mask=[bool(m.ram[a+y*3+x//8]&bit) for a in (0x700,0x740,0x780)]
            assert sum(mask)==(c!='.') and (not any(mask) or mask['KWR'.index(c)])
    print('PASS group',len(checks)+1,flush=True);checks.append('Firmware 1.20 fallback reconstructs all three Workbench-style colors at full horizontal resolution without changing artwork or palette')
    result={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks};(t.ROOT/'build/creative-test-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
