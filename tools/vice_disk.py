"""Execute native KERNAL disk save/load in Kawari VICE against D64 media."""
from pathlib import Path
import argparse
from brush_cache import pack,unpack
import hashlib
import json
import subprocess
from native_format import encode,decode
from disk_image import make_disk,extract

ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'
EXTRA_ARGS=[]
RUN_TIMEOUT=300
VICE='/root/kawari-christmas-test/vice/src/x64sc';DATA='/root/kawari-christmas-test/vice/data'
S=json.loads((B/'symbols.json').read_text())
PIXELS=bytes(((i*13)^(i>>5)^(i>>9))&255 for i in range(32000))
PALETTE=bytes(c for i in range(16) for c in ((12,23,34) if i==0 else (61,7,2) if i==1 else (i*7%64,(i*13+3)%64,(i*23+11)%64)))
ALT=bytes(c for i in range(16) for c in ((44,1,13) if i==0 else (2,55,30) if i==1 else (63-i*3,63-i*2,63-i)))

class Run:
    def __init__(self,name,standard='pal',true_drive=False,reu=512,files=None,full=False,warm=True):
        self.out=B/name;self.out.mkdir(exist_ok=True);self.standard=standard;self.true_drive=true_drive;self.reu=reu
        for p in self.out.glob('*.bin'):p.unlink()
        self.disk=self.out/'artwork.d64'
        self.disk.write_bytes(make_disk([('KAWARI-PAINT',0x82,(B/'kawari-paint.prg').read_bytes()),*(([(f'KPM{i}.KPM',0x81,(B/f'KPM{i}.KPM').read_bytes()) for i in (7,8)]) if warm else []),*(files or [])],full=full))
        self.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810']
        if warm:
            from vice_modules import warm_cache
            warm_cache(self)
    def write(self,label,values):
        self.commands.append(f'> ${S[label]:04x} '+' '.join(f'{v:02x}' for v in values))
    def call(self,label):
        target=S['ready']-1
        self.commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${S[label]:04x}']
    def name(self,value):self.write('name_length',[len(value)]);self.write('name_buffer',value.encode())
    def dump(self,file,start=0x4000,end=0xbcff):self.commands.append(f'bsave "{self.out/file}" 0 ${start:04x} ${end:04x}')
    def status(self,file):self.dump(file,S['disk_result'],S['disk_serial_status'])
    def seed(self,pixels=PIXELS,palette=PALETTE,foreground=5,background=9):
        path=self.out/f'seed-{hashlib.sha256(pixels).hexdigest()[:8]}.bin';path.write_bytes(pixels)
        self.commands.append(f'bload "{path}" 0 $4000')
        self.commands.append('> $c810 '+' '.join(f'{c:02x}' for c in palette))
        self.call('apply_file_palette');self.write('foreground',[foreground]);self.write('background',[background])
    def run(self):
        self.commands.append('quit');mon=self.out/'run.mon';mon.write_text('\n'.join(self.commands)+'\n')
        cmd=[VICE,'-default','-'+self.standard,'-warp','+sound','-directory',DATA,
             '-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','1200000000',
             '-8',str(self.disk),'-drive8truedrive' if self.true_drive else '+drive8truedrive']
        if self.true_drive:cmd+=['+virtualdev8','-drive8type','1541']
        else:cmd+=['-virtualdev8']
        cmd+=['+virtualdev9','+iecdevice9','+drive9truedrive','-drive9type','0']
        cmd+=['-reu','-reusize',str(self.reu)] if self.reu else ['+reu']
        cmd+=EXTRA_ARGS
        with (self.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=RUN_TIMEOUT)
        assert p.returncode==0,(p.returncode,(self.out/'vice.log').read_text()[-1800:])
        return extract(self.disk.read_bytes())
    def check_status(self,file,result=0,dos=None):
        data=(self.out/file).read_bytes();assert data[0]==result,(file,list(data))
        if dos is not None:assert data[1]==dos,(file,list(data))

