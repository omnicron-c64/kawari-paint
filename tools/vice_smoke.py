"""Run on the Linux Kawari VICE host, alongside a build/ folder.

Loads actual PRG bytes. Monitor calls native routines through a synthetic RTS
frame; this tests rendering/REU transfers but not physical mouse timing.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import argparse
from brush_cache import pack,unpack
from PIL import Image
from framebuffer import compose

ROOT=Path(__file__).resolve().parents[1]
B=ROOT/'build'
S=json.loads((B/'symbols.json').read_text())
VICE='/root/kawari-christmas-test/vice/src/x64sc'
DATA='/root/kawari-christmas-test/vice/data'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--media',choices=('all','prg','d64'),default='all')
    parser.add_argument('--quick',action='store_true',help='PAL 128KB and NTSC without REU only')
    args=parser.parse_args()
    results=[]
    report_path=B/('vice-results-quick.json' if args.quick else 'vice-results.json' if args.media=='all' else f'vice-results-{args.media}.json')
    if report_path.exists():report_path.unlink()
    configurations=[(standard,kb,'prg') for standard in ('pal','ntsc')
                    for kb in (0,128,256,512,1024,2048,4096,8192,16384)]
    configurations += [('pal',128,'d64'),('ntsc',16384,'d64')]
    configurations=[c for c in configurations if args.media in ('all',c[2])]
    if args.quick:configurations=[('pal',128,'prg'),('ntsc',0,'prg')]
    for standard,kb,media in configurations:
        out=B/f'vice-{standard}-{kb}k-{media}';out.mkdir(exist_ok=True)
        for stale in out.glob('*.bin'):stale.unlink()
        for stale in out.glob('*.png'):stale.unlink()
        commands=[f'break ${S["ready"]:04x}']
        commands += [f'load "{B}/kawari-paint.prg" 0','g $0810'] if media=='prg' else ['x']
        # Capture only after two complete main-loop frames, including cursor.
        commands += ['x','x',
                  f'bsave "{out}/boot.bin" 0 $4000 $bcff',f'screenshot "{out}/boot.png" 2',
                  f'bsave "{out}/state.bin" 0 ${S["reu_present"]:04x} ${S["undo_count"]+1:04x}']
        def write(label,values):commands.append(f'> ${S[label]:04x} '+' '.join(f'{v:02x}' for v in values))
        def call(label):
            target=S['ready']-1
            commands.extend([f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${S[label]:04x}'])
            if label in ('flip_brush_x','flip_brush_y','rotate_brush','grow_brush','shrink_brush','resize_brush'):call('worker_wait')
        write('pointer_x',[254,0]);write('pointer_y',[90]);write('buttons',[1]);call('dispatch')
        write('pointer_x',[4,1]);write('pointer_y',[93]);call('dispatch')
        call('frame_wait');call('frame_wait')
        commands.extend([f'bsave "{out}/draw.bin" 0 $4000 $bcff',f'screenshot "{out}/draw.png" 2'])
        call('undo')
        commands.extend([f'bsave "{out}/undo.bin" 0 $4000 $bcff'])
        # Actual emulated CIA lines, not patched input state. Port numbers are
        # zero-based in jpdb. Device 37 exposes deterministic digital inputs.
        commands += ['resourceset "JoyPort2Device" "37"','jpdb 1 $1f']
        write('pointer_x',[140,0]);write('pointer_y',[90]);write('input_mode',[1])
        write('stroke',[0]);write('last_buttons',[0])
        commands += ['jpdb 1 $07','x',
                     f'bsave "{out}/joystick-state.bin" 0 ${S["pointer_x"]:04x} ${S["old_key"]:04x}',
                     'jpdb 1 $1f','x']
        # Mouse buttons share the CIA keyboard matrix: fire must paint and
        # must not invoke the C/M keyboard commands.
        # Check a genuine emulated 1351 at rest through SID/CIA. Headless
        # VICE has no host motion injection, so movement remains a model test.
        commands += ['resourceset "JoyPort1Device" "3"','resourceset "Mouse" "1"']
        call('frame_wait');call('frame_wait');call('choose_mouse')
        commands += [f'bsave "{out}/idle-before.bin" 0 ${S["pointer_x"]:04x} ${S["pointer_y"]:04x}',
                     *(['x']*8),
                     f'bsave "{out}/idle-after.bin" 0 ${S["pointer_x"]:04x} ${S["pointer_y"]:04x}']
        # VICE's I/O simulator exposes unused upper digital bits as zero.
        # Do not run idle keyboard scans with it attached to port 1: settle
        # SID without keyboard execution, then test only the pressed state.
        commands += ['resourceset "JoyPort1Device" "37"','jpdb 0 $0f']
        call('frame_wait');call('frame_wait');call('choose_mouse')
        commands += ['x',
                     f'bsave "{out}/mouse-state.bin" 0 ${S["pointer_x"]:04x} ${S["old_key"]:04x}',
                     f'bsave "{out}/mouse-draw.bin" 0 $4000 $bcff',
                     'resourceset "JoyPort1Device" "1"','x']
        call('clear_canvas')
        commands += [f'bsave "{out}/clear.bin" 0 $4000 $bcff']
        call('undo');commands += [f'bsave "{out}/clear-undo.bin" 0 $4000 $bcff','x','x',
                     f'screenshot "{out}/final.png" 2']
        if kb==16384:
            write('next_slot',[255,1]);write('undo_count',[0,0]);call('snapshot')
            commands += [f'bsave "{out}/upper-slot-state.bin" 0 ${S["next_slot"]:04x} ${S["undo_count"]+1:04x}']
            write('px',[20,0]);write('py',[20]);write('ink',[7]);call('plot')
            call('undo');commands += [f'bsave "{out}/upper-slot-undo.bin" 0 $4000 $bcff']
        if kb==128:
            write('next_slot',[0,0]);write('undo_count',[0,0])
            for color in range(1,7):
                write('px',[20,0]);write('py',[20]);write('ink',[color]);call('plot');call('snapshot')
            for color in (6,5,4,3):
                call('undo');commands += [f'bsave "{out}/ring-{color}.bin" 0 $4000 $bcff']
        # Full document survives hide/show, including pixels beneath chrome.
        call('toggle_ui');write('px',[0,0]);write('py',[0]);write('ink',[6]);write('pen_radius',[3]);write('ui_builtin_shape',[0]);call('dot')
        write('px',[63,1]);write('py',[199]);write('ink',[7]);call('dot');write('pen_radius',[0]);write('ui_builtin_shape',[1])
        commands += [f'bsave "{out}/full.bin" 0 $4000 $bcff']
        call('toggle_ui');call('toggle_ui')
        commands += [f'bsave "{out}/full-restored.bin" 0 $4000 $bcff']
        call('toggle_ui')
        # A geometric preview never enters the document. Release commits once.
        write('tool',[3]);write('foreground',[3]);write('buttons',[1]);write('stroke',[0]);write('last_buttons',[0])
        call('render_status')
        write('pointer_x',[40,0]);write('pointer_y',[40]);call('dispatch')
        write('pointer_x',[80,0]);write('pointer_y',[55]);call('dispatch')
        commands += [f'bsave "{out}/preview.bin" 0 $4000 $bcff']
        write('pointer_x',[200,0]);write('pointer_y',[140]);call('cursor');call('frame_wait');call('frame_wait')
        commands += [f'screenshot "{out}/preview.png" 2']
        write('buttons',[0]);call('dispatch')
        commands += [f'bsave "{out}/line.bin" 0 $4000 $bcff']
        call('undo');commands += [f'bsave "{out}/line-undo.bin" 0 $4000 $bcff']
        write('tool',[4]);write('background',[7]);write('buttons',[2]);write('last_buttons',[0])
        write('pointer_x',[90,0]);write('pointer_y',[80]);call('dispatch')
        write('pointer_x',[60,0]);write('pointer_y',[60]);call('dispatch');write('buttons',[0]);call('dispatch')
        commands += [f'bsave "{out}/rectangle.bin" 0 $4000 $bcff']
        call('undo');commands += [f'bsave "{out}/rectangle-undo.bin" 0 $4000 $bcff']
        # Capture an odd-width, multicolor brush using the native blitter.
        pattern=[[2,1,3,2,4],[5,2,6,7,8],[9,10,2,11,12]]
        write('background',[2]);write('tool',[0])
        for yy,row in enumerate(pattern):
            for xx,color in enumerate(row):
                write('px',[10+xx,0]);write('py',[20+yy]);write('ink',[color]);call('plot')
        write('anchor_x',[14,0]);write('anchor_y',[22]);write('end_x',[10,0]);write('end_y',[20]);call('capture_brush')
        commands += [f'bsave "{out}/brush-cache.bin" 0 $e000 $e7ff',f'bsave "{out}/brush-before.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait')
        commands += [f'screenshot "{out}/grab.png" 2']
        write('px',[101,0]);write('py',[51]);write('buttons',[1]);call('stamp_brush')
        commands += [f'bsave "{out}/brush-stamp.bin" 0 $4000 $bcff']
        call('flip_brush_x');call('rotate_brush');call('grow_brush')
        commands += [f'bsave "{out}/brush-transformed.bin" 0 $e000 $e7ff']
        call('snapshot');write('px',[17,1]);write('py',[181]);call('stamp_brush');call('undo')
        write('px',[180,0]);write('py',[120]);call('stamp_brush')
        commands += [f'bsave "{out}/brush-final.bin" 0 $4000 $bcff']
        write('pointer_x',[200,0]);write('pointer_y',[140]);call('cursor');call('frame_wait');call('frame_wait')
        commands += [f'screenshot "{out}/brush.png" 2']
        write('foreground',[14]);call('toggle_brush_mode')
        write('px',[210,0]);write('py',[100]);write('buttons',[1]);call('stamp_brush')
        commands += [f'bsave "{out}/color.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/color.png" 2']
        # Exact physical TC64 report: 52x46 selection around a 37x32 outline.
        write('foreground',[9]);write('background',[0]);write('brush_mode',[0])
        write('ui_custom_selected',[0]);write('tool',[4]);write('pen_radius',[0]);write('eraser',[0]);write('preview_mode',[0]);write('ink',[9])
        write('anchor_x',[134,0]);write('anchor_y',[76])
        write('end_x',[170,0]);write('end_y',[107]);call('draw_shape')
        write('anchor_x',[127,0]);write('anchor_y',[70])
        write('end_x',[178,0]);write('end_y',[115]);call('upload');call('capture_brush')
        commands += [f'bsave "{out}/large-cache.bin" 0 $e000 $e7ff']
        write('px',[63,0]);write('py',[73]);write('buttons',[1]);call('stamp_brush')
        commands += [f'bsave "{out}/large-brush.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/large-brush.png" 2']
        # Live brush feedback must exist only in display VRAM, never files/undo.
        write('buttons',[0]);write('pointer_x',[201,0]);write('pointer_y',[131]);call('cursor')
        call('brush_preview_show');call('frame_wait');call('frame_wait')
        commands += [f'bsave "{out}/floating-doc.bin" 0 $4000 $bcff',f'screenshot "{out}/floating.png" 2']
        call('brush_preview_hide');call('frame_wait');call('frame_wait')
        commands += [f'screenshot "{out}/no-trails.png" 2']
        write('pointer_x',[240,0]);write('pointer_y',[160]);call('cursor');call('brush_preview_show')
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/floating-edge.png" 2']
        call('brush_preview_hide')
        # Filled rectangle keeps a reversible outline until release, then
        # exercises the FPGA block-fill engine in both VRAM bank profiles.
        write('buttons',[0]);call('dispatch')  # consume post-worker release lock
        write('tool',[5]);write('background',[2]);write('buttons',[2]);write('stroke',[0]);write('last_buttons',[0]);call('render_status')
        write('pointer_x',[250,0]);write('pointer_y',[170]);call('dispatch')
        write('pointer_x',[235,0]);write('pointer_y',[150]);call('dispatch');call('cursor')
        commands += [f'bsave "{out}/filled-preview-doc.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/filled-preview.png" 2']
        write('buttons',[0]);call('dispatch');commands += [f'bsave "{out}/filled.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/filled.png" 2']
        call('undo');commands += [f'bsave "{out}/filled-undo.bin" 0 $4000 $bcff']
        write('tool',[1]);write('brush_mode',[2]);call('render_status')
        write('px',[201,0]);write('py',[100]);write('buttons',[1]);call('stamp_brush')
        commands += [f'bsave "{out}/replace.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/replace.png" 2']
        write('buttons',[0]);write('pointer_x',[180,0]);write('pointer_y',[130]);call('cursor');call('brush_preview_show')
        commands += [f'bsave "{out}/replace-floating-doc.bin" 0 $4000 $bcff']
        call('frame_wait');call('frame_wait');commands += [f'screenshot "{out}/replace-floating.png" 2'];call('brush_preview_hide')
        commands += ['quit']
        mon=out/'run.mon';mon.write_text('\n'.join(commands)+'\n')
        cmd=[VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,
             '-reu','-reusize',str(kb or 128)] if kb else [VICE,'-default','-'+standard,'-warp','+sound','-directory',DATA,'+reu']
        cmd+=['-VICIIfilter','0','-moncommands',str(mon),'-initbreak',
              'ready' if media=='prg' else 'reset','-limitcycles',
              '60000000' if media=='prg' else '200000000']
        if media=='d64':cmd+=['-autostart',str(B/'kawari-paint.d64')]
        with (out/'vice.log').open('w') as log:
            p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        boot=(out/'boot.bin').read_bytes();draw=(out/'draw.bin').read_bytes();undo=(out/'undo.bin').read_bytes()
        assert len(boot)==32000 and len(draw)==32000 and len(undo)==32000
        state=(out/'state.bin').read_bytes();capacity=int.from_bytes(state[1:3],'little')
        assert state[0]==bool(kb) and capacity==kb//32,(standard,kb,list(state))
        assert boot!=draw
        for x,y in [(254,90),(260,93)]:
            assert (draw[y*160+x//2]>>(0 if x&1 else 4))&15==1
        assert undo==boot,'Undo should restore exact document, with REU or VRAM fallback'
        def state(name,label):return (out/name).read_bytes()[S[label]-S['pointer_x']]
        assert state('joystick-state.bin','pointer_x')==141
        assert state('joystick-state.bin','buttons')==1
        assert state('joystick-state.bin','old_key')==0
        assert state('mouse-state.bin','input_mode')==0
        assert state('mouse-state.bin','buttons')==1
        assert state('mouse-state.bin','old_key')==0
        assert (out/'idle-before.bin').read_bytes()==(out/'idle-after.bin').read_bytes(), 'Stationary 1351 must not drift'
        mouse=(out/'mouse-draw.bin').read_bytes();clear=(out/'clear.bin').read_bytes()
        assert clear==bytes(32000),'Clear must erase full document'
        assert (out/'clear-undo.bin').read_bytes()==mouse
        if kb==16384:
            assert (out/'upper-slot-state.bin').read_bytes()==bytes([0,0,1,0])
            assert (out/'upper-slot-undo.bin').read_bytes()==(out/'clear-undo.bin').read_bytes()
        if kb==128:
            for color in (6,5,4,3):
                assert (out/f'ring-{color}.bin').read_bytes()[20*160+10]>>4==color
        full=(out/'full.bin').read_bytes()
        assert full[0]>>4==6 and full==(out/'full-restored.bin').read_bytes()
        def color_at(raw,x,y):return (raw[y*160+x//2]>>(0 if x&1 else 4))&15
        assert all(color_at(full,x,y)==6 for y in range(4) for x in range(4))
        assert all(color_at(full,x,y)==7 for y in range(196,200) for x in range(316,320))
        assert (out/'preview.bin').read_bytes()==full
        line=(out/'line.bin').read_bytes()
        assert line[40*160+20]>>4==3 and line[55*160+40]>>4==3
        assert (out/'line-undo.bin').read_bytes()==full
        rectangle=(out/'rectangle.bin').read_bytes()
        assert all(color_at(rectangle,x,y)==7 for y in range(60,81) for x in range(60,91) if x in (60,90) or y in (60,80))
        assert (out/'rectangle-undo.bin').read_bytes()==full
        cache=(out/'brush-cache.bin').read_bytes()
        assert unpack(cache,5,3)==pattern
        expected=bytearray((out/'brush-before.bin').read_bytes())
        for yy,row in enumerate(pattern):
            for xx,color in enumerate(row):
                if color==2:continue
                x=101+xx;y=51+yy;a=y*160+x//2;s=0 if x&1 else 4
                expected[a]=(expected[a]&(255^(15<<s)))|(color<<s)
        assert (out/'brush-stamp.bin').read_bytes()==expected
        flipped=[row[::-1] for row in pattern]
        rotated=[list(row) for row in zip(*flipped[::-1])]
        enlarged=[[c for c in row for _ in range(2)] for row in rotated for _ in range(2)]
        cache=(out/'brush-transformed.bin').read_bytes()
        assert unpack(cache,len(enlarged[0]),len(enlarged))==enlarged
        color=(out/'color.bin').read_bytes()
        for yy,row in enumerate(enlarged):
            for xx,c in enumerate(row):
                if c!=2:assert color_at(color,210+xx,100+yy)==14
        large=(out/'large-brush.bin').read_bytes()
        assert (out/'filled-preview-doc.bin').read_bytes()==large and (out/'filled-undo.bin').read_bytes()==large
        filled=bytearray(large)
        for y in range(150,171):
            for x in range(235,251):
                a=y*160+x//2;s=0 if x&1 else 4;filled[a]=(filled[a]&(255^(15<<s)))|(2<<s)
        assert (out/'filled.bin').read_bytes()==filled,'Filled rectangle differs from reference'
        replacement=bytearray(large)
        for yy in range(46):
            for xx in range(52):
                c=color_at(large,127+xx,70+yy);x=201+xx;y=100+yy;a=y*160+x//2;s=0 if x&1 else 4
                replacement[a]=(replacement[a]&(255^(15<<s)))|(c<<s)
        assert (out/'replace.bin').read_bytes()==replacement and (out/'replace-floating-doc.bin').read_bytes()==replacement,'Opaque brush stamp/feedback changed wrong pixels'
        assert (out/'floating-doc.bin').read_bytes()==large,'Floating brush changed artwork'
        assert all(color_at(large,x,y)==9 for y in range(79,111) for x in range(70,107) if x in (70,106) or y in (79,110)), 'Large brush lost rectangle edges'
        # Compare every logical display pixel against the composed framebuffer,
        # except the sprite cursor which intentionally has no shadow pixels.
        im=Image.open(out/'boot.png').convert('RGB')
        bounds=im.getbbox()
        assert bounds is not None,'Blank frame capture'
        ox,oy=bounds[:2]
        palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
        assert len(set(palette))==16,'Palette missing colors or incomplete frame'
        ui=(B/'ui.bin').read_bytes()
        filled_preview=bytearray(compose(large,ui,foreground=9,background=2,tool=5,reu=bool(kb),input_mode=0,custom_selected=True))
        for y in range(150,171):
            for x in range(235,251):
                if x in (235,250) or y in (150,170):
                    a=y*160+x//2;s=0 if x&1 else 4;filled_preview[a]^=15<<s
        replacement_frame=compose(replacement,ui,foreground=9,background=2,tool=1,reu=bool(kb),input_mode=0,brush_mode=2,labels=(B/'brush-labels.bin').read_bytes())
        replacement_float=bytearray(replacement_frame)
        for yy in range(46):
            for xx in range(52):
                c=color_at(large,127+xx,70+yy);x=180+xx;y=130+yy;a=y*160+x//2;s=0 if x&1 else 4
                replacement_float[a]=(replacement_float[a]&(255^(15<<s)))|(c<<s)
        def floating(x,y):
            result=bytearray(compose(large,ui,foreground=9,background=0,tool=1,reu=bool(kb),input_mode=0))
            for yy in range(46):
                for xx in range(52):
                    c=color_at(large,127+xx,70+yy);sx=x+xx;sy=y+yy
                    if not c or not (4<=sx<=273 and 14<=sy<=181):continue
                    a=sy*160+sx//2;s=0 if sx&1 else 4
                    result[a]=(result[a]&(255^(15<<s)))|(c<<s)
            return result
        preview=bytearray(compose(full,ui,foreground=3,tool=3,reu=bool(kb),input_mode=0))
        # Independent known-slope Bresenham path: dx=40, dy=15.
        x,y,err=40,40,25
        while True:
            a=y*160+x//2;s=0 if x&1 else 4;preview[a]^=15<<s
            if (x,y)==(80,55):break
            twice=2*err
            if twice>=-15:err-=15;x+=1
            if twice<=40:err+=40;y+=1
        for frame,expected,cursor in [('boot.png',compose(boot,ui,reu=bool(kb)),(140,90)),
                ('preview.png',preview,(200,140)),
                ('grab.png',compose((out/'brush-before.bin').read_bytes(),ui,foreground=3,background=2,tool=1,reu=bool(kb),input_mode=0),(200,140)),
                ('brush.png',compose((out/'brush-final.bin').read_bytes(),ui,foreground=3,background=2,tool=1,reu=bool(kb),input_mode=0),(200,140)),
                ('color.png',compose(color,ui,foreground=14,background=2,tool=1,reu=bool(kb),input_mode=0,brush_mode=1,labels=(B/'brush-labels.bin').read_bytes()),(200,140)),
                ('large-brush.png',compose(large,ui,foreground=9,background=0,tool=1,reu=bool(kb),input_mode=0),(200,140)),
                ('floating.png',floating(201,131),(201,131)),
                ('no-trails.png',compose(large,ui,foreground=9,background=0,tool=1,reu=bool(kb),input_mode=0),(201,131)),
                ('floating-edge.png',floating(240,160),(240,160)),
                ('filled-preview.png',filled_preview,(235,150)),
                ('filled.png',compose(filled,ui,foreground=9,background=2,tool=5,reu=bool(kb),input_mode=0,custom_selected=True),(235,150)),
                ('replace.png',replacement_frame,(235,150)),
                ('replace-floating.png',replacement_float,(180,130))]:
            frame=Image.open(out/frame).convert('RGB')
            for y in range(200):
                for x in range(320):
                    if cursor[0]-2<=x<=cursor[0]+25 and cursor[1]-2<=y<=cursor[1]+22:continue
                    color=(expected[y*160+x//2]>>(0 if x&1 else 4))&15
                    assert frame.getpixel((ox+2*x,oy+y))==palette[color],(standard,kb,'screen pixel',x,y)
        assert p.returncode==0
        results.append({'standard':standard,'reu_kb':kb,'media':media,'capacity_slots':capacity,'passed':True})
        print(f'PASS {standard} {kb}KB {media}',flush=True)
    commit=subprocess.run(['git','-C',str(Path(VICE).parent.parent),'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip()
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),
            'vice_commit':commit,'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':results,
            'scope':'Kawari VICE boot, all REU sizes, CIA input, document/UI separation, line previews, VRAM undo, brush blitter pickup/stamp, transforms, clipping, screen pixel checks; physical proportional movement remains unverified'}
    report_path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
