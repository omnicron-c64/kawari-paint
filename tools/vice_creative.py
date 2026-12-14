"""Real enhanced-sprite VICE: curves, stationary spray, undo and pointer pixels."""
from brush_cache import pack,unpack

import hashlib,json,subprocess
from pathlib import Path
from PIL import Image
from vice_worker import Run,B,S
from test_creative import curve,curve_trace,spray,spray_trace
from test_geometry import clipped
from test_tools import set_pixel
from framebuffer import compose
from pointer_assets import ROWS
ENH_VICE='/root/kawari-vice-color/src/x64sc';ENH_DATA='/root/kawari-vice-color/data'
OLD_VICE='/root/kawari-christmas-test/vice/src/x64sc';OLD_DATA='/root/kawari-christmas-test/vice/data'

def suite(standard,reu,enhanced=True):
    vice,data=(ENH_VICE,ENH_DATA) if enhanced else (OLD_VICE,OLD_DATA)
    r=Run(standard,reu,"creative-setup");r.out=B/f'creative-{standard}-{reu}k-{"enh" if enhanced else "legacy"}'
    r.out.mkdir(exist_ok=True);r.count=0;r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];frames=[];states=[]
    from vice_modules import warm_cache
    warm_cache(r)
    doc=bytearray(32000);state={'foreground':1,'background':0,'tool':0,'reu':bool(reu),'input_mode':1,'pen_radius':0,'air_density':1};pointer=None
    def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') else [v])
    def point(p,button=0):w('pointer_x',p[0]);w('pointer_y',p[1]);w('buttons',button);r.call('dispatch')
    def capture(name,preview=None,pointer_at=None):
        r.dump(name+'-doc.bin',0x4000,0xbcff);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        expected=bytearray(compose(doc,(B/'ui.bin').read_bytes(),**state)) if state.get('ui_visible',True) else bytearray(doc)
        if preview:
            for x,y in clipped(preview,state.get('ui_visible',True)):
                a=y*160+x//2;expected[a]^=15<<(0 if x&1 else 4)
        if pointer_at:
            for y,row in enumerate(ROWS):
                for x,c in enumerate(row):
                    xx=x+pointer_at[0];yy=y+pointer_at[1]
                    if c!='.' and xx<320 and yy<200:set_pixel(expected,xx,yy,'KWR'.index(c))
        frames.append((name,bytes(doc),bytes(expected)))
    r.hook(['LDA #0','STA $d015']);capture('calibration')
    w('tool',11);state['tool']=11;r.call('render_status')
    point((40,90),1);point((230,90),1);capture('curve-endpoints',preview=set((x,90) for x in range(40,231)))
    point((230,90));point((120,30));capture('curve-bend',preview=curve((40,90),(120,30),(230,90)))
    point((120,30),1);point((120,30))
    for p in curve((40,90),(120,30),(230,90)):set_pixel(doc,*p,1)
    capture('curve-committed');r.call('undo');doc=bytearray(32000);capture('curve-undo')
    point((20,40),1);point((270,140),1);point((270,140));point((50,170));point((50,170),2);point((50,170));capture('curve-cancel')
    rows=[[2,0,3],[4,5,6]];raw=pack(rows)
    path=r.out/'curve-brush.bin';path.write_bytes(raw);r.commands.append(f'bload "{path}" 0 $e000')
    for k,v in [('brush_valid',1),('brush_width',3),('brush_height',2),('brush_stride',2),('brush_key',0),('ui_custom_selected',1),('background',3)]:w(k,v)
    state.update(custom_selected=True,background=3);r.call('sync_brush');r.hook(['LDA #0','STA $d015'])
    for button,name in [(1,'custom-curve-foreground'),(2,'custom-curve-background')]:
        point((40,120),button);point((200,120),button);point((200,120));point((100,40));point((100,40),1);point((100,40))
        for x,y in curve_trace((40,120),(100,40),(200,120)):
            for yy,row in enumerate(rows):
                for xx,c in enumerate(row):
                    if c:set_pixel(doc,x+xx,y+yy,3 if button==2 else c)
        capture(name);r.call('undo');doc=bytearray(32000);capture(name+'-undo')
    for k,v in [('brush_valid',0),('ui_custom_selected',0),('background',0)]:w(k,v)
    state.update(custom_selected=False,background=0)
    w('tool',12);w('air_nozzle',3);w('air_density',3);w('foreground',6);state.update(tool=12,pen_radius=0,air_density=3,foreground=6);r.call('render_status')
    seed=0xace1
    for center,frames_count,button,color,name in [((150,80),24,1,6,'stationary-spray'),((273,181),20,1,6,'clipped-spray'),((4,14),16,2,0,'background-spray')]:
        if button==2:
            doc=bytearray([0x77])*32000;seedfile=r.out/'background-source.bin';seedfile.write_bytes(doc);r.commands.append(f'bload "{seedfile}" 0 $4000');r.call('upload')
        before=bytearray(doc)
        for _ in range(frames_count):point(center,button)
        point(center);pixels,seed=spray(seed,center,16,16,frames_count)
        for p in clipped(pixels,False):set_pixel(doc,*p,color)
        capture(name);r.call('undo');doc=before;capture(name+'-undo')
    rows=[[2,0,3],[4,5,6]];raw=pack(rows)
    path=r.out/'spray-brush.bin';path.write_bytes(raw);r.commands.append(f'bload "{path}" 0 $e000')
    for k,v in [('brush_valid',1),('brush_width',3),('brush_height',2),('brush_stride',2),('brush_key',0),('ui_custom_selected',1),('background',3)]:w(k,v)
    state.update(custom_selected=True,background=3);r.call('sync_brush');r.hook(['LDA #0','STA $d015'])
    for button,center,name in [(1,(90,80),'custom-spray-foreground'),(2,(273,181),'custom-spray-background-edge')]:
        before=bytearray(doc)
        for _ in range(20):point(center,button)
        point(center);samples,seed=spray_trace(seed,center,16,16,20)
        for x,y in samples:
            if not clipped({(x,y)},False):continue
            for yy,row in enumerate(rows):
                for xx,c in enumerate(row):
                    if c and clipped({(x+xx,y+yy)},False):set_pixel(doc,x+xx,y+yy,3 if button==2 else c)
        capture(name);r.call('undo');doc=before;capture(name+'-undo')
    for k,v in [('brush_valid',0),('ui_custom_selected',0),('pen_radius',1),('ui_builtin_shape',0)]:w(k,v)
    state.update(custom_selected=False,pen_radius=1,builtin_shape=0);r.call('render_status');before=bytearray(doc)
    for _ in range(12):point((150,80),1)
    point((150,80));samples,seed=spray_trace(seed,(150,80),16,16,12)
    for x,y in samples:
        for yy in range(y-1,y+2):
            for xx in range(x-1,x+2):set_pixel(doc,xx,yy,6)
    capture('builtin-spray-square');r.call('undo');doc=before;capture('builtin-spray-undo')
    # Same arrow at byte/MSB boundaries and screen edge; CPU document stays clean.
    for x,y in [(10,20),(231,60),(232,60),(256,90),(310,190)]:
        w('pointer_x',x);w('pointer_y',y);r.call('pointer_init');r.call('cursor');capture(f'pointer-{x}-{y}',pointer_at=(x,y))
    r.dump('pointer-cap.bin',S['pointer_cap'],S['pointer_cap']);r.dump('sprite-enable.bin',0xd015,0xd015)
    if enhanced and not reu:
        rows=[[1+(x+y)%14 for x in range(64)] for y in range(48)];raw=pack(rows)
        path=r.out/'large-brush.bin';path.write_bytes(raw);r.commands.append(f'bload "{path}" 0 $e000')
        for k,v in [('brush_valid',1),('brush_width',64),('brush_height',48),('brush_stride',32)]:w(k,v)
        r.call('sync_brush');r.call('cursor');capture('large-brush-pointer-fallback',pointer_at=(310,190));r.dump('fallback-enable.bin',0xd015,0xd015);r.dump('large-brush-cache.bin',0xe000,0xe7ff)
    r.commands.append('quit');mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[vice,'-default','-'+standard,'-warp','+sound','-directory',data,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','400000000']+(['-reu','-reusize',str(reu)] if reu else ['+reu'])
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
    assert p.returncode==0,(r.out,p.returncode)
    im=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=im.getbbox()[:2];palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)];assert len(set(palette))==16
    for name,expected_doc,expected_frame in frames:
        assert (r.out/(name+'-doc.bin')).read_bytes()==expected_doc,(standard,reu,name,'document')
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):
                expected=palette[(expected_frame[y*160+x//2]>>(0 if x&1 else 4))&15]
                assert im.getpixel((ox+2*x,oy+y))==expected,(standard,reu,enhanced,name,x,y,im.getpixel((ox+2*x,oy+y)),expected)
    cap=(r.out/'pointer-cap.bin').read_bytes()[0];assert bool(cap)==enhanced
    assert (r.out/'sprite-enable.bin').read_bytes()[0]&7==(1 if enhanced else 7)
    if enhanced and not reu:
        assert (r.out/'fallback-enable.bin').read_bytes()[0]&7==7 and (r.out/'large-brush-cache.bin').read_bytes()==raw
    result={'standard':standard,'reu_kb':reu,'enhanced':enhanced,'passed':True,'exact_frames':len(frames),'vice_binary_sha256':hashlib.sha256(Path(vice).read_bytes()).hexdigest()};print('PASS creative',result,flush=True);return result

def main():
    runs=[suite(s,k) for s in ('pal','ntsc') for k in (512,16384)]+[suite('pal',512,False),suite('ntsc',16384,False)]
    result={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':runs,'scope':'Actual enhanced/legacy Kawari sprite compositing, Bezier gesture previews/commit/cancel, stationary and clipped FG/BG circular spray, undo and exact UI/document pixels'}
    (B/'creative-vice-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
