"""Regression contracts for the user's interface, clipping and memory reports."""
import hashlib,json
import test as t
from test_geometry import setup,fill,flood_reference
from test_ui import click,key,menu
from test_creative import point,curve
from test_tools import set_pixel

def check_frame(m):assert t.display(m)==t.composed(m)
def main():
    checks=[];metrics={}
    def passed(text):checks.append(text);print('PASS',text,flush=True)
    for preset,points in ((0,{(100,80)}),(4,{(100,80),(101,80),(100,81),(101,81)})):
        m=setup();t.run(m,'ui_builtin_select',a=preset);t.put(m,'px',100);t.set_byte(m,'py',80);t.set_byte(m,'ink',7);t.run(m,'dot')
        expected=bytearray(32000)
        for x,y in points:set_pixel(expected,x,y,7)
        assert t.document(m)==expected
    passed('First round brush paints one pixel; first square paints four pixels')
    m=setup(False,True);t.seed_brush(m,[[3,4,5],[6,7,8]]);t.run(m,'choose_brush');t.put(m,'pointer_x',80);t.set_byte(m,'pointer_y',60);t.run(m,'brush_preview_show')
    original=t.document(m);whole=t.run(m,'upload').processorCycles
    t.put(m,'pointer_x',43);t.set_byte(m,'pointer_y',5);t.set_byte(m,'buttons',1);opened=t.run(m,'dispatch').processorCycles
    assert t.get(m,'ui_menu')==1 and not t.get(m,'brush_preview_active') and t.document(m)==original
    t.set_byte(m,'buttons',0);t.run(m,'dispatch');t.run(m,'brush_preview_show');check_frame(m)
    assert opened<whole//2,(opened,whole)
    metrics.update(menu_open_cycles=opened,full_upload_cycles=whole)
    click(m,10,100);check_frame(m)
    passed('Opening a menu hides the stamp, draws only the popup and dismisses without changing artwork')
    for reu in (False,True):
        m=setup(reu,True);rows=[[3]*6 for _ in range(5)];t.seed_brush(m,rows);t.run(m,'choose_brush')
        t.put(m,'px',272);t.set_byte(m,'py',180);t.set_byte(m,'ink',1);t.run(m,'stamp_brush');expected=bytearray(32000)
        for y in range(180,185):
            for x in range(272,278):set_pixel(expected,x,y,3)
        assert t.document(m)==expected;check_frame(m)
        m=setup(reu,True)
        t.put(m,'pointer_x',100);t.set_byte(m,'pointer_y',100);t.set_byte(m,'foreground',7);t.set_byte(m,'buttons',1)
        cycles=t.run(m,'flood_fill').processorCycles;assert t.document(m)==bytes([0x77])*32000;check_frame(m)
        metrics['uniform_fill_cycles_'+str(reu)]=cycles;t.run(m,'undo');assert not any(t.document(m))
        doc=bytearray([0x22])*32000
        for y in range(50,71):
            for x in range(260,320):set_pixel(doc,x,y,0)
        m=setup(reu,True,doc);fill(m,(265,60),9);assert t.document(m)==flood_reference(doc,(265,60),9,False);check_frame(m)
        t.run(m,'undo');assert t.document(m)==doc
    passed('Stamps, uniform fills and connected fills update hidden document pixels while preserving visible chrome and undo')
    m=setup(False,True);doc=bytearray((i*13+i//160)&255 for i in range(32000));m.ram[0x4000:0xbd00]=doc;t.run(m,'upload')
    for k,v in [('anchor_x',270),('end_x',285)]:t.put(m,k,v)
    t.set_byte(m,'anchor_y',170);t.set_byte(m,'end_y',185);t.run(m,'capture_brush')
    assert t.get(m,'brush_width')==16 and t.get(m,'brush_height')==16
    for y in range(16):
        for x in range(16):
            c=(doc[(170+y)*160+(270+x)//2]>>(0 if (270+x)&1 else 4))&15
            assert t.cache(m)[y][x]==c
            assert (m.vram[0xfa00+y*8+x//2]>>(0 if x&1 else 4))&15==c
    cache=bytes(m.ram[0xe000:0xe800]);t.set_byte(m,'tool',2)
    point(m,(30,30),1);point(m,(200,150),1)
    assert t.get(m,'pickup_invalid') and t.word(m,'ui_notice');assert t.document(m)==doc
    check_frame(m);point(m,(200,150));assert bytes(m.ram[0xe000:0xe800])==cache and t.document(m)==doc
    passed('Pickup reads artwork under the UI; oversized marquee is suppressed with a limit notice and retains the previous brush')
    m=setup();rows=[[2,3,4],[5,6,7]];t.seed_brush(m,rows);t.run(m,'choose_brush');t.run(m,'rotate_brush')
    assert t.cache(m)==[[5,2],[6,3],[7,4]],t.cache(m)
    t.seed_brush(m,[[2]*48 for _ in range(64)]);before=bytes(m.ram[0xe000:0xe800]);t.run(m,'grow_brush')
    assert t.get(m,'brush_error')==1 and t.word(m,'ui_notice') and bytes(m.ram[0xe000:0xe800])==before
    m=setup();m.coprocessor=False;t.seed_brush(m,rows);t.run(m,'rotate_brush');assert t.cache(m)==[[5,2],[6,3],[7,4]]
    passed('Asymmetric custom brush rotates on worker/main CPU; double over budget reports the limit and preserves its source')
    m=setup(True,True);t.seed_brush(m,rows);t.run(m,'choose_brush');t.put(m,'pointer_x',70);t.set_byte(m,'pointer_y',60);t.run(m,'rotate_arm')
    assert t.get(m,'rotation_mode')==1 and t.get(m,'brush_preview_active')
    point(m,(t.word(m,'end_x'),t.get(m,'end_y')),1);assert t.get(m,'rotation_mode')==2
    point(m,(100,95),1);point(m,(100,95))
    for _ in range(121):
        if not t.get(m,'worker_busy'):break
        t.run(m,'worker_poll')
    assert t.cache(m)==[[5,2],[6,3],[7,4]] and not t.get(m,'rotation_mode') and not any(t.document(m))
    passed('Pinned bounding box supports lower-right corner drag/release for quarter-turn rotation without painting')
    m=setup(True,True);t.set_byte(m,'tool',11)
    point(m,(40,90),1);point(m,(230,90),1);point(m,(230,90));point(m,(120,30))
    before=len(m.math_calls);point(m,(120,30),1);after=len(m.math_calls)
    expected=bytearray(32000)
    for x,y in curve((40,90),(120,30),(230,90)):set_pixel(expected,x,y,1)
    assert t.document(m)==expected and before==after,(before,after)
    passed('Curve acceptance reuses exact cached samples with no new hardware multiplies')
    for size in (0,128*1024,16*1024*1024):
        m=setup(False,True,doc);t.run(m,'snapshot');changed=bytearray(doc);changed[16000]^=0x10;m.ram[0x4000:0xbd00]=changed;t.run(m,'upload')
        t.seed_brush(m,rows);cache=bytes(m.ram[0xe000:0xe800]);palette=bytes(m.overlay[:48]);m.reu=bytearray(size)
        t.run(m,'prefs_rescan');assert t.document(m)==changed and bytes(m.ram[0xe000:0xe800])==cache and bytes(m.overlay[:48])==palette
        assert bool(t.get(m,'reu_present'))==bool(size)
        if size:
            assert t.word(m,'capacity')==size//32768 and t.word(m,'undo_count')==1
            assert bytes(m.reu[:32000])==doc
        check_frame(m);t.run(m,'ui_close_menu');t.run(m,'undo');assert t.document(m)==doc
    passed('Late REU rescan detects absent/128KB/16MB hardware, retains picture/palette/brush, migrates existing undo, and undoes exactly')
    m=setup(False,True);menu(m,7,8);assert t.get(m,'ui_menu')==10;check_frame(m);click(m,112,16);assert t.get(m,'ui_menu')==11;check_frame(m)
    t.run(m,'ui_close_menu');menu(m,7,9);assert t.get(m,'ui_menu')==12;check_frame(m);click(m,112,40);assert t.get(m,'joy_step')==4
    key(m,0xfe,0x20,True);assert t.get(m,'joy_step')==1;key(m,0xfe,0x20,True);assert t.get(m,'joy_step')==4;check_frame(m)
    key(m,0xef,0x10,True);assert t.get(m,'input_mode')==0
    key(m,0xef,4,True);assert t.get(m,'input_mode')==1
    before=t.word(m,'pointer_x');m.port2=247;t.run(m,'input');assert t.word(m,'pointer_x')==before+4;m.port2=255
    menu(m,1,8);assert t.get(m,'ui_menu')==13;check_frame(m)
    passed('Shortcut pages, About, speed requester, F4 toggle and four-pixel joystick travel work')
    m=setup(False,True,doc);t.seed_brush(m,rows);t.run(m,'snapshot');undo=bytes(m.vram[0x7d00:0xfa00]);low=bytes(m.ram[0x200:0x700])
    t.run(m,'low_save');m.ram[0x200:0x700]=bytes([0xa5])*1280;m.vram[:32000]=bytes([0x17])*32000;t.run(m,'low_restore')
    assert bytes(m.ram[0x200:0x700])==low and bytes(m.vram[0x7d00:0xfa00])==undo and t.document(m)==doc
    passed('KERNAL low-RAM backup survives disk-load VRAM staging without touching document or undo')
    result=dict(prg_sha256=hashlib.sha256(t.PRG).hexdigest(),passed=len(checks),checks=checks,metrics=metrics)
    (t.ROOT/'build/review-test-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