def roundtrip(standard,true_drive,reu):
    r=Run(f'disk-{standard}-'+('1541' if true_drive else 'virtual'),standard,true_drive,reu)
    def capture_geometry(prefix):
        r.dump('geometry-host-'+prefix+'.bin',0xf000,0xf7ff)
        r.dump('path-math-'+prefix+'.bin',0xfe00,0xfeff)
        from assemble import assemble
        hook=r.out/('geometry-'+prefix+'.asm')
        hook.write_text('.org $ff00\nLDA #$34\nSTA $01\nLDX #0\ncopy:\n'+
            ''.join(f'LDA ${0xd000+i*256:04x},X\nSTA ${0x4000+i*256:04x},X\n' for i in range(16))+
            'INX\nBNE copy\nLDA #$35\nSTA $01\nRTS\n')
        _,raw,_=assemble(hook,r.out)
        r.commands += ['> $ff00 '+raw.hex(' ')]
        target=S['ready']-1
        r.commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd','g $ff00']
        r.dump('geometry-'+prefix+'.bin',0x4000,0x4fff)
    r.seed()
    r.dump('pointer-before.bin',0x06c0,0x07bf)
    # Brush cache lives under KERNAL ROM; disk I/O must preserve the RAM there.
    cache=bytes(pack([[(x*7+y)&15 for x in range(5)] for y in range(3)]))
    cache_file=r.out/'cache-seed.bin';cache_file.write_bytes(cache)
    r.commands.append(f'bload "{cache_file}" 0 $e000')
    # A worker transform deliberately uses the native-header workspace for
    # transactional staging. Saving afterward must capture a fresh live RGB
    # header, while disk I/O must preserve the relocated worker driver.
    for key,value in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_key',0),('brush_valid',1),('tool',1)]:r.write(key,[value])
    r.call('sync_brush');r.call('flip_brush_x');r.call('worker_wait')
    expected_cache=pack([row[::-1] for row in unpack(cache,5,3)],initial=cache)
    r.write('pointer_x',[20,0]);r.write('pointer_y',[30]);r.write('buttons',[1]);r.call('flood_fill');r.call('undo')
    capture_geometry('before');r.seed()
    r.name('ROUND1');r.call('save_file');r.status('save-status.bin');r.dump('after-save.bin')
    r.seed(bytes([0x77])*32000,ALT,2,4)
    r.name('ROUND1');r.call('load_file');r.status('load-status.bin');r.dump('after-load.bin')
    r.call('build_file_header');r.dump('after-palette.bin',0xc800,0xc83f)
    r.name('ROUND2');r.call('save_file');r.status('save2-status.bin')
    # Existing files are protected; attempting another save must report DOS 63.
    r.seed(bytes([0xaa])*32000,ALT,2,4);r.name('ROUND1');r.call('save_file');r.status('exists-status.bin')
    r.dump('cache-after.bin',0xe000,0xe7ff)
    r.dump('driver-after.bin',0xc100,0xc7ff)
    capture_geometry('after')
    r.dump('pointer-after.bin',0x06c0,0x07bf)
    r.dump('pointer-source-after.bin',0xfd00,0xfdff)
    files=r.run()
    assert (r.out/'pointer-after.bin').read_bytes()==(B/'pointer.bin').read_bytes(),'File dialog corrupted pointer masks'
    assert (r.out/'pointer-source-after.bin').read_bytes()==(B/'pointer.bin').read_bytes(),'File I/O corrupted permanent pointer source'
    assert (r.out/'cache-after.bin').read_bytes()==expected_cache,'Worker/disk I/O changed brush cache unexpectedly'
    driver=(r.out/'driver-after.bin').read_bytes();expected_driver=(B/'kawari-paint.prg').read_bytes()[2+0x4000-0x801:2+0x4700-0x801]
    a=S['pal_rgb_shadow']-0xc100
    assert driver[:a]+driver[a+64:]==expected_driver[:a]+expected_driver[a+64:],'Disk I/O changed relocated worker driver'
    assert bytes(driver[a+4*i+c] for i in range(16) for c in range(3))==ALT,'Working RGB palette diverged from the live session'
    assert (r.out/'path-math-after.bin').read_bytes()==(r.out/'path-math-before.bin').read_bytes(),'Disk I/O changed path intersection code'
    prg=(B/'kawari-paint.prg').read_bytes()
    assert (r.out/'geometry-after.bin').read_bytes()==(r.out/'geometry-before.bin').read_bytes(),'Disk I/O changed banked geometry'
    assert (r.out/'geometry-host-after.bin').read_bytes()==(r.out/'geometry-host-before.bin').read_bytes(),'Disk I/O changed geometry callbacks'
    for file in ('save-status.bin','load-status.bin','save2-status.bin'):r.check_status(file)
    r.check_status('exists-status.bin',3,63)
    assert (r.out/'after-save.bin').read_bytes()==PIXELS
    assert (r.out/'after-load.bin').read_bytes()==PIXELS
    header=(r.out/'after-palette.bin').read_bytes();assert header[12:14]==bytes([5,9]) and header[16:64]==PALETTE
    expected=encode(PIXELS,PALETTE,5,9)
    for name in ('ROUND1.KWP','ROUND2.KWP'):
        assert files[name]['type']==0x81 and files[name]['data']==expected,name
        assert decode(files[name]['data'])['pixels']==PIXELS
    return {'name':r.out.name,'standard':standard,'true_drive_1541':true_drive,'reu_kb':reu,'passed':True,
            'checks':['native save/load/save byte-for-byte','live RGB and ink restoration','existing-file protection DOS 63','three-color pointer masks restored after text dialogs']}

