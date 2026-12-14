"""Build a native C64 PRG and D64. No ROM assets are redistributed."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw
from assemble import assemble

ROOT = Path(__file__).resolve().parents[1]
PALETTE = ['#101018','#f4f1df','#963c49','#78cbd0','#9b51a5','#65ad61',
           '#393e9a','#e5d377','#a66b3d','#66501f','#d47f87','#414654',
           '#737985','#a6df9d','#777fd0','#b4bac3']
# Original 3x5 uppercase font, expanded to a comfortable 4x6 cell.
FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:+./<> ', [
'010101111101101','110101110101110','011100100100011','110101101101110',
'111100110100111','111100110100100','011100101101011','101101111101101',
'111010010010111','001001001101010','101101110101101','100100100100111',
'101111111101101','101111111111101','010101101101010','110101110100100',
'010101101111011','110101110101101','011100010001110','111010010010010',
'101101101101111','101101101101010','101101111111101','101101010101101',
'101101010010010','111001010100111','111101101101111','010110010010111',
'110001111100111','110001010001110','101101111001001','111100110001110',
'011100111101111','111001010010010','111101111101111','111101111001110',
'000000111000000','000010000010000','000010111010000','000000000000010',
'001001010100100','001010100010001','100010001010100','000000000000000']))

FONT['^']='010111010010010'

def ui():
    from ui_assets import make_ui
    return make_ui(PALETTE,FONT)

def chrome_stream(packed):
    from chrome_codec import encode,decode
    stream=encode(packed)
    document=bytes((i*29+i//160)&255 for i in range(32000))
    expected=bytearray(packed)
    for y in range(14,182):expected[y*160+2:y*160+137]=document[y*160+2:y*160+137]
    assert decode(stream,document)==expected
    return stream

def disk(prg):
    sectors=[0]+[21]*17+[19]*7+[18]*6+[17]*5
    def off(t,s): return (sum(sectors[1:t])+s)*256
    out=bytearray(174848); used={(18,0),(18,1)}
    free=[(t,s) for t in range(1,36) if t!=18 for s in range(sectors[t])]
    chain=free[:(len(prg)+253)//254]
    for n,(t,s) in enumerate(chain):
        used.add((t,s)); data=prg[n*254:n*254+254]; p=off(t,s)
        out[p:p+2]=bytes(chain[n+1]) if n+1<len(chain) else bytes([0,len(data)+1])
        out[p+2:p+2+len(data)]=data
    p=off(18,1);out[p:p+2]=bytes([0,255]);out[p+2:p+5]=bytes([0x82,*chain[0]])
    out[p+5:p+21]=b'KAWARI-PAINT'.ljust(16,b'\xa0')
    out[p+30:p+32]=len(chain).to_bytes(2,'little')
    p=off(18,0);out[p:p+4]=bytes([18,1,0x41,0])
    for t in range(1,36):
        ss=[s for s in range(sectors[t]) if (t,s) not in used]; pos=p+4*t
        out[pos]=len(ss)
        for s in ss: out[pos+1+s//8]|=1<<(s%8)
    out[p+0x90:p+0xa0]=b'KAWARI PAINT'.ljust(16,b'\xa0')
    out[p+0xa0:p+0xab]=b'\xa0\xa0KP\xa02A\xa0\xa0\xa0\xa0'
    return out

def main():
    out=ROOT/'build';out.mkdir(exist_ok=True)
    import math
    abi_files=sorted((ROOT/'src').glob('*'))+[ROOT/'tools'/n for n in ('build.py','assemble.py','module_codec.py','pointer_assets.py','ui_assets.py','build_ui_data.py','chrome_codec.py')]
    abi=hashlib.sha256(b''.join(f.read_bytes() for f in abi_files if f.is_file())).digest()[:8]
    (out/'module-abi.inc').write_text('cold_abi: .byte '+','.join(map(str,abi))+'\n')
    (out/'palette-default.bin').write_bytes(bytes(v for color in PALETTE for v in (*[round(int(color[i:i+2],16)*63/255) for i in (1,3,5)],0)))
    (out/'palette-gamma.bin').write_bytes(bytes(round(255*(i/63)**0.45) for i in range(64)))
    (out/'palette-atan.bin').write_bytes(bytes(round(math.atan(i/64)*128/math.pi) for i in range(65)))
    (out/'zero40.bin').write_bytes(bytes(40))
    (out/'zero56.bin').write_bytes(bytes(56))
    (out/'zero256.bin').write_bytes(bytes(256))
    (out/'zero16.bin').write_bytes(bytes(16))
    from pointer_assets import build_pointer
    build_pointer(out)
    im=ui(); im.resize((960,600),Image.Resampling.NEAREST).save(out/'ui-preview.png')
    p=im.tobytes(); packed=bytes((p[n]<<4)|p[n+1] for n in range(0,len(p),2))
    (out/'ui.bin').write_bytes(packed)
    (out/'chrome.bin').write_bytes(chrome_stream(packed))
    (out/'blank.bin').write_bytes(bytes(32000))
    from ui_assets import font_bytes
    (out/'font3x5.bin').write_bytes(font_bytes(FONT))
    # Small mode labels share the same original font as the static chrome.
    labels=[]
    for word in ('MATTE','COLOR','TOO BIG','BUSY','JOB ERR','REPLACE'):
        label=Image.new('P',(40,5),11);ld=ImageDraw.Draw(label)
        for col,ch in enumerate(word):
            for n,b in enumerate(FONT[ch]):
                if b=='1':ld.point((col*4+n%3,n//3),fill=15)
        values=label.tobytes();labels.append(bytes((values[i]<<4)|values[i+1] for i in range(0,len(values),2)))
    (out/'brush-labels.bin').write_bytes(b''.join(labels))
    rows=[y*160 for y in range(200)]
    (out/'tables.inc').write_text('row_lo:\n.byte '+','.join(str(x&255) for x in rows)+'\nrow_hi:\n.byte '+','.join(str(x>>8) for x in rows)+'\n')
    import runpy
    runpy.run_path(str(ROOT/'tools/build_ui_data.py'))
    worker_origin,worker,worker_syms=assemble(ROOT/'src/worker.asm',ROOT)
    assert worker_origin==0x200 and worker_origin+len(worker)<=0x500
    (out/'worker.bin').write_bytes(worker)
    (out/'worker-symbols.json').write_text(json.dumps(worker_syms,indent=2)+'\n')
    zo,zoom_worker,zs=assemble(ROOT/'src/zoom-worker.asm',ROOT)
    assert zo==0x200 and zo+len(zoom_worker)<=0x500
    (out/'zoom-worker.bin').write_bytes(zoom_worker)
    (out/'zoom-worker-symbols.json').write_text(json.dumps(zs,indent=2)+'\n')
    def module_tables(check1=(0,)*9,check2=(0,)*9,project_size=0x3400,fatbits_size=0x3400,palette_size=0x3400,packed5=0,packed7=0):
        n=(out/'chrome.bin').stat().st_size
        compositor_boot=0x8400+((project_size+255)//256)*256
        ui_boot=compositor_boot+0x400
        fatbits_boot=ui_boot+0x400
        palette_boot=fatbits_boot+((packed5+255)//256)*256
        lengths=[0,n,0x400,project_size,0x400,fatbits_size,0x400,palette_size,0x400]
        boots=[0,0x7800,0x8000,0x8400,compositor_boot,fatbits_boot,ui_boot,0,0]
        text='module_packed_lo: .byte '+','.join(str(x&255) for x in [0,0,0,0,0,packed5,0,0,0])+'\nmodule_packed_hi: .byte '+','.join(str(x>>8) for x in [0,0,0,0,0,packed5,0,0,0])+'\n'
        text+='module_length_lo: .byte '+','.join(str(x&255) for x in lengths)+'\n'
        text+='module_length_hi: .byte '+','.join(str(x>>8) for x in lengths)+'\n'
        for k,v in [('compositor_boot',compositor_boot),('ui_boot',ui_boot),('fatbits_boot',fatbits_boot)]:text+=k+' = $'+format(v,'04x')+'\n'
        text+='module_source_hi: .byte 0,0,8,64,12,128,180,192,116\nmodule_dest_hi: .byte 0,200,203,128,203,128,203,128,203\n'
        text+='module_boot_lo: .byte '+','.join(str(x&255) for x in boots)+'\nmodule_boot_hi: .byte '+','.join(str(x>>8) for x in boots)+'\n'
        text+='module_checksum1: .byte '+','.join(map(str,check1))+'\nmodule_checksum2: .byte '+','.join(map(str,check2))+'\n'
        (out/'module-tables.inc').write_text(text)
    def rolling(raw):
        a=b=0
        for v in raw:a=(a+v)&255;b=(b+a)&255
        return a,b
    module_tables()
    origin, code, syms=assemble(ROOT/'src/paint.asm',ROOT)
    palette_module=bytes(1024)
    project_size=syms['project_module_end']-0x8000
    assert 0<project_size<=0x3400
    project_module=code[0x8000-origin:0x8000-origin+project_size]
    (out/'resident-equates.inc').write_text('\n'.join(k+' = $'+format(v,'04x') for k,v in syms.items())+'\n')
    co,compositor,cs=assemble(ROOT/'src/layer-compositor.asm',ROOT)
    assert co==0xcb00 and len(compositor)<=0x400
    compositor=compositor.ljust(0x400,b'\0')
    (out/'compositor-symbols.json').write_text(json.dumps(cs,indent=2)+'\n')
    uo,ui_module,us=assemble(ROOT/'src/ui-module.asm',ROOT)
    assert uo==0xcb00 and len(ui_module)<=0x400
    ui_module=ui_module.ljust(0x400,b'\0')
    fo,fatbits,fs=assemble(ROOT/'src/fatbits.asm',ROOT)
    assert fo==0x8000 and len(fatbits)<=0x3400
    (out/'ui-module.bin').write_bytes(ui_module)
    (out/'fatbits-module.bin').write_bytes(fatbits)
    (out/'ui-module-symbols.json').write_text(json.dumps(us,indent=2)+'\n')
    (out/'fatbits-symbols.json').write_text(json.dumps(fs,indent=2)+'\n')
    po,palette_module,ps=assemble(ROOT/'src/palette-convert.asm',ROOT)
    assert po==0xcb00 and len(palette_module)<=0x400
    palette_module=palette_module.ljust(0x400,b'\0')
    pe,palette_editor,pes=assemble(ROOT/'src/palette-editor.asm',ROOT)
    assert pe==0x8000 and len(palette_editor)<=0x2000
    from module_codec import encode as pack_module
    packed5=pack_module(fatbits);packed7=pack_module(palette_editor)
    (out/'palette-editor.bin').write_bytes(palette_editor)
    bo,brush_module,bs=assemble(ROOT/'src/brush-overlay.asm',ROOT)
    assert bo==0xcb00 and len(brush_module)<=0x400, len(brush_module)
    brush_module=brush_module.ljust(0x400,b'\0')
    (out/'brush-module.bin').write_bytes(brush_module)
    checks=[(0,0),rolling((out/'chrome.bin').read_bytes()),rolling(palette_module),rolling(project_module),rolling(compositor),rolling(fatbits),rolling(ui_module),rolling(palette_editor),rolling(brush_module)]
    module_tables(tuple(x[0] for x in checks),tuple(x[1] for x in checks),project_size,len(fatbits),len(palette_editor),len(packed5),len(packed7))
    origin, code, syms=assemble(ROOT/'src/paint.asm',ROOT)
    assert project_module==code[0x8000-origin:0x8000-origin+project_size]
    (out/'project-module.bin').write_bytes(project_module)
    (out/'palette-module.bin').write_bytes(palette_module)
    assert syms['palette_module_end']<=0xcf00
    assert (out/'chrome.bin').stat().st_size<=0x700
    low_image=code[:0x700-origin]; origin=0x801; code=code[origin-0x200:]
    assert syms['reu_data_end']<=0xf000
    assert syms['ff_extra_end']<=0xfffa, 'Requester payload overlaps native vectors'
    assert syms['prefs_end']<=0x6c0, 'Requesters overlap pointer masks'
    assert syms['main_code_end']<=0x4000, 'Main code exceeds RAM'
    assert syms['extension_end']<=0xc800, 'Worker driver overlaps disk workspace'
    extension=code[0xc100-origin:0xc800-origin]
    extension+=bytes(0x700-len(extension))
    assert syms['geometry_end']<=0xe000, 'Geometry exceeds banked RAM'
    assert syms['geometry_host_end']<=0xf800, 'Geometry host exceeds resident RAM'
    assert syms['ui_events_end']<=0xc000, 'Toolbox events exceed reserved RAM'
    assert syms['ui_actions_end']<=0xc800 and syms['extension_end']<=0xc700
    assert syms['ui_render_end']<=0xf800, 'Toolbox renderer overlaps scratch'
    assert syms['ui_extra_end']<=0xfd00 and syms['creative_resident_end']==0xff00 and syms['path_math_end']<=0xff00
    resident=code[0xf000-origin:0xf800-origin]
    creative=code[0xf800-origin:0xff00-origin]
    compact=code[:0x4000-origin]+extension+code[0xd000-origin:0xe000-origin]+resident+code[0xbd00-origin:0xc000-origin]+creative+low_image+code[0xcf00-origin:0xd000-origin]+code[0xff00-origin:0x10000-origin].ljust(256,b'\0')
    compact+=code[0xe800-origin:0xf000-origin]
    compact+=(out/'chrome.bin').read_bytes().ljust(0x800,b'\0')+palette_module+project_module.ljust(((project_size+255)//256)*256,b'\0')+compositor+ui_module+packed5.ljust(((len(packed5)+255)//256)*256,b'\0')
    assert syms['ui_boot']>=0x8000+len(fatbits), 'Packed decode overlaps an uncached image'
    assert syms['fatbits_boot']>=0x8000+len(fatbits), 'Packed decode overlaps its input'
    assert origin+len(compact)<=0xc800, 'Bootstrap overlaps live workspace'
    prg=origin.to_bytes(2,'little')+compact
    (out/'kawari-paint.prg').write_bytes(prg)
    from binascii import crc_hqx
    from disk_image import make_disk
    files=[('KAWARI-PAINT',0x82,prg)]
    for ident,raw in ((7,palette_editor),(8,brush_module)):
        a,b=rolling(raw)
        header=b'KPM1'+bytes((1,ident,0,0x80 if ident==7 else 0xcb))+len(raw).to_bytes(2,'little')+bytes((a,b))+abi+bytes(4)
        body=header+raw
        image=body+crc_hqx(body,0xffff).to_bytes(2,'little')
        filename=f'KPM{ident}.KPM'
        (out/filename).write_bytes(image)
        files.append((filename,0x81,image))
    (out/'kawari-paint.d64').write_bytes(make_disk(files))
    syms.update({k:v for m in (us,fs,ps,pes,bs) for k,v in m.items() if k.startswith(('um_','fb_','pal_','pc_','pe_','bt_'))})
    (out/'symbols.json').write_text(json.dumps(syms,indent=2)+'\n')
    manifest={'version':'0.16.0','load':origin,'entry':syms['entry'],'end':origin+len(compact),
              'bytes':len(prg),'minimum_reu_kb':512,'reu_arena_kb':448,'module_window':['CB00-CEFF','8000-B3FF'],'module_images':{'chrome_load':0x7800,'palette_load':0x8000,'palette_bytes':0x400,'project_load':0x8400,'project_bytes':project_size,'compositor_load':syms['compositor_boot'],'compositor_bytes':0x400,'ui_load':syms['ui_boot'],'ui_bytes':0x400,'fatbits_load':syms['fatbits_boot'],'fatbits_bytes':len(fatbits),'fatbits_packed_bytes':len(packed5),'palette_editor_bytes':len(palette_editor),'palette_editor_disk_loaded':True,'brush_bytes':len(brush_module),'brush_disk_loaded':True},'document_end':0xbd00,'extension_load':0x4000,'extension_run':0xc100,'extension_bytes':0x700,'geometry_load':0x4700,'geometry_run':0xd000,'geometry_bytes':0x1000,'geometry_host_load':0x5700,'geometry_host_run':0xf000,'geometry_host_bytes':0x800,'ui_events_load':0x5f00,'ui_events_run':0xbd00,'ui_events_bytes':0x300,'creative_load':0x6200,'creative_run':0xf800,'creative_bytes':0x700,'services_load':0x7000,'services_run':0xe800,'services_bytes':0x800,'brush_cache_format':'packed-32-byte-rows','extra_load':0x6900,'extra_bytes':0x700,'extra_runs':['0200-02df','0334-06bf','cf00-cfff','ff00-fff9'],'sha256':hashlib.sha256(prg).hexdigest(),
              'disk_modules':{'7':{'filename':'KPM7.KPM','cache_start':0xc000,'cache_limit':0xe000,'bytes':len(palette_editor)},'8':{'filename':'KPM8.KPM','cache_start':0x7400,'cache_limit':0x7800,'bytes':len(brush_module)}},'module_abi':abi.hex(),'spare_brush_reu':['E000-E7FF','E800-E8FF'],'brush_palette_reu':'E900-E92F','target':'C64 / VIC-II Kawari 1.20 / required 512KB-16MB REU'}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))

if __name__=='__main__':main()
