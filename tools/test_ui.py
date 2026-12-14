"""Native DPaint-style toolbox, menus, brush shapes and keyboard contracts."""
import hashlib,json
import test as t
from test_geometry import setup,clipped
from test_tools import set_pixel
from ui_assets import MENUS,MENU_X,POPUP_X

def click(m,x,y,buttons=1):
    t.set_byte(m,'buttons',0);t.run(m,'dispatch');t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.set_byte(m,'buttons',buttons);t.run(m,'dispatch');t.set_byte(m,'buttons',0);t.run(m,'dispatch')
def key(m,row,mask,shift=False):
    m.keys={};t.run(m,'keyboard');m.keys={row:255^mask}
    if shift:m.keys[0xfd]=m.keys.get(0xfd,255)&0x7f
    t.run(m,'keyboard');m.keys={};t.run(m,'keyboard')
def menu(m,n,row):click(m,MENU_X[n-1]+3,5);assert t.get(m,'ui_menu')==n;click(m,POPUP_X[n-1]+8,16+8*row)
def check_frame(m):assert t.display(m)==t.composed(m),'UI composition differs'
def main():
    checks=[]
    for reu in (False,True):
        m=setup(reu,True);before=t.document(m);check_frame(m)
        for n in range(1,8):
            click(m,MENU_X[n-1]+3,5);assert t.get(m,'ui_menu')==n;check_frame(m)
            click(m,10,100);assert t.get(m,'ui_menu')==0 and t.document(m)==before;check_frame(m)
        checks.append(f'Seven standard menus render, dismiss and restore artwork exactly (REU={reu})')
    m=setup(False,True);before=t.document(m)
    for x,y,tool in ((283,52,3),(284,66,8),(283,76,4),(295,83,5),(303,76,6),(315,83,9),(283,88,7),(295,95,10),(284,100,2)):
        click(m,x,y);assert t.get(m,'tool')==tool,(x,y,tool,t.get(m,'tool'));check_frame(m);assert t.document(m)==before
    for x,y in ((304,101),(284,114),(304,114),(284,126),(304,126)):
        tool=t.get(m,'tool');click(m,x,y);assert t.get(m,'tool')==tool and t.word(m,'ui_notice') and t.document(m)==before;check_frame(m)
    checks.append('Recognizable two-column icons select native tools; diagonal halves select hollow/filled and disabled slots preserve the active tool')
    m=setup(False,True)
    for i in range(11):
        click(m,284+10*(i%4),16+7*(i//4));assert not t.get(m,'ui_custom_selected')
        assert t.get(m,'pen_radius')==(i%4 if i<8 else 3)
        assert t.get(m,'ui_builtin_shape')==(1 if i<4 else 0 if i<8 else i-6);check_frame(m)
    click(m,294,16,2);assert t.get(m,'ui_resize_armed') and t.get(m,'input_lock')==0
    click_before=t.document(m);t.put(m,'pointer_x',50);t.set_byte(m,'pointer_y',50);t.set_byte(m,'buttons',1);t.run(m,'dispatch');t.put(m,'pointer_x',55);t.run(m,'dispatch');t.set_byte(m,'buttons',0);t.run(m,'dispatch')
    assert t.get(m,'pen_radius')==3 and not t.get(m,'ui_resize_armed') and t.document(m)==click_before and not t.get(m,'vram_undo_valid');check_frame(m)
    checks.append('Eleven built-in dot/round/square/pattern presets select cleanly; right-click then drag resizes without painting or changing undo')
    for shape in range(5):
        m=setup(False,False);t.set_byte(m,'ui_builtin_shape',shape);t.set_byte(m,'pen_radius',3);t.put(m,'px',2);t.set_byte(m,'py',2);t.set_byte(m,'ink',9);t.run(m,'dot');expected=bytearray(32000)
        for y in range(7):
            for x in range(7):
                yes=shape==0 or shape==1 and bool([28,62,127,127,127,62,28][y]&(1<<x)) or shape==2 and (x^y)&1==0 or shape==3 and x==y or shape==4 and (x==3 or y==3)
                if yes and clipped({(x-1,y-1)},False):set_pixel(expected,x-1,y-1,9)
        assert t.document(m)==expected
    checks.append('Built-in round/square/checker/diagonal/cross footprints clip correctly and leave adjacent pixels intact')
    for dotted in (False,True):
        m=setup(False,False);t.set_byte(m,'ui_dotted',dotted);t.set_byte(m,'foreground',9)
        for x in (50,70):t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',50);t.set_byte(m,'buttons',1);t.run(m,'dispatch')
        t.set_byte(m,'buttons',0);t.run(m,'dispatch');assert all(t.doc_pixel(m,x,50)==(9 if not dotted or x in (50,70) else 0) for x in range(50,71));t.run(m,'undo');assert not any(t.document(m))
    checks.append('Dotted freehand splats only sampled positions; continuous freehand interpolates and both save one undo per gesture')
    m=setup(False,False);t.seed_brush(m,[[9,2],[0,5]]);t.run(m,'choose_brush');t.run(m,'choose_line');assert t.get(m,'ui_custom_selected')
    t.put(m,'anchor_x',50);t.set_byte(m,'anchor_y',50);t.put(m,'end_x',52);t.set_byte(m,'end_y',50);t.set_byte(m,'ink',9);t.run(m,'draw_shape');expected=bytearray(32000)
    for x in range(50,53):
        for yy,row in enumerate([[9,2],[0,5]]):
            for xx,c in enumerate(row):
                if c:set_pixel(expected,x+xx,50+yy,c)
    assert t.document(m)==expected and t.get(m,'brush_width')==2 and t.get(m,'brush_height')==2
    before_cache=bytes(m.ram[0xe000:0xe800]);t.set_byte(m,'ui_custom_selected',0);t.set_byte(m,'tool',0);key(m,0xfb,0x80);assert bytes(m.ram[0xe000:0xe800])==before_cache
    checks.append('Custom brush remains selected across tool changes and stamps along vector outlines without modifying its cache')
    m=setup(False,True)
    for row,mask,shift,tool in ((0xfd,0x20,False,0),(0xfb,4,False,0),(0xf7,0x80,False,3),(0xfb,2,False,4),(0xfb,2,True,5),(0xfb,0x10,False,6),(0xfb,0x10,True,9),(0xfd,0x40,False,7),(0xfd,0x40,True,10),(0xfb,0x20,False,8),(0xf7,0x10,False,2)):
        key(m,row,mask,shift);assert t.get(m,'tool')==tool,(row,mask,shift,tool,t.get(m,'tool'));check_frame(m)
    for row,mask,shift,mode in ((0xfe,0x10,False,0),(0xfe,0x10,True,1),(0xfe,0x20,False,2)):
        key(m,row,mask,shift);assert t.get(m,'brush_mode')==mode and not t.get(m,'ui_menu');check_frame(m)
    key(m,0xfe,0x40,False);assert t.get(m,'shade_mode');check_frame(m)
    key(m,0xfe,0x40,False);assert not t.get(m,'shade_mode');check_frame(m)
    for row,mask,shift in ((0xfe,0x40,True),(0xfe,8,False),(0xfe,8,True)):
        key(m,row,mask,shift);assert t.get(m,'brush_mode')==2 and t.word(m,'ui_notice');check_frame(m)
    checks.append('DPaint s/d, r/R, c/C, e/E, b/B and F1-F3 shortcuts work; F5 Shade and unavailable F6-F8 modes preserve current mode and report not yet')
    m=setup(False,True);menu(m,7,2);assert t.get(m,'eraser');check_frame(m);key(m,0xfe,0x10);assert not t.get(m,'eraser');check_frame(m)
    click(m,293,178,2);click(m,311,170);assert (t.get(m,'foreground'),t.get(m,'background'))==(3,5);check_frame(m)
    menu(m,5,4);assert t.get(m,'foreground')==5;menu(m,5,5);assert t.get(m,'foreground')==5 and t.get(m,'background')==5
    for i,mode in enumerate((0,1,2)):menu(m,3,i);assert t.get(m,'brush_mode')==mode;check_frame(m)
    menu(m,7,1);assert t.get(m,'input_mode')==1
    menu(m,1,4);assert not t.get(m,'ui_visible') and t.display(m)==t.document(m)
    key(m,0x7f,0x10);assert t.get(m,'ui_visible');check_frame(m)
    checks.append('Right-hand 4x4 palette retains foreground/background button semantics; Color/Mode/Prefs and Show Page preserve artwork')
    result={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'passed':len(checks),'checks':checks};(t.ROOT/'build/ui-test-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
