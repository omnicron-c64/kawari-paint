"""Actual VICE seven-menu/icon-toolbox workflows with independent pixels."""
from brush_cache import pack,unpack

import hashlib,json,subprocess
from pathlib import Path
from PIL import Image
from vice_worker import Run,B,S,VICE,DATA
from framebuffer import compose
from ui_assets import MENU_X,POPUP_X
from test_tools import set_pixel

def suite(standard,reu):
    r=Run(standard,reu,"ui");r.out=B/f'ui-{standard}-{reu}k';r.out.mkdir(exist_ok=True);r.count=0
    r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];r.hook(['LDA #0','STA $d015'])
    from vice_modules import warm_cache
    warm_cache(r)
    doc=bytearray(32000);state={'foreground':1,'background':0,'tool':0,'reu':bool(reu),'input_mode':1,'brush_mode':0,'custom_selected':False,'builtin_shape':1,'pen_radius':0,'dotted':False,'notice':'','menu':0};frames=[]
    def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') else [v])
    def capture(name,preview=None):
        r.dump(name+'-doc.bin',0x4000,0xbcff);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        expected=bytearray(compose(doc,(B/'ui.bin').read_bytes(),**state))
        if preview:
            for x,y in preview:
                a=y*160+x//2;shift=0 if x&1 else 4;expected[a]^=15<<shift
        frames.append((name,bytes(doc),bytes(expected)))
    def click(x,y,button=1):
        w('buttons',0);r.call('dispatch');w('pointer_x',x);w('pointer_y',y);w('buttons',button);r.call('dispatch');w('buttons',0);r.call('dispatch')
    def menu(n,row):
        click(MENU_X[n-1]+3,5);state['menu']=n
        click(POPUP_X[n-1]+8,16+8*row);state['menu']=0
    def drag(a,b):
        w('pointer_x',a[0]);w('pointer_y',a[1]);w('buttons',1);r.call('dispatch');w('pointer_x',b[0]);w('pointer_y',b[1]);r.call('dispatch');w('buttons',0);r.call('dispatch')
    capture('calibration')
    for n in range(1,8):
        click(MENU_X[n-1]+3,5);state['menu']=n;capture(f'menu-{n}');click(10,100);state['menu']=0
    click(315,83);state['tool']=9;capture('filled-circle-selected')
    click(283,88);state['tool']=7;capture('outline-ellipse-selected')
    click(304,52);state['tool']=11;capture('curve-selected')
    click(314,16);state.update(builtin_shape=1,pen_radius=3,notice='');capture('round-seven')
    click(284,29);state.update(builtin_shape=2,pen_radius=3,notice='');capture('checker-preset')
    click(294,16,2);state.update(builtin_shape=1,pen_radius=1,notice='RESIZE BRUSH: DRAG');capture('resize-armed')
    drag((50,50),(55,50));state.update(pen_radius=3,notice='');capture('resize-complete')
    click(293,178,2);state['background']=5;click(311,170);state['foreground']=3;capture('palette-fg-bg')
    menu(7,2);state['eraser']=True;capture('erase-preference')
    menu(3,0);state.update(eraser=False,brush_mode=0);capture('normal-paint')
    menu(3,1);state['brush_mode']=1;capture('mode-color')
    menu(3,2);state['brush_mode']=2;capture('mode-replace')
    menu(7,0);state['input_mode']=0;capture('prefs-mouse')
    menu(7,1);state['input_mode']=1;menu(3,0);state['brush_mode']=0
    # Restore a single-pixel square before comparing dotted/continuous paths.
    click(284,16);state.update(builtin_shape=1,pen_radius=0)
    click(284,42);state.update(tool=0,dotted=True,notice='');drag((50,50),(70,50));set_pixel(doc,50,50,3);set_pixel(doc,70,50,3);capture('dotted-stroke')
    r.call('undo');doc=bytearray(32000);capture('dotted-undo')
    click(303,40);state.update(tool=0,dotted=False);drag((50,50),(70,50))
    for x in range(50,71):set_pixel(doc,x,50,3)
    capture('continuous-stroke');r.call('undo');doc=bytearray(32000)
    # Pick up a real multicolor region, then retain it on a vector tool.
    pattern=[[2,1,3,2,4],[5,2,6,7,8],[9,10,2,11,12]]
    for y,row in enumerate(pattern):
        for x,c in enumerate(row):set_pixel(doc,30+x,40+y,c)
    seed=r.out/'brush-source.bin';seed.write_bytes(doc);r.commands.append(f'bload "{seed}" 0 $4000');w('background',2);state['background']=2;r.call('upload')
    click(284,101);state['tool']=2;drag((30,40),(34,42));state.update(tool=1,custom_selected=True);capture('brush-picked-up')
    click(284,52);state['tool']=3;drag((60,60),(64,60));original=bytearray(doc)
    for x in range(60,65):
        for yy,row in enumerate(pattern):
            for xx,c in enumerate(row):
                if c!=2:set_pixel(doc,x+xx,60+yy,c)
    capture('custom-vector');r.call('undo');doc=original;capture('custom-vector-undo')
    # Color operations are ink-only; the artwork remains unchanged.
    menu(5,4);state['foreground']=2;capture('bg-to-fg');menu(5,5);state['foreground'],state['background']=state['background'],state['foreground']
    click(296,76);state['tool']=5;drag((160,80),(172,88));original=bytearray(doc)
    for y in range(80,89):
        for x in range(160,173):set_pixel(doc,x,y,2)
    capture('filled-diagonal-button');r.call('undo');doc=original;capture('filled-undo')
    menu(1,4);r.dump('full-page-doc.bin',0x4000,0xbcff);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/"full-page.png"}" 2');frames.append(('full-page',bytes(doc),bytes(doc)))
    r.call('toggle_ui');capture('ui-restored')
    r.dump('final-cache.bin',0xe000,0xe7ff);r.commands.append('quit');mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','300000000']
    cmd+=['-reu','-reusize',str(reu)] if reu else ['+reu']
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=180)
    assert p.returncode==0,(standard,reu,p.returncode)
    calibration=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=calibration.getbbox()[:2];palette=[calibration.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)];assert len(set(palette))==16
    for name,expected_doc,expected_frame in frames:
        assert (r.out/(name+'-doc.bin')).read_bytes()==expected_doc,(standard,reu,name,'document')
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):assert im.getpixel((ox+2*x,oy+y))==palette[(expected_frame[y*160+x//2]>>(0 if x&1 else 4))&15],(standard,reu,name,x,y)
    cache=(r.out/'final-cache.bin').read_bytes()
    for y,row in enumerate(pattern):assert unpack(cache,5,len(pattern))[y]==row,'Tool switching changed the custom brush'
    result={'standard':standard,'reu_kb':reu,'passed':True,'exact_frames':len(frames),'custom_brush_preserved':True};print(f'PASS UI {standard} {reu}KB: {len(frames)} exact frames',flush=True);return result

def main():
    runs=[suite(s,k) for s in ('pal','ntsc') for k in (512,16384)]
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':runs,'scope':'Seven DPaint-style menus, presets, drag resize, diagonal tools, palette, dotted/continuous paint, custom brush on vectors, undo and UI/document separation'}
    (B/'ui-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
