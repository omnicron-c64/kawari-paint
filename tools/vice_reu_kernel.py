"""Actual Kawari VICE boot gate, REU allocator, layer and module checks."""
import hashlib,json,subprocess
from pathlib import Path
from PIL import Image
from vice_worker import Run,B,S
from vice_creative import ENH_VICE,ENH_DATA
from framebuffer import compose

def launch(out,commands,standard,kb,media=None):
    commands+=['quit'];mon=out/'run.mon';mon.write_text('\n'.join(commands)+'\n')
    cmd=[ENH_VICE,'-default','-'+standard,'-warp','+sound','-directory',ENH_DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','reset' if media else 'ready','-limitcycles','700000000']
    cmd+=['-reu','-reusize',str(kb)] if kb else ['+reu']
    if not media:cmd += ['-8',str(B/'kawari-paint.d64'),'+drive8truedrive','-virtualdev8']
    if media:cmd+=['-8',str(B/'kawari-paint.d64'),'+drive8truedrive','-virtualdev8','-autostart',str(B/'kawari-paint.d64')]
    with (out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
    assert p.returncode==0,(out,p.returncode)

def unsupported(standard,kb):
    out=B/f'reu-rejected-{standard}-{kb}k';out.mkdir(exist_ok=True)
    commands=[f'break ${S["startup_halt"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810']
    # The rejection loop starts before a new video frame has been rendered.
    # Wait through two real raster frames before testing the visible message.
    target=S['startup_halt']-1
    for _ in range(2):commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${S["frame_wait"]:04x}']
    commands += [f'bsave "{out}/screen.bin" 0 $0400 $07e7',f'bsave "{out}/ready.bin" 0 ${S["reu_kernel_ready"]:04x} ${S["reu_kernel_ready"]:04x}',f'screenshot "{out}/rejected.png" 2']
    launch(out,commands,standard,kb)
    text=(out/'screen.bin').read_bytes();assert bytes(c&63 for c in b'512 KB REU REQUIRED') in text and (out/'ready.bin').read_bytes()==b'\0'
    im=Image.open(out/'rejected.png').convert('RGB');assert im.getpixel((0,0))==(0,0,0)
    assert sum(n for n,color in im.getcolors(im.width*im.height) if color!=(0,0,0))>100
    return dict(standard=standard,reu_kb=kb,passed=True,accepted=False,checks='Legible minimum-REU rejection')

def supported(standard,kb,media='prg',deep=False):
    r=Run(standard,kb,'reu-kernel-'+media);r.commands=[f'break ${S["ready"]:04x}']+([f'load "{B}/kawari-paint.prg" 0','g $0810'] if media=='prg' else ['x']);r.count=0
    r.dump('map.bin',S['reu_page_owner'],S['reu_page_owner']+55)
    for name in ('capacity','reu_total_slots','reu_history_slots'):r.dump(name+'.bin',S[name],S[name]+1)
    r.dump('bank.bin',S['reu_arena_bank'],S['reu_arena_bank'])
    r.dump('boot-doc.bin',0x4000,0xbcff)
    r.hook(['LDA #0','STA $d015']);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/boot.png" 2')
    expected=bytes(compose(bytes(32000),(B/'ui.bin').read_bytes(),reu=True,builtin_shape=1))
    r.call('prefs_reu');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/reu-info.png" 2');r.call('ui_close_menu')
    if deep:
        r.call('preload_tools')
        pattern=bytes((i*53+17)&255 for i in range(1792));p=r.out/'workspace-seed.bin';p.write_bytes(pattern);r.commands.append(f'bload "{p}" 0 $c800')
        r.call('render_ui');r.dump('workspace-after-chrome.bin',0xc800,0xceff)
        r.hook(['LDA #12','LDY #4',f'JSR ${S["reu_alloc"]:04x}','PHP','PLA','STA $c980']);r.dump('allocated-map.bin',S['reu_page_owner'],S['reu_page_owner']+55);r.dump('allocated-flags.bin',0xc980,0xc980)
        r.hook(['LDA #1',f'JSR ${S["reu_free"]:04x}','PHP','PLA','STA $c980']);r.dump('pinned-free-flags.bin',0xc980,0xc980)
        r.hook(['LDA #12',f'JSR ${S["reu_free"]:04x}']);r.dump('freed-map.bin',S['reu_page_owner'],S['reu_page_owner']+55)
        r.commands.append(f'bload "{p}" 0 $c800')
        # A mask span crosses a 64KB boundary in one of the upper layer records.
        for label,values in [('rk_cpu',[0,0xc8]),('rk_length',[0,7]),('rk_object_offset',[0,0x7d])]:r.write(label,values)
        r.hook(['LDA #3','LDX #$90',f'JSR ${S["reu_object_dma"]:04x}','PHP','PLA','STA $c980']);r.dump('mask-write-flags.bin',0xc980,0xc980)
        # Confirm opaque base-layer coverage on actual emulated REU hardware.
        r.hook(['LDA #2','LDX #$91',f'JSR ${S["reu_object_dma"]:04x}'])
        r.dump('base-layer-mask.bin',0xc800,0xceff)
        # Clear CPU buffer with a file, fetch it back from the isolated layer.
        z=r.out/'workspace-zero.bin';z.write_bytes(bytes(1792));r.commands.append(f'bload "{z}" 0 $c800')
        r.hook(['LDA #3','LDX #$91',f'JSR ${S["reu_object_dma"]:04x}']);r.dump('layer-mask-roundtrip.bin',0xc800,0xceff)
        # Real code-module entry and nested chrome restoration on cancellation.
        r.commands.append(f'bload "{p}" 0 $c800');r.commands.append(f'break ${S["pal_loop"]:04x}')
        r.call('palette_editor');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/palette-module.png" 2');r.call('pal_cancel_key');r.dump('workspace-after-palette.bin',0xc800,0xceff);r.dump('module-active.bin',S['module_active'],S['module_active'])
        # Poison a cached instruction through the private test hook; the public
        # allocator intentionally cannot write to the system/module resource.
        original=(B/'palette-editor.bin').read_bytes()[17]
        def poke(value):
            r.hook([f'LDA #${value:02x}','STA $c900'])
            for k,v in [('rk_cpu',[0,0xc9]),('rk_length',[1,0]),('rk_offset',[17,0xc0])]:r.write(k,v)
            r.hook(['LDA #$90',f'JSR ${S["reu_dma"]:04x}'])
        poke(original^1);r.call('palette_editor');r.dump('corrupt-error.bin',S['module_error'],S['module_error']);r.dump('corrupt-active.bin',S['module_active'],S['module_active'])
        poke(original);r.call('palette_editor');r.call('pal_cancel_key');r.dump('repaired-error.bin',S['module_error'],S['module_error'])
        r.call('upload');r.dump('final-doc.bin',0x4000,0xbcff)
    launch(r.out,r.commands,standard,kb,media=='d64')
    read=lambda n:(r.out/n).read_bytes()
    ownership=bytes([1]*8+[2]*5+[3]*5+[4]*5+[5]*5+[6]*4+[7]*4+[8]*5+[9]*5+[10]*5+[11]*5)
    assert read('map.bin')==ownership
    assert int.from_bytes(read('capacity.bin'),'little')==kb//64-7
    assert int.from_bytes(read('reu_total_slots.bin'),'little')==kb//32
    assert int.from_bytes(read('reu_history_slots.bin'),'little')==kb//64-7
    assert read('bank.bin')==bytes([kb//64-7])
    assert read('boot-doc.bin')==bytes(32000)
    im=Image.open(r.out/'boot.png').convert('RGB');ox,oy=im.getbbox()[:2]
    palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
    for y in range(200):
        for x in range(320):assert im.getpixel((ox+2*x,oy+y))==palette[(expected[y*160+x//2]>>(0 if x&1 else 4))&15]
    info=bytes(compose(bytes(32000),(B/'ui.bin').read_bytes(),reu=True,builtin_shape=1,menu=9,capacity=kb//64-7,total_slots=kb//32))
    info_im=Image.open(r.out/'reu-info.png').convert('RGB')
    for y in range(200):
        for x in range(320):assert info_im.getpixel((ox+2*x,oy+y))==palette[(info[y*160+x//2]>>(0 if x&1 else 4))&15]
    if deep:
        assert read('workspace-after-chrome.bin')==pattern and read('workspace-after-palette.bin')==pattern
        assert read('allocated-map.bin')==ownership and read('allocated-flags.bin')[0]&1
        assert read('pinned-free-flags.bin')[0]&1 and read('freed-map.bin')==ownership
        assert read('base-layer-mask.bin')==bytes([255])*1792
        assert not read('mask-write-flags.bin')[0]&1 and read('layer-mask-roundtrip.bin')==pattern
        assert read('module-active.bin')==b'\0' and read('corrupt-error.bin')==b'\3' and read('corrupt-active.bin')==b'\0' and read('repaired-error.bin')==b'\0'
        assert read('final-doc.bin')==bytes(32000)
    return dict(standard=standard,reu_kb=kb,media=media,passed=True,accepted=True,deep_module_allocator_tests=deep,exact_frames=2)

def main():
    runs=[]
    for s in ('pal','ntsc'):
        for k in (0,128,256):runs.append(unsupported(s,k));print('PASS reject',s,k,flush=True)
        for k in (512,1024,2048,4096,8192,16384):runs.append(supported(s,k,deep=k in (512,16384)));print('PASS required REU',s,k,flush=True)
    runs += [supported('pal',512,'d64'),supported('ntsc',16384,'d64')]
    report={'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'runs':runs,'scope':'Actual enhanced Kawari VICE: startup gate, all supported sizes, upper-bank allocator/mask transfers, executable module loading, nested context restoration, corrupted module rejection/recovery, PRG/D64 and exact startup frames'}
    (B/'reu-kernel-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
