"""Actual Kawari VICE requester, live RGB/YUV, disk and preservation checks."""
import hashlib,json,subprocess
from PIL import Image
from vice_worker import Run,B,S,DOC
from vice_creative import ENH_VICE,ENH_DATA
from test_palette import expected
from project_format import decode
from disk_image import extract,make_disk

def suite(standard,reu):
    r=Run(standard,reu,'palette');r.seed([[2,0,3],[4,5,6]])
    disk=r.out/'palette.d64';disk.write_bytes(make_disk([(f'KPM{i}.KPM',0x81,(B/f'KPM{i}.KPM').read_bytes()) for i in (7,8)]))
    def dump_palette(name):
        # Hook size is bounded: use one component per transaction.
        for base,dest,n in ((0x40,0xc910,64),(0xa0,0xc950,48)):
            for start in range(0,n,8):
                code=['LDA #0','STA $d035','STA $d03a','LDA #$20','STA $d03f']
                for i in range(start,min(start+8,n)):code += [f'LDA #${base+i:02x}','STA $d039','LDA $d03b',f'STA ${dest+i:04x}']
                code+=['LDA #0','STA $d03f'];r.hook(code)
        r.dump(name,0xc910,0xc97f)
    def window(name):
        r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out/(name+".png")}" 2')
        if name in ('editor-open','editor-edited'):
            for offset in range(0,32000,8192):
                n=min(8192,32000-offset)
                for k,val in [('rk_cpu',0x4000),('rk_object_offset',offset),('rk_length',n)]:r.write(k,list(val.to_bytes(2,'little')))
                r.hook(['LDA #2','LDX #$91',f'JSR ${S["reu_object_dma"]:04x}'])
                r.dump(name+'-layer-'+str(offset)+'.bin',0x4000,0x4000+n-1)
        else:r.dump(name+'-doc.bin',0x4000,0xbcff)
    r.dump('brush-before.bin',0xe000,0xe7ff)
    dump_palette('original-palette.bin')
    r.commands.append(f'break ${S["pal_loop"]:04x}')
    r.call('ui_open_color');r.dump('black-level.bin',S['pal_black'],S['pal_black']);window('editor-open')
    for ch,value in enumerate((63,31,0)):
        r.write('pal_slot',[3]);r.write('pointer_x',[96+2*value,0]);r.commands+= [f'r x=${ch:02x}'];r.call('pal_slider')
    dump_palette('edited-palette.bin');window('editor-edited')
    r.call('pal_cancel_key');dump_palette('cancel-palette.bin');window('editor-cancel')
    r.call('ui_open_color');r.write('pal_slot',[3]);r.write('pointer_x',[222,0]);r.commands+=['r x=$00'];r.call('pal_slider');r.call('pal_accept_key')
    dump_palette('accepted-palette.bin');window('editor-accepted')
    r.commands.append('disable 2')
    r.write('name_buffer',b'PALETTE');r.write('name_length',[7]);r.call('save_file');r.dump('save-status.bin',S['disk_result'],S['disk_serial_status'])
    r.commands.append('enable 2')
    r.call('ui_open_color');r.write('pal_slot',[3]);r.write('pointer_x',[96,0]);r.commands+=['r x=$00'];r.call('pal_slider');r.call('pal_accept_key')
    r.commands.append('disable 2')
    r.write('name_buffer',b'PALETTE');r.write('name_length',[7]);r.call('load_file');r.dump('load-status.bin',S['disk_result'],S['disk_serial_status'])
    dump_palette('loaded-palette.bin');r.dump('brush-after.bin',0xe000,0xe7ff);r.dump('final-doc.bin',0x4000,0xbcff)
    r.commands.append('quit');mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
    cmd=[ENH_VICE,'-default','-'+standard,'-warp','+sound','-directory',ENH_DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','1200000000','-8',str(disk),'+drive8truedrive','-virtualdev8']+(['-reu','-reusize',str(reu)] if reu else ['+reu'])
    with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
    assert p.returncode==0,(r.out,p.returncode)
    read=lambda name:(r.out/name).read_bytes()
    original=read('original-palette.bin');edited=read('edited-palette.bin');accepted=read('accepted-palette.bin');loaded=read('loaded-palette.bin')
    assert read('cancel-palette.bin')==original,'Cancel changed RGB/YUV'
    assert edited[12:15]==bytes([63,31,0]),edited[12:15]
    assert tuple(edited[64+offset+3] for offset in (0,16,32))==expected((63,31,0),read('black-level.bin')[0])
    assert accepted[12]==63 and accepted[:64]==loaded[:64],'Disk palette round trip'
    assert tuple(loaded[64+offset+3] for offset in (0,16,32))==expected(tuple(loaded[12:15]),read('black-level.bin')[0])
    assert read('save-status.bin')[0]==0 and read('load-status.bin')[0]==0
    assert read('brush-before.bin')==read('brush-after.bin')
    assert read('final-doc.bin')==DOC
    for name in ('editor-open','editor-edited','editor-cancel','editor-accepted'):
        raw=b''.join(read(name+'-layer-'+str(offset)+'.bin') for offset in range(0,32000,8192)) if name in ('editor-open','editor-edited') else read(name+'-doc.bin')
        assert raw==DOC;Image.open(r.out/(name+'.png')).verify()
    native=decode(extract(disk.read_bytes())['PALETTE.KWP']['data'])
    assert native.pixels[0]==DOC
    return {'standard':standard,'reu_kb':reu,'passed':True,'screenshots':4,'checks':'Live requester, RGB/YUV conversion, exact Cancel, accept, native disk RGB/YUV round trip and intact artwork/custom brush'}

def main():
    runs=[suite(s,k) for s in ('pal','ntsc') for k in (512,16384)]
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'runs':runs}
    (B/'palette-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
