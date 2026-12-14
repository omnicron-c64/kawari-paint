"""Independent raster and connected-component oracles for native geometry."""
from collections import deque
from math import isqrt
import hashlib,json,random
import test as t
from test_tools import set_pixel

def circle(a,b):
    r=isqrt((b[0]-a[0])**2+(b[1]-a[1])**2);x=r;y=0;d=1-r;out=set()
    while x>=y:
        for xx,yy in ((x,y),(y,x)):
            for sx in (-1,1):
                for sy in (-1,1):out.add((a[0]+sx*xx,a[1]+sy*yy))
        y+=1
        if d<0:d+=2*y+1
        else:x-=1;d+=2*(y-x)+1
    return out

def ellipse(p,q):
    x0,x1=sorted((p[0],q[0]));y0,y1=sorted((p[1],q[1]));a=x1-x0;b=y1-y0
    if not a or not b:return t.reference_line(p,q)
    odd=b&1;dx=4*(1-a)*b*b;dy=4*(odd+1)*a*a;err=dx+dy+odd*a*a
    y0+=(b+1)//2;y1=y0-odd;sy=8*a*a;sx=8*b*b;out=set()
    while True:
        out.update(((x1,y0),(x0,y0),(x0,y1),(x1,y1)));e2=2*err
        if e2<=dy:y0+=1;y1-=1;dy+=sy;err+=dy
        if e2>=dx or 2*err>dy:x0+=1;x1-=1;dx+=sx;err+=dx
        if x0>x1:break
    while y0-y1<b:
        y0+=1;y1-=1;out.update(((x0-1,y0),(x1+1,y0),(x0-1,y1),(x1+1,y1)))
    return out

def clipped(points,visible):return {(x,y) for x,y in points if 0<=x<320 and 0<=y<200 and (not visible or 4<=x<=273 and 14<=y<=181)}
def setup(reu=False,visible=False,doc=None):
    m=t.Memory((16384 if reu else 512)*1024);m.enabled=True
    t.set_byte(m,'ui_visible',int(visible));m.ram[0x4000:0xbd00]=doc or bytes(32000);t.run(m,'upload')
    return m

def shape(m,tool,a,b,color=9):
    t.set_byte(m,'tool',tool);t.put(m,'anchor_x',a[0]);t.set_byte(m,'anchor_y',a[1]);t.put(m,'end_x',b[0]);t.set_byte(m,'end_y',b[1]);t.set_byte(m,'ink',color)
    t.run(m,'draw_shape')

