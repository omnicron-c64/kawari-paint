"""Real enhanced Kawari VICE coverage for the reported interface regressions."""
from brush_cache import pack,unpack

import hashlib,json,subprocess
from pathlib import Path
from PIL import Image
from vice_worker import Run,B,S
from vice_creative import ENH_VICE,ENH_DATA
from framebuffer import compose
from test_tools import set_pixel
from test_creative import curve

def suite(standard,reu):
    r=Run(standard,reu,'review');r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];r.count=0
    doc=bytearray(32000);frames=[]
    state=dict(foreground=1,background=0,tool=0,reu=bool(reu),input_mode=1,builtin_shape=1,custom_selected=False,joy_step=1,capacity=reu//32,undo_count=0)
    def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') or k in ('next_slot','undo_count','slot') else [v])
    def seed(raw,name):
        path=r.out/(name+'.bin');path.write_bytes(raw);r.commands.append(f'bload "{path}" 0 $4000');r.call('upload')
    def capture(name,expected=None):
        r.hook(['LDA #0','STA $d015']);r.dump(name+'-doc.bin',0x4000,0xbcff);r.call('frame_wait');r.call('frame_wait')
        r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        frames.append((name,bytes(doc),bytes(compose(doc,(B/'ui.bin').read_bytes(),**state)) if expected is None else bytes(expected)))
    def point(x,y,button):w('pointer_x',x);w('pointer_y',y);w('buttons',button);r.call('dispatch')
    def close():r.call('ui_close_menu');state['menu']=0
    capture('calibration')
    for preset,shape,footprint in [(0,1,[(100,80)]),(4,0,[(100,80),(101,80),(100,81),(101,81)])]:
        r.hook([f'LDA #${preset:02x}',f'JSR ${S["ui_builtin_select"]:04x}']);state.update(builtin_shape=shape,pen_radius=0)
        w('px',100);r.write('px',[100,0]);w('py',80);w('ink',7);r.call('dot')
        for x,y in footprint:set_pixel(doc,x,y,7)
        capture('preset-'+str(preset));seed(bytes(32000),'blank-preset');doc=bytearray(32000)
    r.hook(['LDA #0',f'JSR ${S["ui_builtin_select"]:04x}']);state.update(builtin_shape=1)
    w('foreground',7);w('tool',8);w('pointer_x',100);w('pointer_y',100);w('buttons',1);r.call('render_status');r.call('flood_fill')
    state.update(tool=8,foreground=7);doc=bytearray([0x77])*32000;capture('uniform-fill');r.call('undo');doc=bytearray(32000);capture('uniform-undo')
    for k,v in [('tool',5),('ink',6),('anchor_x',260),('anchor_y',170),('end_x',285),('end_y',190)]:w(k,v)
    state['tool']=5;r.call('render_status');r.call('snapshot');r.call('draw_shape')
    for y in range(170,191):
        for x in range(260,286):set_pixel(doc,x,y,6)
    capture('rectangle-under-ui');r.call('undo');doc=bytearray(32000)
    rows=[[2,3,4,5,6,7],[8,9,10,11,12,13]];r.seed(rows);r.call('choose_brush');r.hook(['LDA #0','STA $d015']);state.update(tool=1,custom_selected=True)
    r.write('px',[16,1]);w('py',180);w('buttons',1);r.call('stamp_brush')
    for yy,row in enumerate(rows):
        for xx,c in enumerate(row):set_pixel(doc,272+xx,180+yy,c)
    capture('stamp-under-ui')
    w('buttons',0);w('pointer_x',150);w('pointer_y',100);r.call('brush_preview_show')
    r.hook(['LDA #1',f'JSR ${S["ui_header_open"]:04x}']);state['menu']=1;capture('menu-with-brush');close();capture('menu-restored')
    for action,n,name in [('prefs_help',10,'shortcuts-1'),('prefs_help_next',11,'shortcuts-2'),('prefs_speed',12,'speed'),('ui_about',13,'about')]:
        r.call(action);state['menu']=n;capture(name);close()
    r.call('joy_fast');state['joy_step']=4;capture('joystick-fast');r.call('joy_toggle');state['joy_step']=1;capture('joystick-slow')
    # Exact pixels below the UI must be the source of a brush pickup.
    for y in range(170,186):
        for x in range(270,286):set_pixel(doc,x,y,1+(x+y)%14)
    seed(doc,'pickup-art');w('anchor_x',270);w('anchor_y',170);w('end_x',285);w('end_y',185);r.call('capture_brush');r.dump('pickup-cache.bin',0xe000,0xe7ff)
    # Native quarter-turn interaction, with the brush pinned while the cursor moves.
    rows=[[2,3,4],[5,6,7]];r.seed(rows);r.call('choose_brush');seed(bytes(32000),'rotation-blank');doc=bytearray(32000)
    for k in ('buttons','last_buttons','input_lock','stroke'):w(k,0)
    w('pointer_x',70);w('pointer_y',60);r.call('rotate_arm')
    expected=bytearray(compose(doc,(B/'ui.bin').read_bytes(),**state))
    for yy,row in enumerate(rows):
        for xx,c in enumerate(row):set_pixel(expected,70+xx,60+yy,c)
    for y in range(59,63):
        for x in range(68,76):
            if x in (68,75) or y in (59,62):set_pixel(expected,x,y,15)
    capture('rotation-box',expected);point(75,62,1);point(100,90,1);point(100,90,0);r.call('worker_wait')
    r.dump('rotation-cache.bin',0xe000,0xe7ff);capture('rotation-done')
    w('new_width',3);w('new_height',2);r.call('rotate_fallback');r.dump('fallback-cache.bin',0xe000,0xe7ff);capture('rotation-main-cpu')
    r.seed([[5,2],[6,3],[7,4]]);r.dump('brush-before-rescan.bin',0xe000,0xe7ff)
    # Hot-add an emulator REU to an existing document with one undo and a brush.
    original=bytearray((i*13+i//160)&255 for i in range(32000));seed(original,'rescan-original');r.call('snapshot')
    doc=bytearray(original);doc[16000]^=0x10;seed(doc,'rescan-current')
    r.call('build_file_header');r.dump('palette-before.bin',0xc800,0xc83f)
    if not reu:r.commands += ['resourceset "REUsize" "16384"','resourceset "REU" "1"']
    r.call('prefs_rescan');state.update(menu=9,reu=True,capacity=512,undo_count=1);capture('reu-info')
    r.dump('capacity.bin',S['capacity'],S['capacity']+1);r.dump('history.bin',S['undo_count'],S['undo_count']+1)
    r.dump('brush-after-rescan.bin',0xe000,0xe7ff);r.call('build_file_header');r.dump('palette-after.bin',0xc800,0xc83f)
    close();r.call('undo');doc=bytearray(original);state['undo_count']=0;capture('migrated-undo')
    r.commands += ['quit'];mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[ENH_VICE,'-default','-'+standard,'-warp','+sound','-directory',ENH_DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','600000000']
    cmd += ['-reu','-reusize',str(reu)] if reu else ['+reu']
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
    assert p.returncode==0,(r.out,p.returncode)
    im=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=im.getbbox()[:2]
    palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
    for name,ed,ef in frames:
        actual=(r.out/(name+'-doc.bin')).read_bytes();assert actual==ed,(standard,reu,name,'document',next((i for i,(a,b) in enumerate(zip(actual,ed)) if a!=b),None))
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):assert im.getpixel((ox+2*x,oy+y))==palette[(ef[y*160+x//2]>>(0 if x&1 else 4))&15],(standard,reu,name,x,y)
    cache=(r.out/'pickup-cache.bin').read_bytes()
    for y in range(16):
        for x in range(16):assert unpack(cache,16,16)[y][x]==1+(270+x+170+y)%14
    rotated=(r.out/'rotation-cache.bin').read_bytes()
    for y,row in enumerate([[5,2],[6,3],[7,4]]):assert unpack(rotated,2,3)[y]==row
    fallback=(r.out/'fallback-cache.bin').read_bytes()
    for y,row in enumerate([[7,6,5],[4,3,2]]):assert unpack(fallback,3,2)[y]==row
    assert (r.out/'brush-after-rescan.bin').read_bytes()==(r.out/'brush-before-rescan.bin').read_bytes()
    assert (r.out/'palette-before.bin').read_bytes()==(r.out/'palette-after.bin').read_bytes()
    assert (r.out/'capacity.bin').read_bytes()==bytes([0,2]) and (r.out/'history.bin').read_bytes()==bytes([1,0])
    result=dict(standard=standard,reu_kb=reu,passed=True,exact_frames=len(frames),late_reu_added=not bool(reu),migrated_undo_verified=True,brush_palette_preserved=True,main_cpu_rotation_verified=True)
    print('PASS review',result,flush=True);return result

def main():
    runs=[suite(s,k) for s in ('pal','ntsc') for k in (0,16384)]
    report=dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),vice_binary_sha256=hashlib.sha256(Path(ENH_VICE).read_bytes()).hexdigest(),runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),runs=runs)
    (B/'review-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
