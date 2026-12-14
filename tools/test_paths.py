"""Independent even-odd path raster, gesture, clipping and UI-transport checks."""
from fractions import Fraction
from pathlib import Path
import hashlib,json,random
import test as t
from test_geometry import setup,clipped
from test_ui import click,key
from test_creative import point
from test_tools import set_pixel

def trace(points):
    return [p for a,b in zip(points,points[1:]+points[:1]) for p in sorted(t.reference_line(a,b),key=lambda p:abs(p[0]-a[0])+abs(p[1]-a[1]))]

def polygon(points,filled=True):
    out=set(trace(points))
    if not filled:return out
    for y in range(min(p[1] for p in points),max(p[1] for p in points)):
        xs=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if min(a[1],b[1])<=y<max(a[1],b[1]):xs.append(Fraction(a[0])+Fraction((b[0]-a[0])*(y-a[1]),b[1]-a[1]))
        xs.sort();assert len(xs)%2==0
        for l,r in zip(xs[::2],xs[1::2]):out.update((x,y) for x in range(-(-l.numerator//l.denominator),r.numerator//r.denominator+1))
    return out

def document(points,color,visible,filled=True):
    out=bytearray(32000)
    for x,y in clipped(polygon(points,filled),visible):set_pixel(out,x,y,color)
    return bytes(out)

def seed(m,points,tool=14,color=7):
    t.set_byte(m,'tool',tool);t.set_byte(m,'p_count',len(points));t.set_byte(m,'p_miny',min(p[1] for p in points));t.set_byte(m,'p_maxy',max(p[1] for p in points));t.set_byte(m,'ink',color)
    for i,(x,y) in enumerate(points):m.ram[0xc800+i]=x&255;m.ram[0xc900+i]=x>>8;m.ram[0xca00+i]=y
    t.run(m,'render_status');t.run(m,'path_render')
    if tool!=13:t.run(m,'path_fill')

def gesture(m,points,free=False,button=1,close_first=False):
    if free:
        for p in points:point(m,p,button)
        point(m,points[-1])
    else:
        for p in points:point(m,p,button if not t.get(m,'p_active') else 1);point(m,p)
        if close_first:point(m,points[0],1);point(m,points[0])
        else:point(m,points[-1],2);point(m,points[-1])

def main():
    checks=[]
    from chrome_codec import encode,decode
    ui=(t.ROOT/'build/ui.bin').read_bytes();stream=(t.ROOT/'build/chrome.bin').read_bytes();assert stream==encode(ui)
    for tag in (1,173):
        art=bytes((i*tag+i//160)&255 for i in range(32000));out=decode(stream,art)
        for y in range(200):
            for x in range(160):assert out[y*160+x]==(art if 14<=y<182 and 2<=x<137 else ui)[y*160+x]
    print('PASS paths group',len(checks)+1,flush=True);checks.append('UI-only LZ transport reproduces every template byte while retaining arbitrary artwork; backreferences never source canvas pixels')
    shapes=[[(20,20),(260,20),(260,170),(150,90),(20,170)],[(20,20),(260,170),(20,170),(260,20)],[(40,40),(180,40),(180,70),(80,70),(80,150),(40,150)],[(100,20),(100,160),(100,160),(240,160),(240,20)],[(0,0),(319,0),(319,199),(0,199)],[(20,20),(250,110),(20,110),(250,20),(135,175)]]
    rng=random.Random(803)
    shapes += [[(rng.randrange(320),rng.randrange(200)) for _ in range(rng.randrange(3,12))] for _ in range(12)]
    for visible in (False,True):
        for pts in shapes:
            # Direct raster API clips spans as well as outlines to the canvas.
            if visible:pts=[(max(4,min(273,x)),max(14,min(181,y))) for x,y in pts]
            m=setup(False,visible);seed(m,pts);assert t.document(m)==document(pts,7,visible),(visible,pts)
            assert t.display(m)==t.composed(m)
    print('PASS paths group',len(checks)+1,flush=True);checks.append('36 full-page/windowed concave, self-crossing, repeated/horizontal/vertical and randomized polygons match exact Fraction scan conversion plus boundary oracle')
    pts=[(40,40),(200,40),(130,85),(210,150),(40,150)]
    for reu in (False,True):
        for tool in (13,14,15):
            for button in (1,2):
                m=setup(reu,True);t.set_byte(m,'foreground',5);t.set_byte(m,'background',3);t.set_byte(m,'tool',tool);t.run(m,'render_status')
                if tool!=15:
                    for p in pts:point(m,p,button if not t.get(m,'p_active') else 1);point(m,p);assert not any(t.document(m))
                    point(m,pts[-1],2);point(m,pts[-1])
                else:gesture(m,pts,True,button)
                assert not t.get(m,'p_active') and not t.get(m,'preview_active')
                assert t.document(m)==document(pts,3 if button==2 else 5,True,tool!=13),(reu,tool,button)
                assert t.display(m)==t.composed(m);t.run(m,'undo');assert not any(t.document(m))
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Outline/filled polygon and filled-freehand gestures preserve FG/BG from the first button, commit one exact shape and undo on REU/no-REU profiles')
    m=setup(False,True);t.set_byte(m,'tool',14);t.run(m,'render_status');gesture(m,pts,close_first=True);assert t.document(m)==document(pts,1,True)
    t.run(m,'undo');point(m,(40,40),1);point(m,(40,40));point(m,(210,130));assert not any(t.document(m));key(m,0x7f,0x80);assert not t.get(m,'p_active') and t.display(m)==t.composed(m)
    point(m,(40,40),1);point(m,(40,40));point(m,(10,5),1);point(m,(10,5));assert not any(t.document(m)) and not t.get(m,'p_active')
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Clicking the first vertex closes a polygon; Run/Stop and UI clicks cancel previews without creating history or leaving trails')
    m=setup(False,True);t.set_byte(m,'tool',15);t.run(m,'render_status')
    for p in [(30,40),(130,40),(130,140)]:point(m,p,1)
    point(m,(30,140));assert t.document(m)==document([(30,40),(130,40),(130,140),(30,140)],1,True)
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Filled freehand includes a final changed release coordinate')
    m=setup(False,True)
    key(m,0xfd,2);assert t.get(m,'tool')==13;key(m,0xfd,2,True);assert t.get(m,'tool')==14;key(m,0xfb,4,True);assert t.get(m,'tool')==15
    click(m,303,88);assert t.get(m,'tool')==13;click(m,315,95);assert t.get(m,'tool')==14;click(m,315,47);assert t.get(m,'tool')==15
    click(m,108,5);click(m,112,24);assert t.get(m,'brush_mode')==1 and not t.get(m,'p_active')
    click(m,294,16,2);point(m,(50,50),1);point(m,(55,50),1);point(m,(55,50));assert t.get(m,'pen_radius')==3 and not t.get(m,'p_active')
    print('PASS paths group',len(checks)+1,flush=True);checks.append('W/Shift-W and Shift-D, diagonal icons, open menus and brush-resize routing select tools without accidental drawing')
    m=setup(False,True);t.set_byte(m,'tool',15);t.run(m,'render_status');t.run(m,'snapshot');saved_undo=bytes(m.vram[0x7d00:0xfa00])
    t.set_byte(m,'p_count',254);t.set_byte(m,'p_active',1);t.set_byte(m,'preview_active',1);t.set_byte(m,'p_miny',30);t.set_byte(m,'p_maxy',31)
    for i in range(254):m.ram[0xc800+i]=(10+i)&255;m.ram[0xc900+i]=(10+i)>>8;m.ram[0xca00+i]=30+(i&1)
    t.put(m,'end_x',263);t.set_byte(m,'end_y',31);t.set_byte(m,'preview_mode',1);t.run(m,'path_render');t.set_byte(m,'preview_mode',0)
    point(m,(264,30),1);assert t.get(m,'p_count')==255 and t.get(m,'p_active')
    point(m,(265,31),1)
    point(m,(10,30));assert not any(t.document(m)) and not t.get(m,'p_active') and not t.get(m,'preview_active') and t.word(m,'ui_notice')
    assert t.get(m,'vram_undo_valid') and bytes(m.vram[0x7d00:0xfa00])==saved_undo and t.display(m)==t.composed(m)
    print('PASS paths group',len(checks)+1,flush=True);checks.append('255-vertex limit cancels safely with a visible notice, retaining artwork, prior history and workspace bounds')
    for tool in (13,14,15):
        m=setup(False,True);rows=[[2,0,3],[4,5,6]];t.seed_brush(m,rows);cache=bytes(m.ram[0xe000:0xe800]);t.set_byte(m,'ui_custom_selected',1);t.set_byte(m,'pen_radius',2);t.set_byte(m,'tool',tool);t.run(m,'render_status');gesture(m,pts,tool==15)
        expected=bytearray(32000)
        if tool==13:
            for x,y in trace(pts):
                for yy,row in enumerate(rows):
                    for xx,c in enumerate(row):
                        if c and clipped({(x+xx,y+yy)},True):set_pixel(expected,x+xx,y+yy,c)
        else:expected=bytearray(document(pts,1,True))
        assert t.document(m)==expected and bytes(m.ram[0xe000:0xe800])==cache and t.get(m,'ui_custom_selected')==1 and t.get(m,'pen_radius')==2
        t.run(m,'undo');assert not any(t.document(m))
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Outline polygons stamp the current transparent custom brush in path order; filled tools ignore and retain the brush/pen settings')
    m=setup(False,True);t.set_byte(m,'tool',14);t.run(m,'render_status')
    for p in pts:point(m,p,1);point(m,p)
    m.keys={0x7f:0x7f};point(m,pts[-1],2);m.keys={};point(m,pts[-1])
    assert t.get(m,'geometry_abort') and not t.get(m,'geometry_active') and not t.get(m,'p_active') and t.document(m)!=document(pts,1,True)
    t.run(m,'undo');assert not any(t.document(m))
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Run/Stop during filled scan conversion leaves an undoable partial shape with graphics enabled')
    for tool in (13,14,15):
        m=setup(False,True);t.set_byte(m,'tool',tool);t.set_byte(m,'foreground',5);t.run(m,'render_status')
        first=[(25,25),(95,25),(65,65)];second=[(160,80),(230,80),(195,145)]
        gesture(m,first,tool==15);gesture(m,second,tool==15)
        expected=bytearray(document(first,5,True,tool!=13))
        for x,y in polygon(second,tool!=13):set_pixel(expected,x,y,5)
        assert t.document(m)==expected,(tool,'consecutive gestures')
    print('PASS paths group',len(checks)+1,flush=True);checks.append('Back-to-back polygon/freehand strokes accept the next first vertex immediately after release, without an idle frame')
    result={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks};(t.ROOT/'build/path-test-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