def failures(standard,reu):
    valid=encode(PIXELS,PALETTE,5,9)
    crc=bytearray(valid);crc[100]^=1
    header=bytearray(valid[:64]);header[0]=0
    palette=bytearray(valid[:64]);palette[16]=64
    fixtures=[('BADCRC.KWP',0x81,bytes(crc)),('SHORT.KWP',0x81,valid[:-20]),
              ('BADHEAD.KWP',0x81,bytes(header)),('EXTRA.KWP',0x81,valid+b'X'),('BADPAL.KWP',0x81,bytes(palette))]
    r=Run(f'disk-errors-{standard}',standard,False,reu,fixtures)
    r.seed();r.call('snapshot')
    cases=[('BADCRC',6,None),('SHORT',5,None),('BADHEAD',4,None),('EXTRA',7,None),('BADPAL',4,None),('MISSING',3,62),('@0:BAD',8,None)]
    for name,code,dos in cases:
        tag=name.replace('@0:','unsafe-')
        r.name(name);r.call('load_file');r.status(tag+'-status.bin');r.dump(tag+'-document.bin')
        r.call('build_file_header');r.dump(tag+'-palette.bin',0xc800,0xc83f)
    r.write('disk_device',[9]);r.name('ABSENT');r.call('save_file');r.status('absent-status.bin');r.dump('absent-document.bin')
    r.seed(bytes([0x77])*32000,PALETTE,5,9);r.call('undo');r.dump('preserved-undo.bin')
    r.write('disk_device',[8]);r.name('RECOVER');r.call('save_file');r.status('recover-status.bin')
    files=r.run()
    for name,code,dos in cases:
        tag=name.replace('@0:','unsafe-');r.check_status(tag+'-status.bin',code,dos)
        assert (r.out/(tag+'-document.bin')).read_bytes()==PIXELS
        h=(r.out/(tag+'-palette.bin')).read_bytes();assert h[12:14]==bytes([5,9]) and h[16:64]==PALETTE
    r.check_status('absent-status.bin',2);assert (r.out/'absent-document.bin').read_bytes()==PIXELS
    assert (r.out/'preserved-undo.bin').read_bytes()==PIXELS
    r.check_status('recover-status.bin');assert files['RECOVER.KWP']['data']==valid
    return {'name':r.out.name,'passed':True,'checks':['CRC, truncation, header, trailing data and RGB-range rejection',
            'missing file DOS 62','unsafe filename rejected','absent device and successful recovery','artwork/RGB and undo preserved on every rejected load']}

def full_disk():
    r=Run('disk-full',full=True,reu=16384);r.seed();r.name('TOOFULL');r.call('save_file');r.status('status.bin');r.dump('document.bin')
    r.call('build_file_header');r.dump('palette.bin',0xc800,0xc83f);r.run();r.check_status('status.bin',3,67)
    assert (r.out/'document.bin').read_bytes()==PIXELS and (r.out/'palette.bin').read_bytes()[16:]==PALETTE
    # DOS reports 67 when it cannot allocate a data sector; 72 when the
    # directory has no free slot. VICE follows the real-drive distinction.
    directory=[(f'F{i:03}',0x81,b'X') for i in range(143)]
    d=Run('disk-directory-full',files=directory,reu=16384);d.seed();d.name('TOOFULL');d.call('save_file');d.status('status.bin');d.dump('document.bin')
    d.run();d.check_status('status.bin',3,72);assert (d.out/'document.bin').read_bytes()==PIXELS
    return {'name':r.out.name,'passed':True,'checks':['data-sector exhaustion DOS 67','directory exhaustion DOS 72','memory artwork/palette unchanged']}

