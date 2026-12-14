"""Actual VICE clipped-brush timing and mid-fill visibility regression."""

import hashlib,json,re,subprocess
from pathlib import Path
from PIL import Image
from assemble import assemble
from vice_worker import Run,B,S,VICE,DATA
from framebuffer import compose
from test_tools import set_pixel
from test_geometry import clipped

def suite(standard,reu):
    r=Run(standard,reu,"increment");r.out=B/f'increment-{standard}-{reu}k';r.out.mkdir(exist_ok=True)
    r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];r.count=0;r.hook(['LDA #0','STA $d015'])
    from vice_modules import warm_cache
    warm_cache(r)
    doc=bytes((i*13+i//160)&255 for i in range(32000));path=r.out/'seed.bin';path.write_bytes(doc);r.commands.append(f'bload "{path}" 0 $4000');r.call('upload')
    frames=[];docs=[];timings=[]
    def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') else [v])
    def capture(name,expected,expected_doc):
        r.dump(name+'-doc.bin',0x4000,0xbcff);docs.append((name,bytes(expected_doc)));r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2');frames.append((name,bytes(expected)))
    capture('calibration',compose(doc,(B/'ui.bin').read_bytes(),reu=bool(reu)),doc)
    pattern=[[(3*x+5*y)&15 for x in range(48)] for y in range(43)];r.seed(pattern);r.hook(['LDA #0','STA $d015']);w('brush_key',0);w('foreground',9);w('background',3);w('tool',1)
    for mode in (0,2):
        for x,y in ((150,100),(240,100),(273,181),(255,170)):
            name=f'brush-{mode}-{x}-{y}';r.commands.append(f'bload "{path}" 0 $4000');w('brush_mode',mode);w('buttons',0);r.call('upload');w('pointer_x',x);w('pointer_y',y)
            base=compose(doc,(B/'ui.bin').read_bytes(),foreground=9,background=3,tool=1,reu=bool(reu),brush_mode=mode,labels=(B/'brush-labels.bin').read_bytes());expected=bytearray(base);painted=bytearray(doc)
            for yy,row in enumerate(pattern):
                for xx,c in enumerate(row):
                    if (mode==0 and c==0):continue
                    if clipped({(x+xx,y+yy)},True):set_pixel(expected,x+xx,y+yy,c)
                    if clipped({(x+xx,y+yy)},False):set_pixel(painted,x+xx,y+yy,c)
            r.commands.append('stopwatch reset');r.call('brush_preview_show');r.commands.append('stopwatch');timings.append((name+'-show',mode,x,y))
            capture(name+'-show',expected,doc);r.call('brush_preview_hide');capture(name+'-hide',base,doc)
            w('px',x);r.write('px',[x&255,x>>8]);w('py',y);w('ink',9);w('buttons',1)
            r.commands.append('stopwatch reset');r.call('stamp_brush');r.commands.append('stopwatch');timings.append((name+'-stamp',mode,x,y))
            r.dump(name+'-dimensions.bin',S['brush_width'],S['brush_height']);capture(name+'-stamp',expected,painted)
    # Stop after one native fill span, let two complete raster frames render,
    # and inspect the display before allowing the rest of the fill to proceed.
    zero=r.out/'zero.bin';zero.write_bytes(bytes([0x20])+bytes(31999));r.commands.append(f'bload "{zero}" 0 $4000')
    w('brush_mode',0);w('tool',8);w('foreground',7);w('background',3);w('buttons',1);w('pointer_x',50);w('pointer_y',60);r.call('upload')
    poll=S['geometry_feedback_ready'];r.commands.append(f'break ${poll:04x}');r.manual_frame_boundary=True;r.call('flood_fill');r.manual_frame_boundary=False;r.commands.append('disable 2')
    source=r.out/'mid-fill.asm';source.write_text('.org $ff00\nPHA\nTXA\nPHA\nTYA\nPHA\nPHP\n'+f'JSR ${S["frame_wait"]:04x}\nJSR ${S["frame_wait"]:04x}\n'+'PLP\nPLA\nTAY\nPLA\nTAX\nPLA\npark:\nJMP park\n')
    _,raw,syms=assemble(source,r.out);r.commands += ['> $ff00 '+raw.hex(' '),f'break ${syms["park"]:04x}','g $ff00']
    mid=bytearray(bytes([0x20])+bytes(31999))
    for x in range(320):set_pixel(mid,x,60,7)
    r.dump('mid-fill-doc.bin',0x4000,0xbcff);docs.append(('mid-fill',bytes(mid)));r.commands.append(f'screenshot "{r.out/"mid-fill.png"}" 2');frames.append(('mid-fill',compose(mid,(B/'ui.bin').read_bytes(),foreground=7,background=3,tool=8,reu=bool(reu))))
    r.commands += ['disable 3',f'g ${poll:04x}'];filled=bytearray(32000)
    for y in range(200):
        for x in range(320):set_pixel(filled,x,y,7)
    set_pixel(filled,0,0,2)
    capture('fill-done',compose(filled,(B/'ui.bin').read_bytes(),foreground=7,background=3,tool=8,reu=bool(reu)),filled)
    r.call('undo');capture('fill-undo',compose(bytes([0x20])+bytes(31999),(B/'ui.bin').read_bytes(),foreground=7,background=3,tool=8,reu=bool(reu)),bytes([0x20])+bytes(31999))
    r.commands+=['quit'];mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n');cmd=[VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','300000000']
    cmd+=['-monlog','-monlogname',str(r.out/'monitor.log')]
    cmd+=['-reu','-reusize',str(reu)] if reu else ['+reu']
    (r.out/'monitor.log').unlink(missing_ok=True)
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=180)
    assert p.returncode==0,(standard,reu,'emulator exit',p.returncode)
    for name,expected in docs:assert (r.out/(name+'-doc.bin')).read_bytes()==expected,(standard,reu,name,'document')
    im=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=im.getbbox()[:2];palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
    for name,expected in frames:
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):assert im.getpixel((ox+2*x,oy+y))==palette[(expected[y*160+x//2]>>(0 if x&1 else 4))&15],(standard,reu,name,x,y)
    cycles=[int(v) for v in re.findall(r'Stopwatch:\s+(\d+)',(r.out/'monitor.log').read_text())];assert len(cycles)==len(timings),(cycles,timings)
    measured=[{'case':name,'mode':mode,'position':[x,y],'cycles':c} for (name,mode,x,y),c in zip(timings,cycles)]
    for kind in ('show','stamp'):
        for mode in (0,2):
            rows=[v for v in measured if v['mode']==mode and v['case'].endswith(kind)];contained=next(v['cycles'] for v in rows if v['position']==[150,100])
            assert all(v['cycles']>0 if kind=='stamp' else v['cycles']<=contained+128 for v in rows if v['position']!=[150,100]),(standard,reu,kind,mode,rows)
    result={'standard':standard,'reu_kb':reu,'passed':True,'exact_frames':len(frames),'mid_fill_visible':True,'brush_cycles':measured};print(f'PASS increment {standard} {reu}KB: {len(frames)} frames, clipped feedback bounded, full-document stamps, partial fill visible',flush=True);return result

def main():
    # This group can run beside the long geometry/path suite. A second
    # coordinator waits and then reuses the exact matching completed report.
    import fcntl
    with (B/'increment-run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        locked_main()

def locked_main():
    import concurrent.futures,sys
    fingerprint=hashlib.sha256()
    for name in ('vice_increment.py','vice_worker.py','assemble.py','framebuffer.py','ui_assets.py','test_geometry.py','test_increment.py','test_tools.py'):
        fingerprint.update((Path(__file__).parent/name).read_bytes())
    test_sha=fingerprint.hexdigest();prg_sha=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest();path=B/'increment-vice-results.json'
    if path.exists() and '--force' not in sys.argv:
        previous=json.loads(path.read_text())
        if previous.get('prg_sha256')==prg_sha and previous.get('test_sha256')==test_sha and len(previous.get('runs',[]))==4 and all(r.get('passed') for r in previous['runs']):
            print('PASS increment: reused matching completed profiles',flush=True);return
    profiles=[(s,k) for s in ('pal','ntsc') for k in (512,16384)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:runs=list(pool.map(lambda profile:suite(*profile),profiles))
    report={'prg_sha256':prg_sha,'test_sha256':test_sha,'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),'runs':runs}
    path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