def flood_reference(doc,seed,color,visible=False):
    result=bytearray(doc);target=(doc[seed[1]*160+seed[0]//2]>>(0 if seed[0]&1 else 4))&15
    if target==color:return result
    q=deque([seed]);seen={seed}
    while q:
        x,y=q.popleft();set_pixel(result,x,y,color)
        for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if (xx,yy) in seen or not clipped({(xx,yy)},False):continue
            seen.add((xx,yy));v=(doc[yy*160+xx//2]>>(0 if xx&1 else 4))&15
            if v==target:q.append((xx,yy))
    return result

def fill(m,seed,color=7):
    t.put(m,'pointer_x',seed[0]);t.set_byte(m,'pointer_y',seed[1]);t.set_byte(m,'foreground',color);t.set_byte(m,'buttons',1)
    t.run(m,'render_status')
    t.run(m,'flood_fill',limit=20000000)

def main():
    checks=[];rng=random.Random(120)
    cases=[((0,0),(0,0)),((319,199),(0,0)),((160,100),(319,199)),((255,80),(256,81)),((4,14),(273,181)),((40,20),(40,180)),((20,50),(290,50)),((60,60),(63,63)),((8,14),(7,15)),((310,90),(20,12))]
    cases += [((rng.randrange(320),rng.randrange(200)),(rng.randrange(320),rng.randrange(200))) for _ in range(16)]
    for tool,oracle in ((6,circle),(7,ellipse)):
        for a,b in cases:
            m=setup();shape(m,tool,a,b);expected=bytearray(32000)
            for x,y in clipped(oracle(a,b),False):set_pixel(expected,x,y,9)
            assert t.document(m)==expected,(tool,a,b,[(x,y) for y in range(200) for x in range(320) if t.doc_pixel(m,x,y)!=((expected[y*160+x//2]>>(0 if x&1 else 4))&15)][:10])
            assert t.display(m)==t.composed(m) and m.ram[1]==0x35 and not t.get(m,'geometry_active')
        print(f'PASS raster tool {tool}',flush=True)
        checks.append(f'{"Circle" if tool==6 else "Ellipse"} matches independent integer oracle for {len(cases)} zero-size, degenerate, reversed, clipped, full-size and randomized shapes')
    for reu in (False,True):
        for tool,oracle in ((6,circle),(7,ellipse)):
            m=setup(reu,True);original=t.document(m);t.set_byte(m,'tool',tool);t.set_byte(m,'foreground',8);t.set_byte(m,'background',3);t.run(m,'render_status')
            for x,y in ((90,70),(150,120),(110,90)):
                t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.set_byte(m,'buttons',2);t.run(m,'dispatch')
                assert t.document(m)==original
                expected=bytearray(t.composed(m))
                for xx,yy in clipped(oracle((90,70),(x,y)),True):set_pixel(expected,xx,yy,15)
                assert t.display(m)==expected,(tool,reu,'preview')
            t.set_byte(m,'buttons',0);t.run(m,'dispatch');expected=bytearray(original)
            for xx,yy in clipped(oracle((90,70),(110,90)),True):set_pixel(expected,xx,yy,3)
            assert t.document(m)==expected and t.display(m)==t.composed(m),(tool,reu,'commit')
            t.run(m,'undo');assert t.document(m)==original and t.display(m)==t.composed(m)
    checks.append('Circle/ellipse moving previews restore exactly, retain right-button ink, commit once and undo in both memory profiles')
    # Multiple holes, branches and destination-colored islands, with a detached target island.
    maze=bytearray([0x22]*32000)
    for y in range(20,61):
        for x in range(20,91):
            if y in (20,60) or x%6 not in (0,1) or y%9==0:set_pixel(maze,x,y,0)
    for y in range(30,34):
        for x in range(50,54):set_pixel(maze,x,y,7)
    for y in range(100,110):
        for x in range(100,110):set_pixel(maze,x,y,0)
    for reu in (False,True):
        for visible,doc,seed,limit in ((False,bytes(32000),(0,0),2048),(True,bytes(32000),(100,100),2048),(False,maze,(20,20),2048),(False,maze,(20,20),1),(False,maze,(20,20),0)):
            print(f'Checking flood REU={reu}, UI={visible}, queue={limit}',flush=True)
            m=setup(reu,visible,doc);before=t.document(m);owners=bytes(m.ram[0xc000:0xc100]);brush=bytes(m.ram[0xe000:0xe800]);t.put(m,'flood_queue_limit',limit);fill(m,seed)
            assert t.document(m)==flood_reference(before,seed,7,visible),(reu,visible,limit,'fill')
            assert t.display(m)==t.composed(m),(reu,visible,limit,'display')
            assert bytes(m.ram[0xc000:0xc100])==owners,(reu,visible,limit,'owners')
            assert bytes(m.ram[0xe000:0xe800])==brush,(reu,visible,limit,'brush')
            assert m.ram[1]==0x35 and not t.get(m,'geometry_active') and not t.get(m,'geometry_lease')
            t.run(m,'undo');assert t.document(m)==before and t.display(m)==t.composed(m)
        checks.append(f'Flood fill matches connected-component oracle for full canvas, UI bounds, holes, disconnected regions and forced ring overflow (REU={reu})')
        m=setup(reu,False);before=t.document(m);m.keys={0x7f:0x7f};fill(m,(10,10));assert t.get(m,'geometry_abort') and t.document(m)!=before
        t.run(m,'undo');assert t.document(m)==before and t.display(m)==t.composed(m)
        fill(m,(10,10),0);assert not t.get(m,'vram_undo_valid') if not reu else t.word(m,'undo_count')==0
    checks.append('Run/Stop cancels between spans with exact undo; same-color fills leave history untouched')
    for tool,oracle in ((6,circle),(7,ellipse)):
        m=setup(False,False);t.set_byte(m,'pen_radius',3);t.set_byte(m,'ui_builtin_shape',0);shape(m,tool,(2,2),(20,10));expected=bytearray(32000)
        footprint={(x+dx,y+dy) for x,y in oracle((2,2),(20,10)) for dx in range(-3,4) for dy in range(-3,4)}
        for x,y in clipped(footprint,False):set_pixel(expected,x,y,9)
        assert t.document(m)==expected and t.display(m)==t.composed(m),'Sized geometric pen clipping'
    checks.append('Seven-pixel circle/ellipse outlines clip without row wrapping at the full-canvas origin')
    for row,mask,tool in ((0xfb,0x10,6),(0xfd,0x40,7),(0xfb,0x20,8)):
        m=setup();m.keys={row:255^mask};t.run(m,'keyboard');assert t.get(m,'tool')==tool
    for x,y,tool in ((303,76,6),(283,88,7),(284,66,8)):
        m=setup(False,True);t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.set_byte(m,'buttons',1);t.run(m,'dispatch');assert t.get(m,'tool')==tool
    m=setup();m.ram[0x4000:0xbd00]=bytes([0x55])*32000;t.run(m,'upload');m.keys={0xef:0xdf,0xfd:0x7f};t.run(m,'keyboard');assert not any(t.document(m));t.run(m,'undo');assert t.document(m)==bytes([0x55])*32000
    checks.append('C/E/F and toolbar select the three new tools; Shift+K clears with undo')
    m=setup(True,True,bytes([0x20])+bytes(31999));before=t.document(m);owner_before=bytearray(m.ram[0xc000:0xc100]);owner_before=bytes(c or 9 for c in owner_before);m.ram[0xc000:0xc100]=owner_before;fill(m,(20,20))
    assert t.get(m,'geometry_error')==1 and t.document(m)==before and t.word(m,'undo_count')==0 and bytes(m.ram[0xc000:0xc100])==owner_before
    checks.append('Scratch allocation failure preserves artwork, history and existing VRAM reservations')
    m=setup(False,True);t.set_byte(m,'tool',8);t.set_byte(m,'background',3);t.run(m,'render_status');t.put(m,'pointer_x',30);t.set_byte(m,'pointer_y',30);t.set_byte(m,'buttons',2);t.run(m,'dispatch',limit=20000000)
    assert t.document(m)==flood_reference(bytes(32000),(30,30),3,True);t.run(m,'dispatch');t.run(m,'undo');assert not any(t.document(m))
    checks.append('Right-button flood uses background ink and held fire cannot create another fill history entry')
    report={'passed':len(checks),'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'checks':checks}
    (t.ROOT/'build/geometry-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
