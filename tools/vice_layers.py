"""Actual Kawari VICE layered-project load/save/export and failure transactions."""
import hashlib,json
from pathlib import Path
import vice_disk as d
from project_format import *
from random import Random
from assemble import assemble
from disk_image import make_disk,extract
from brush_cache import pack as brush_pack
B=d.B;S=d.S

def hook(r,lines):
 p=r.out/'hook.asm';p.write_text('.org $ff00\n'+'\n'.join(lines)+'\nRTS\n')
 _,raw,_=assemble(p,r.out)
 r.commands.append('> $ff00 '+raw.hex(' '))
 t=S['ready']-1;r.commands.extend((f'> $01fe {t&255:02x} {t>>8:02x}','r sp=$fd','g $ff00'))
 # Restore permanent FF code after each helper.
 raw=(B/'kawari-paint.prg').read_bytes()[2+0x6f00-0x801:2+0x7000-0x801]
 r.commands.append('> $ff00 '+raw[:250].hex(' '))

def fixture():
 p=Project(visible=11,active=1,locked=4,order=bytes((2,0,3,1)),palette=bytes((i*13+7)%64 for i in range(48)),yuv=bytes((i*7+3)%64 for i in range(48)),yuv_present=True)
 for i in range(4):
  pixels=bytearray(PIXELS);mask=bytearray(MASK)
  for y in range(10+i*15,80+i*15):
   for x in range(5+i*40,120+i*40):
    if (x+y+i)%7:
     k=y*160+x//2;v=(x//9+y//7+i)%16;shift=0 if x&1 else 4
     pixels[k]|=v<<shift;mask[y*40+x//8]|=128>>(x%8)
  p.pixels[i]=bytes(pixels);p.masks[i]=bytes(mask)
 return p

def roundtrip(standard,kb,jiffy=False):
 p=fixture();raw=encode(p);bad=bytearray(raw);bad[len(bad)//2]^=64
 r=d.Run('layers-'+standard+'-'+str(kb)+('-jiffy' if jiffy else ''),standard,jiffy,kb,[('INPUT.KWP',0x81,raw),('BAD.KWP',0x81,bytes(bad))])
 cache=brush_pack([[1,2,0,3,4],[5,0,6,7,8],[9,10,11,12,13]])
 cachefile=r.out/'brush-seed.bin';cachefile.write_bytes(cache);r.commands.append(f'bload "{cachefile}" 0 $e000')
 for key,value in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_key',0)]:r.write(key,[value])
 r.call('sync_brush')
 r.name('INPUT');r.call('load_file');r.status('load.bin');r.dump('active.bin')
 r.dump('yuv-support.bin',S['pal_yuv_on'],S['pal_yuv_on'])
 dest=r.out/'projects.d64';dest.write_bytes(make_disk([]))
 r.commands.append(f'attach "{dest}" 8')
 r.name('SAVED');r.call('save_file');r.status('save.bin')
 r.name('FLAT');r.call('export_file_direct');r.status('export.bin')
 r.call('snapshot');r.commands.append(f'attach "{r.disk}" 8');r.name('BAD');r.call('load_file');r.status('bad.bin');r.dump('after-bad.bin')
 r.dump('cache-after-bad.bin',0xe000,0xe7ff);r.dump('undo-after-bad.bin',S['undo_count'],S['undo_count']+1)
 r.commands.append(f'attach "{dest}" 8');r.name('AFTERBAD');r.call('save_file');r.status('save-after-bad.bin')
 seed=r.out/'undo-change.bin';seed.write_bytes(bytes([0x77])*32000);r.commands.append(f'bload "{seed}" 0 $4000');r.call('undo');r.dump('undo-restored.bin')
 r.name('AFTERUNDO');r.call('save_file');r.status('save-after-undo.bin')
 r.write('ui_visible',[0]);r.call('upload');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/composite.png" 2')
 r.run();files=extract(dest.read_bytes())
 for f in ('load.bin','save.bin','export.bin','save-after-bad.bin','save-after-undo.bin'):r.check_status(f)
 assert (r.out/'active.bin').read_bytes()==p.pixels[p.active]
 assert (r.out/'after-bad.bin').read_bytes()==p.pixels[p.active]
 saved=decode(files['SAVED.KWP']['data']);after=decode(files['AFTERBAD.KWP']['data'])
 assert saved==after==decode(files['AFTERUNDO.KWP']['data']),'Failed load/export changed project or undo'
 assert (r.out/'cache-after-bad.bin').read_bytes()==cache
 assert int.from_bytes((r.out/'undo-after-bad.bin').read_bytes(),'little')==1
 assert (r.out/'undo-restored.bin').read_bytes()==p.pixels[p.active]
 if (r.out/'yuv-support.bin').read_bytes()==b'\x01':assert saved.yuv_present and saved.yuv==p.yuv
 assert saved.pixels==p.pixels and saved.masks==p.masks and saved.palette==p.palette
 assert (saved.active,saved.visible,saved.locked,saved.order,saved.names)==(p.active,p.visible,p.locked,p.order,p.names)
 flat=decode(files['FLAT.KWP']['data']);assert flat.pixels[0]==composite(p) and flat.palette==p.palette
 assert (r.out/'bad.bin').read_bytes()[0]!=0
 return dict(standard=standard,reu_kb=kb,passed=True,bytes=len(files['SAVED.KWP']['data']),checks=['Four-layer load/save round trip','Palette and metadata','Flattened KWP1 export','Failed-load transaction with brush and undo','Custom RGB/YUV screenshot'])

def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--jiffy',action='store_true');args=parser.parse_args()
 if args.jiffy:d.EXTRA_ARGS=['-kernal','/root/kawari-paint-test-roms/JiffyDOS_C64.bin','-dos1541','/root/kawari-paint-test-roms/JiffyDOS_C1541.bin']
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
 results=[]
 for standard,kb in [('pal',512),('ntsc',16384)]:
  result=roundtrip(standard,kb,args.jiffy);results.append(result);print('PASS',result,flush=True)
 report=dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=results)
 (B/('layers-jiffy-vice-results.json' if args.jiffy else 'layers-vice-results.json')).write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
