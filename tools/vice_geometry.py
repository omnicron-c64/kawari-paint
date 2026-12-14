"""Actual Kawari VICE geometry raster, preview, fill and undo integration."""

from pathlib import Path
import hashlib,json,subprocess
from PIL import Image
from vice_worker import Run,VICE,DATA,B,S
from framebuffer import compose
from test_geometry import circle,ellipse,clipped,flood_reference
from test_tools import set_pixel
from test_increment import solid

def suite(standard,reu):
    r=Run(standard,reu,"geometry");r.out=B/f'geometry-{standard}-{reu}k';r.out.mkdir(exist_ok=True)
    # Reinitialize commands because Run initially seeds its worker-specific DOC.
    r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810'];r.count=0
    from vice_modules import warm_cache
    warm_cache(r)
    r.hook(['LDA #$00','STA $d015'])
    frames=[];states=[];owners=bytes([3])*6+bytes([10])*32+bytes(0x7a-38)+bytes([2])*6+bytes([1])*125+bytes(3) if reu else bytes([1])*125+bytes([6])*125+bytes([2])*6
    def w(key,value):r.write(key,[value&255,value>>8] if key.endswith('_x') or key in ('flood_queue_limit',) else [value])
    def seed(name,doc,visible):
        path=r.out/(name+'-seed.bin');path.write_bytes(doc);r.commands.append(f'bload "{path}" 0 $4000');w('ui_visible',visible)
        w('preview_active',0);w('preview_mode',0);w('stroke',0);w('last_buttons',0);w('input_lock',0);w('buttons',0);w('foreground',9);w('background',3);r.call('upload')
        w('pen_radius',0);w('ui_builtin_shape',1)
    def record(name,doc,visible,tool=0,fg=9,bg=3,preview=None):
        r.dump(name+'-doc.bin',0x4000,0xbcff);r.dump(name+'-owners.bin',0xc000,0xc0ff)
        r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        expected=bytearray(compose(doc,(B/'ui.bin').read_bytes(),foreground=fg,background=bg,tool=tool,reu=bool(reu))) if visible else bytearray(doc)
        if preview:
            for x,y in preview:set_pixel(expected,x,y,((doc[y*160+x//2]>>(0 if x&1 else 4))&15)^15)
        frames.append((name,bytes(expected)));states.append((name,bytes(doc)))
    # The palette strip calibrates the actual emulator's 16 colors and frame origin.
    seed('calibration',bytes(32000),1);record('calibration',bytes(32000),True)
    conic_cases=[((90,70),(145,110)),((319,199),(0,0)),((0,0),(0,0))]
    elliptic_cases=[((273,181),(4,14)),((0,0),(319,199)),((40,20),(40,180)),((60,60),(63,63))]
    for tool,oracle,ends in ((6,circle,conic_cases),(7,ellipse,elliptic_cases),(9,circle,conic_cases),(10,ellipse,elliptic_cases)):
        for n,(a,b) in enumerate(ends):
            visible=n==0;name=f'shape-{tool}-{n}';seed(name,bytes(32000),visible);w('tool',tool);r.call('render_status')
            # Exercise the real down/drag/release path, not just the renderer.
            for x,y in (a,b,(b[0]-1 if b[0]>1 else b[0],b[1])):
                w('pointer_x',x);w('pointer_y',y);w('buttons',2);r.call('dispatch')
            # Restore the exact endpoint after a moved preview.
            w('pointer_x',b[0]);w('pointer_y',b[1]);r.call('dispatch')
            record(name+'-preview',bytes(32000),visible,tool,preview=clipped(oracle(a,b),visible))
            if n==1:w('pen_radius',3);w('ui_builtin_shape',0)
            w('buttons',0);r.call('dispatch');expected=bytearray(32000)
            points=oracle(a,b)
            if tool>=9:points=solid(points)
            elif n==1:points={(x+dx,y+dy) for x,y in points for dx in range(-3,4) for dy in range(-3,4)}
            for x,y in clipped(points,False):set_pixel(expected,x,y,3)
            record(name,expected,visible,tool);r.call('undo');record(name+'-undo',bytes(32000),visible,tool)
    maze=bytearray([0x22]*32000)
    for y in range(20,61):
        for x in range(20,91):
            if y in (20,60) or x%6 not in (0,1) or y%9==0:set_pixel(maze,x,y,0)
    for y in range(30,34):
        for x in range(50,54):set_pixel(maze,x,y,7)
    for y in range(100,110):
        for x in range(100,110):set_pixel(maze,x,y,0)
    for name,doc,visible,point,cap,color in [('full-fill',bytes(32000),False,(0,0),2048,7),('ui-fill',bytes(32000),True,(100,100),2048,7),('maze-fill',maze,False,(20,20),2048,7),('overflow-fill',maze,False,(20,20),1,7),('zero-ring-fill',maze,False,(20,20),0,7),('noop-fill',maze,False,(10,10),2048,2)]:
        seed(name,doc,visible);w('tool',8);w('foreground',color);r.call('render_status');w('pointer_x',point[0]);w('pointer_y',point[1]);w('flood_queue_limit',cap);w('buttons',1);r.call('dispatch')
        expected=flood_reference(doc,point,color,visible);record(name,expected,visible,8,color)
        # Held fire must not make another history entry or retrigger the fill.
        r.call('dispatch');r.dump(name+'-held.bin',0x4000,0xbcff)
        if name!='noop-fill':r.call('undo');record(name+'-undo',doc,visible,8,color)
    # Save copied resident bank bytes before any geometry variables are mutated?
    # Startup relocation is independently checked by full bootstrap tests.
    r.commands+=['quit'];mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','700000000']
    cmd+=['-reu','-reusize',str(reu)] if reu else ['+reu']
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=900)
    assert p.returncode==0,(standard,reu,p.returncode)
    for name,doc in states:
        actual=(r.out/(name+'-doc.bin')).read_bytes();assert actual==doc,(standard,reu,name,'document',next((i for i,(a,b) in enumerate(zip(actual,doc)) if a!=b),None))
        assert (r.out/(name+'-owners.bin')).read_bytes()==owners,(name,'VRAM ownership')
        held=r.out/(name+'-held.bin')
        if held.exists():assert held.read_bytes()==doc,(name,'held fire')
    im=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=im.getbbox()[:2];palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
    assert len(set(palette))==16
    for name,expected in frames:
        im=Image.open(r.out/(name+'.png')).convert('RGB')
        for y in range(200):
            for x in range(320):
                color=(expected[y*160+x//2]>>(0 if x&1 else 4))&15
                assert im.getpixel((ox+2*x,oy+y))==palette[color],(standard,reu,name,'display',x,y)
    result={'standard':standard,'reu_kb':reu,'passed':True,'frames':len(frames),'cases':[name for name,_ in states]};print(f'PASS geometry {standard} {reu}KB: {len(frames)} exact frames',flush=True);return result

def main():
    runs=[suite(standard,reu) for standard in ('pal','ntsc') for reu in (512,16384)]
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),'runs':runs,'scope':'Native circle/ellipse previews, commits, undo and connected flood fill, including bounded-ring overflow recovery; every document and displayed pixel compared'}
    (B/'geometry-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
