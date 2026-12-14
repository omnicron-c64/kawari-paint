"""Artist tools retain exact pixels under the new required-REU kernel."""
import hashlib,json
import test as t
from test_reu_kernel import setup,layers,frame
from test_geometry import circle,ellipse,clipped,shape,fill,flood_reference
from test_increment import solid
from test_creative import curve,point,spray_trace
from test_paths import gesture,document
from test_tools import set_pixel

def expected(points,color=7):
    raw=bytearray(32000)
    for x,y in clipped(points,False):set_pixel(raw,x,y,color)
    return bytes(raw)
def blank(m):
    m.ram[0x4000:0xbd00]=bytes(32000)
    for k in ('ui_custom_selected','pen_radius','eraser','buttons','last_buttons','preview_active','preview_mode','curve_stage','curve_cache_valid','p_active','p_count','stroke','ui_dotted'):t.set_byte(m,k,0)
    t.set_byte(m,'ui_builtin_shape',1);t.run(m,'upload')

def main():
    checks=[]
    for kb in (512,16384):
        m=setup(kb);guard=layers(m)
        for visible in (0,1):
            t.set_byte(m,'ui_visible',visible)
            for tool,oracle in ((6,circle),(7,ellipse),(9,lambda a,b:solid(circle(a,b))),(10,lambda a,b:solid(ellipse(a,b)))):
                for a,b in [((80,70),(140,110)),((255,80),(256,81)),((0,0),(319,199)),((30,40),(30,80))]:
                    blank(m);t.set_byte(m,'tool',tool);t.run(m,'render_status');t.run(m,'snapshot');shape(m,tool,a,b,color=7)
                    assert t.document(m)==expected(oracle(a,b)),(kb,visible,tool,a,b);frame(m)
                    t.run(m,'undo');assert t.document(m)==bytes(32000)
            for tool in (3,4,5):
                blank(m);t.set_byte(m,'tool',tool);t.run(m,'render_status');a,b=(20,30),(280,160);shape(m,tool,a,b,color=7)
                points=t.reference_line(a,b) if tool==3 else {(x,y) for y in range(30,161) for x in range(20,281) if tool==5 or x in (20,280) or y in (30,160)}
                assert t.document(m)==expected(points);frame(m)
        checks.append(f'Outlined/filled conics, lines and rectangles match independent pixels with full canvas/UI; undo retains all layer storage ({kb}KB)')
        blank(m);t.set_byte(m,'ui_visible',1)
        for tool in (13,14,15):
            blank(m);t.set_byte(m,'tool',tool);t.set_byte(m,'foreground',7);t.run(m,'render_status')
            points=[(40,40),(190,40),(120,90),(210,150),(40,150)];gesture(m,points,free=tool==15)
            assert t.document(m)==document(points,7,True,tool!=13);frame(m);t.run(m,'undo');assert not any(t.document(m))
        blank(m);t.set_byte(m,'tool',11);t.set_byte(m,'foreground',7);t.run(m,'render_status')
        for p,b in [((40,90),1),((230,90),1),((230,90),0),((120,30),0),((120,30),1),((120,30),0)]:point(m,p,b)
        assert t.document(m)==expected(curve((40,90),(120,30),(230,90)));frame(m);t.run(m,'undo')
        checks.append(f'Polygon/freehand and two-stage Bezier gestures commit exact pixels and undo with REU-loaded chrome ({kb}KB)')
        blank(m);t.set_byte(m,'tool',12);t.set_byte(m,'foreground',7);t.set_byte(m,'air_nozzle',2);t.set_byte(m,'air_density',1);t.run(m,'render_status')
        seed=t.word(m,'air_seed');trace,_=spray_trace(seed,(150,80),8,4,2)
        point(m,(150,80),1);point(m,(150,80),1);point(m,(150,80),0)
        assert t.document(m)==expected(trace);frame(m);t.run(m,'undo');assert not any(t.document(m))
        blank(m);border={(x,y) for x in range(30,221) for y in range(40,151) if x in (30,220) or y in (40,150)};raw=expected(border,2);m.ram[0x4000:0xbd00]=raw;t.run(m,'upload');fill(m,(100,100))
        assert t.document(m)==flood_reference(raw,(100,100),7,False);frame(m);t.run(m,'undo');assert t.document(m)==raw
        checks.append(f'Stationary airbrush and connected fill preserve canvas/chrome and match independent oracles ({kb}KB)')
        rows=[[2,0,3],[4,5,6]];blank(m);t.seed_brush(m,rows)
        for routine,oracle in [('flip_brush_x',[r[::-1] for r in rows]),('flip_brush_y',rows[::-1]),('rotate_brush',[list(r) for r in zip(*rows[::-1])]),('grow_brush',[[v for c in row for v in (c,c)] for row in rows for _ in (0,1)]),('shrink_brush',[r[::2] for r in rows[::2]])]:
            t.seed_brush(m,rows);t.set_byte(m,'tool',1);t.set_byte(m,'ui_custom_selected',1);before=t.document(m);t.run(m,routine);assert t.cache(m)==oracle and t.document(m)==before,(kb,routine,t.cache(m),oracle)
        assert layers(m)==guard
        checks.append(f'All standard auxiliary-CPU brush transforms keep document and four layer records intact ({kb}KB)')
    report={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks}
    (t.ROOT/'build/reu-art-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
