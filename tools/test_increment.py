"""Filled conics, clipped brush latency, and visible no-REU flood contracts."""
import hashlib,json,random
import test as t
from test_geometry import setup,shape,circle,ellipse,clipped,flood_reference,fill
from test_tools import set_pixel

def solid(points):
    rows={}
    for x,y in points:
        if y not in rows:rows[y]=[x,x]
        else:rows[y][0]=min(rows[y][0],x);rows[y][1]=max(rows[y][1],x)
    return {(x,y) for y,(lo,hi) in rows.items() for x in range(lo,hi+1)}
def main():
    checks=[];rng=random.Random(51)
    cases=[((0,0),(0,0)),((160,100),(319,199)),((4,14),(273,181)),((30,40),(30,80)),((25,25),(20,25)),((20,20),(25,21)),((255,50),(256,51)),((319,199),(0,0))]
    cases += [((rng.randrange(320),rng.randrange(200)),(rng.randrange(320),rng.randrange(200))) for _ in range(10)]
    for tool,oracle in ((9,circle),(10,ellipse)):
        for a,b in cases:
            m=setup();before=t.document(m);t.set_byte(m,'pen_radius',3);shape(m,tool,a,b);expected=bytearray(before)
            for x,y in clipped(solid(oracle(a,b)),False):set_pixel(expected,x,y,9)
            assert t.document(m)==expected and t.display(m)==t.composed(m),(tool,a,b)
            assert t.get(m,'pen_radius')==3 and not t.get(m,'geometry_active') and m.ram[1]==0x35
        checks.append(f'Filled conic tool {tool} matches {len(cases)} independent scanline oracles; pen size is retained and does not dilate fills')
    for reu in (False,True):
        for tool,oracle in ((9,circle),(10,ellipse)):
            m=setup(reu,True);t.set_byte(m,'tool',tool);t.set_byte(m,'foreground',9);t.set_byte(m,'background',3);t.run(m,'render_status');before=t.document(m)
            for a,b in [((80,70),(130,110)),((80,70),(140,120))]:
                if not t.get(m,'preview_active'):t.put(m,'pointer_x',a[0]);t.set_byte(m,'pointer_y',a[1]);t.set_byte(m,'buttons',2);t.run(m,'dispatch')
                t.put(m,'pointer_x',b[0]);t.set_byte(m,'pointer_y',b[1]);t.run(m,'dispatch');assert t.document(m)==before
                expected=bytearray(t.composed(m))
                for x,y in clipped(oracle(a,b),True):set_pixel(expected,x,y,15)
                assert t.display(m)==expected
            t.set_byte(m,'buttons',0);t.run(m,'dispatch');expected=bytearray(before)
            for x,y in clipped(solid(oracle(a,b)),False):set_pixel(expected,x,y,3)
            assert t.document(m)==expected and t.display(m)==t.composed(m)
            t.run(m,'undo');assert t.document(m)==before and t.display(m)==t.composed(m)
    checks.append('Filled conic previews remain reversible outlines; foreground/background commit and undo work in both memory profiles')
    for row,mask,tool in ((0xfb,0x10,9),(0xfd,0x40,10)):
        for shift in ({0xfd:0x7f},{0xbf:0xef}):
            m=setup();m.keys={row:255^mask}
            for column,bits in shift.items():m.keys[column]=m.keys.get(column,255)&bits
            t.run(m,'keyboard');assert t.get(m,'tool')==tool
    for x,y,tool in ((315,83,9),(295,95,10)):
        m=setup(False,True);t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.set_byte(m,'buttons',1);t.run(m,'dispatch');assert t.get(m,'tool')==tool
    checks.append('Either Shift+C/Shift+E and dedicated toolbar buttons select filled circles/ellipses')
    timings=[]
    for reu in (False,True):
        for mode in (0,2):
            pattern=[[(x*3+y*5)&15 for x in range(48)] for y in range(43)]
            for visible,x,y in ((True,150,100),(True,240,100),(True,273,181),(False,319,199),(True,255,170)):
                m=setup(reu,visible,bytes((i*13+i//160)&255 for i in range(32000)));t.seed_brush(m,pattern);t.set_byte(m,'tool',1);t.set_byte(m,'brush_mode',mode);t.run(m,'render_status');before=t.document(m);base=t.display(m)
                t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);blits=m.blits;cpu=t.run(m,'brush_preview_show');assert m.blits==blits+1
                expected=bytearray(base)
                for yy,row in enumerate(pattern):
                    for xx,c in enumerate(row):
                        if (mode==0 and c==0) or not clipped({(x+xx,y+yy)},visible):continue
                        set_pixel(expected,x+xx,y+yy,c)
                assert t.display(m)==expected and t.document(m)==before
                assert (t.get(m,'brush_width'),t.get(m,'brush_height'),t.get(m,'brush_stride'))==(48,43,24)
                t.run(m,'brush_preview_hide');assert t.display(m)==base
                t.put(m,'px',x);t.set_byte(m,'py',y);t.set_byte(m,'buttons',1);blits=m.blits;cpu=t.run(m,'stamp_brush');assert m.blits>=blits
                expected_doc=bytearray(before)
                for yy,row in enumerate(pattern):
                    for xx,c in enumerate(row):
                        if (mode==0 and c==0) or not clipped({(x+xx,y+yy)},False):continue
                        set_pixel(expected_doc,x+xx,y+yy,c)
                assert t.document(m)==expected_doc and t.display(m)==t.composed(m)
                timings.append({'reu':reu,'mode':mode,'position':[x,y],'cycles':cpu.processorCycles})
        checks.append(f'Edge feedback uses the blitter; stamps paint hidden pixels, preserve boundary nibbles/UI and restore dimensions (REU={reu})')
    assert all(row['cycles']>0 for row in timings)
    checks.append('Recorded bounded and UI-crossing stamp costs; hidden document pixels are painted with CPU fallback')
    for visible in (False,True):
        m=setup(False,visible);m[0xd011]=0x1b;m[0xd037]=0x50;m.video_control_writes.clear();fill(m,(30,30))
        assert t.document(m)==flood_reference(bytes(32000),(30,30),7,visible)
        assert m.video_control_writes==[] and m.ram[0xd011]==0x1b and m.ram[0xd037]==0x50
        assert t.display(m)==t.composed(m)
        assert not t.get(m,'geometry_lease')
        t.run(m,'undo');assert not any(t.document(m))
    checks.append('No-REU fills keep display registers enabled, show hardware-filled spans, retain brush ownership and undo exactly')
    report={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks,'stamp_cpu_cycles':timings}
    (t.ROOT/'build/increment-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