def interactive():
    r=Run('disk-dialog',reu=512);r.seed()
    # Enter the real save dialog with a live floating brush on screen.
    for label,value in [('tool',1),('brush_mode',2),('brush_valid',1),('brush_width',2),('brush_height',2),('brush_stride',1),('brush_key',0)]:r.write(label,[value])
    r.commands += ['> $e000 00 04','> $e040 07 00']
    r.call('sync_brush');r.call('upload');r.write('pointer_x',[100,0]);r.write('pointer_y',[70]);r.call('brush_preview_show')
    # STOP/Return events enter the actual KERNAL-backed filename UI. The
    # monitor only supplies its keyboard buffer, not a bypass of the dialog.
    r.commands += [f'break ${S["dialog_ready"]:04x}',f'break ${S["dialog_ack"]:04x}']
    r.call('disk_save')
    r.commands += ['ignore 2 100','x']
    for device in (9,10,11,8):
        r.commands += ['> $0277 88','> $c6 01','ignore 2 50','x']
        r.dump(f'device-{device}.bin',S['disk_device'],S['disk_device'])
    r.commands += [f'screenshot "{r.out}/save-dialog.png" 2','disable 2','keybuf "UIROUND\\n"','x',
                   'ignore 3 100','x',f'screenshot "{r.out}/save-result.png" 2','disable 3','keybuf "\\n"','x']
    r.status('save-status.bin');r.seed(bytes([0x77])*32000,ALT,2,4)
    r.commands += ['enable 2','enable 3'];r.call('disk_load')
    r.commands += ['disable 2','keybuf "\\n"','x','disable 3','keybuf "\\n"','x']
    r.status('load-status.bin');r.dump('document.bin');r.call('build_file_header');r.dump('palette.bin',0xc800,0xc83f)
    r.commands += ['enable 2'];r.call('disk_load')
    r.commands += ['disable 2','> $0277 1b','> $c6 01','x'];r.status('cancel-status.bin');r.dump('cancel-document.bin')
    r.call('build_file_header');r.dump('cancel-palette.bin',0xc800,0xc83f)
    r.dump('preserved-brush-mode.bin',S['brush_mode'],S['brush_mode'])
    files=r.run();r.check_status('save-status.bin');r.check_status('load-status.bin');r.check_status('cancel-status.bin',1)
    for device in (9,10,11,8):assert (r.out/f'device-{device}.bin').read_bytes()==bytes([device])
    assert files['UIROUND.KWP']['data']==encode(PIXELS,PALETTE,5,9)
    assert (r.out/'document.bin').read_bytes()==PIXELS and (r.out/'cancel-document.bin').read_bytes()==PIXELS
    assert (r.out/'palette.bin').read_bytes()[16:]==PALETTE
    assert (r.out/'cancel-palette.bin').read_bytes()[16:]==PALETTE
    assert (r.out/'preserved-brush-mode.bin').read_bytes()==bytes([2])
    return {'name':r.out.name,'passed':True,'checks':['interactive filename edit and Enter','F7 cycles drives 8-11','default-name load','floating brush excluded from saved artwork','cancel preserves artwork and live palette']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--quick',action='store_true');p.add_argument('--true-only',action='store_true');p.add_argument('--errors-only',action='store_true');p.add_argument('--dialog-only',action='store_true');args=p.parse_args()
    results=[]
    report_name='disk-results-dialog.json' if args.dialog_only else 'disk-results-quick.json' if args.quick else 'disk-results-true.json' if args.true_only else 'disk-results-errors.json' if args.errors_only else 'disk-results.json'
    report_path=B/report_name
    if report_path.exists():report_path.unlink()
    if args.dialog_only:results.append(interactive());print('PASS filename dialogs',flush=True)
    elif not args.true_only and not args.errors_only:results.append(roundtrip('pal',False,512));print('PASS PAL native round trip',flush=True)
    if not args.quick and not args.errors_only and not args.dialog_only:results.append(roundtrip('ntsc',True,16384));print('PASS NTSC true-1541 round trip',flush=True)
    if args.errors_only or not args.quick and not args.true_only and not args.dialog_only:
        results.append(failures('pal',512));print('PASS PAL rejected loads/recovery',flush=True)
        results.append(failures('ntsc',16384));print('PASS NTSC rejected loads/recovery',flush=True)
        results.append(full_disk());print('PASS disk full',flush=True)
        results.append(interactive());print('PASS filename dialogs',flush=True)
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),
            'vice_commit':subprocess.run(['git','-C',str(Path(VICE).parent.parent),'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip(),
            'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'format_oracle_sha256':hashlib.sha256((ROOT/'tools/native_format.py').read_bytes()).hexdigest(),'runs':results}
    report_path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
