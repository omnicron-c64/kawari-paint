"""Reference-pixel checks for filled rectangles and opaque brush replacement."""
import hashlib
import json
import test as t

def set_pixel(raw,x,y,color):
    address=y*160+x//2;shift=0 if x&1 else 4
    raw[address]=(raw[address]&(255^(15<<shift)))|(color<<shift)

def setup(reu=False,visible=True):
    m=t.Memory(128*1024 if reu else 0);m.enabled=True
    if reu:t.run(m,'reu_detect')
    t.set_byte(m,'ui_visible',int(visible))
    m.ram[0x4000:0xbd00]=bytes((i*13+i//160)&255 for i in range(32000));t.run(m,'upload')
    return m

def main():
    checks=[]
    cases=[(False,(0,0),(319,199)),(False,(0,0),(0,0)),(False,(1,1),(1,1)),
        (False,(255,2),(256,6)),(False,(319,199),(318,198)),(True,(273,181),(4,14)),
        (True,(10,30),(10,20)),(True,(11,30),(11,20)),(True,(90,80),(60,60))]
    for reu in (False,True):
        for visible,start,end in cases:
            m=setup(reu,visible);before=t.document(m);expected=bytearray(before)
            t.put(m,'anchor_x',start[0]);t.set_byte(m,'anchor_y',start[1]);t.put(m,'end_x',end[0]);t.set_byte(m,'end_y',end[1]);t.set_byte(m,'ink',9)
            t.run(m,'draw_filled_rect')
            for y in range(min(start[1],end[1]),max(start[1],end[1])+1):
                for x in range(min(start[0],end[0]),max(start[0],end[0])+1):set_pixel(expected,x,y,9)
            assert t.document(m)==expected and t.display(m)==t.composed(m),(reu,visible,start,end)
            assert m.fills==abs(start[1]-end[1])+1 and m.ram[0xd035]==m.ram[0xd036]==0
        checks.append(f'Block-filled rectangles match every reference pixel at odd/even boundaries, reversed endpoints, byte/page crossings and canvas/UI edges (REU={reu})')
    for button,color in ((1,7),(2,9)):
        m=setup();original=t.document(m);t.set_byte(m,'foreground',7);t.set_byte(m,'background',9);t.set_byte(m,'tool',5)
        t.run(m,'render_status')
        t.put(m,'pointer_x',60);t.set_byte(m,'pointer_y',60);t.set_byte(m,'buttons',button);t.run(m,'dispatch')
        t.put(m,'pointer_x',90);t.set_byte(m,'pointer_y',80);t.run(m,'dispatch');assert t.document(m)==original and m.fills==0
        expected=bytearray(t.composed(m))
        for y in range(60,81):
            for x in range(60,91):
                if x in (60,90) or y in (60,80):set_pixel(expected,x,y,t.doc_pixel(m,x,y)^15)
        assert t.display(m)==expected,'Filled shape preview must show only its reversible outline'
        t.set_byte(m,'buttons',0);t.run(m,'dispatch');expected=bytearray(original)
        for y in range(60,81):
            for x in range(60,91):set_pixel(expected,x,y,color)
        assert t.document(m)==expected and m.fills==21 and t.display(m)==t.composed(m)
        t.run(m,'undo');assert t.document(m)==original and t.display(m)==t.composed(m)
    checks.append('Filled rectangles preview without edits, commit the originally pressed foreground/background ink once, and undo exactly')
    for shift in ({0xfd:0x7f},{0xbf:0xef}):
        m=setup();m.keys={0xfb:0xfd,**shift};t.run(m,'keyboard');assert t.get(m,'tool')==5
    m=setup();m.keys={0xfb:0xfd};t.run(m,'keyboard');assert t.get(m,'tool')==4
    m=setup();t.put(m,'pointer_x',295);t.set_byte(m,'pointer_y',83);t.set_byte(m,'buttons',1);before=t.document(m);t.run(m,'dispatch')
    assert t.get(m,'tool')==5 and t.document(m)==before and t.display(m)==t.composed(m)
    checks.append('Either Shift+R and F RECT select the filled tool; plain R remains outline and UI clicks do not paint')
    pattern=[[0,5,0],[3,0,4]]
    for reu in (False,True):
        for visible,x,y,button in [(True,101,51,1),(True,272,180,1),(False,319,199,1),(True,101,51,2)]:
            m=setup(reu,visible);t.seed_brush(m,pattern);t.set_byte(m,'brush_mode',2);t.set_byte(m,'background',9);t.run(m,'render_status')
            before=t.document(m);expected=bytearray(before);blits=m.blits
            t.put(m,'px',x);t.set_byte(m,'py',y);t.set_byte(m,'buttons',button);t.run(m,'stamp_brush')
            for yy,row in enumerate(pattern):
                for xx,c in enumerate(row):
                    sx=x+xx;sy=y+yy
                    if sx>=320 or sy>=200:continue
                    set_pixel(expected,sx,sy,9 if button==2 else c)
            assert t.document(m)==expected and t.display(m)==t.composed(m),(reu,visible,x,y,button)
            if x==101 and button==1:assert m.blits==blits+1,'Contained Replace must use the blitter'
        checks.append(f'Replace stamps include the key color, preserve adjacent nibbles, clip safely, and erase the full footprint with the right button (REU={reu})')
    m=setup();t.seed_brush(m,pattern);t.set_byte(m,'tool',1);t.set_byte(m,'brush_mode',2);t.run(m,'render_status')
    original=t.document(m);base=t.display(m);expected=bytearray(base);t.put(m,'pointer_x',101);t.set_byte(m,'pointer_y',51)
    for yy,row in enumerate(pattern):
        for xx,c in enumerate(row):set_pixel(expected,101+xx,51+yy,c)
    t.run(m,'brush_preview_show');assert t.document(m)==original and t.display(m)==expected
    t.run(m,'brush_preview_hide');assert t.display(m)==base and t.document(m)==original
    for wanted in (0,1,2,0):t.run(m,'toggle_brush_mode');assert t.get(m,'brush_mode')==wanted and t.display(m)==t.composed(m)
    checks.append('Opaque floating preview includes background pixels, restores cleanly, and F1 cycles MATTE/Color/Replace labels')
    result={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks,'scope':'Assembled native bytes with block-fill/blitter MMIO model and independent per-pixel expectations'}
    (t.ROOT/'build/tools-test-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
