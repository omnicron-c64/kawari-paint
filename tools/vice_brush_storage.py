"""Real disk cold modules, KBR transactions and brush preservation in VICE."""
from pathlib import Path
import json,hashlib
from binascii import crc_hqx
import vice_disk as d
import vice_layers as v
from vice_creative import ENH_VICE,ENH_DATA
from brush_cache import pack,unpack
from brush_format import encode,decode
from project_format import encode as project_encode,decode as project_decode
from disk_image import make_disk,extract
B=d.B;S=d.S
ROWS=[[2,0,3,4,5],[6,7,8,9,10],[11,12,13,14,15]]
PAL=bytes((i*11+7)%64 for i in range(48))
def action(r,n):v.hook(r,[f'LDA #{n}',f'JSR ${S["project_open"]:04x}'])
def suite(standard,kb,jiffy=False):
 p=v.fixture();good=encode(ROWS,0,1,PAL);bad=bytearray(good);bad[-1]^=1
 mods=[(f'KPM{i}.KPM',0x81,(B/f'KPM{i}.KPM').read_bytes()) for i in (7,8)]
 r=d.Run(f'brush-storage-{standard}-{kb}'+('-jiffy' if jiffy else ''),standard,jiffy,kb,mods+[('INPUT.KWP',0x81,project_encode(p)),('INPUT.KBR',0x81,good),('CRC.KBR',0x81,bytes(bad)),('SHORT.KBR',0x81,good[:-3]),('TRAIL.KBR',0x81,good+b'X')],warm=False)
 r.name('INPUT');r.call('load_file');r.status('project-load.bin');r.call('snapshot');r.dump('cold-before.bin',S['cold_cached'],S['cold_cached']+1)
 # Real cold fetch: two disk modules, exact payload checks, artwork preserved.
 r.call('preload_tools');r.dump('cold-after.bin',S['cold_cached'],S['cold_cached']+1);r.status('preload.bin');r.dump('preload-doc.bin');r.dump('preload-undo.bin',S['undo_count'],S['undo_count']+1)
 r.name('INPUT');action(r,13);r.status('brush-load.bin');r.dump('loaded-cache.bin',0xe000,0xe7ff);r.dump('loaded-handle.bin',S['brush_handle'],S['brush_handle']);r.dump('loaded-undo.bin',S['undo_count'],S['undo_count']+1)
 # Cached modules continue to work with only artwork media inserted.
 dest=r.out/'brushes.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('SAVED');action(r,12);r.status('brush-save.bin')
 r.call('brush_store_spare');r.write('brush_handle',[4]);r.write('brush_key',[7]);r.call('sync_brush');r.call('brush_restore_spare');r.dump('spare-cache.bin',0xe000,0xe7ff);r.dump('spare-handle.bin',S['brush_handle'],S['brush_handle'])
 r.commands.append(f'attach "{r.disk}" 8')
 for name in ('CRC','SHORT','TRAIL','MISSING'):
  r.name(name);action(r,13);r.status(name+'-status.bin');r.dump(name+'-cache.bin',0xe000,0xe7ff)
 r.dump('end-undo.bin',S['undo_count'],S['undo_count']+1);r.dump('end-cold.bin',S['cold_cached'],S['cold_cached']+1)
 r.commands.append(f'attach "{dest}" 8');r.name('AFTER');r.call('save_file');r.status('project-save.bin')
 # Exercise the actual menu requester and cancel rather than only direct I/O.
 r.commands.append(f'break ${S["dialog_ready"]:04x}');r.call('brush_file_save');r.dump('brush-requester.bin',0x0400,0x07e7);r.commands.append('disable 2');r.call('prompt_cancel');r.call('dialog_finish');r.dump('cancel-cache.bin',0xe000,0xe7ff);r.dump('cancel-undo.bin',S['undo_count'],S['undo_count']+1);r.run()
 for name in ('project-load','preload','brush-load','brush-save','project-save'):r.check_status(name+'.bin')
 assert (r.out/'cold-before.bin').read_bytes()==b'\0\0' and (r.out/'cold-after.bin').read_bytes()==b'\1\1'
 assert (r.out/'preload-doc.bin').read_bytes()==p.pixels[p.active]
 assert bytes((46,11,2,18)) in (r.out/'brush-requester.bin').read_bytes(),'Requester extension'
 loaded=(r.out/'loaded-cache.bin').read_bytes();assert unpack(loaded,5,3)==ROWS and (r.out/'loaded-handle.bin').read_bytes()==b'\1'
 assert (r.out/'cancel-cache.bin').read_bytes()==loaded and (r.out/'cancel-undo.bin').read_bytes()==b'\1\0'
 assert (r.out/'spare-cache.bin').read_bytes()==loaded and (r.out/'spare-handle.bin').read_bytes()==b'\1'
 for name in ('CRC','SHORT','TRAIL','MISSING'):
  assert (r.out/(name+'-status.bin')).read_bytes()[0]!=0,name
  assert (r.out/(name+'-cache.bin')).read_bytes()==loaded,name
 for name in ('preload-undo','loaded-undo','end-undo'):assert int.from_bytes((r.out/(name+'.bin')).read_bytes(),'little')==1
 files=extract(dest.read_bytes());assert decode(files['SAVED.KBR']['data'])==dict(rows=ROWS,key=0,handle=1,palette=PAL)
 actual=project_decode(files['AFTER.KWP']['data']);assert actual.pixels==p.pixels and actual.masks==p.masks and actual.palette==p.palette and actual.yuv==p.yuv
 return dict(standard=standard,reu_kb=kb,jiffy=jiffy,passed=True,checks=['real cold load','cached after disk swap','KBR roundtrip with RGB provenance','spare metadata/cache restore','CRC/truncation/trailing/missing rejection','four layers palette and undo preserved'])
def faults():
 mods=[(f'KPM{i}.KPM',0x81,(B/f'KPM{i}.KPM').read_bytes()) for i in (7,8)]
 r=d.Run('brush-module-faults','pal',False,512,warm=False);r.seed();r.call('upload');r.call('snapshot')
 r.call('preload_tools');r.dump('missing-flags.bin',S['cold_cached'],S['cold_cached']+1);r.dump('missing-doc.bin');r.dump('missing-undo.bin',S['undo_count'],S['undo_count']+1)
 original=(B/'KPM8.KPM').read_bytes()
 for name,mutate in [('abi',lambda b:b.__setitem__(12,b[12]^1)),('target',lambda b:b.__setitem__(7,0x80)),('payload',lambda b:b.__setitem__(50,b[50]^1)),('length',lambda b:b.__setitem__(9,5))]:
  bad=bytearray(original);mutate(bad);bad[-2:]=crc_hqx(bad[:-2],0xffff).to_bytes(2,'little')
  disk=r.out/(name+'.d64');disk.write_bytes(make_disk([('KPM8.KPM',0x81,bytes(bad))]));r.commands.append(f'attach "{disk}" 8');v.hook(r,['LDA #8',f'JSR ${S["cold_ensure"]:04x}']);r.dump(name+'-flags.bin',S['cold_cached'],S['cold_cached']+1);r.status(name+'-status.bin')
 disk=r.out/'good.d64';disk.write_bytes(make_disk(mods));r.commands.append(f'attach "{disk}" 8');r.call('preload_tools');r.dump('retry-flags.bin',S['cold_cached'],S['cold_cached']+1);r.dump('retry-doc.bin');r.dump('retry-undo.bin',S['undo_count'],S['undo_count']+1);r.run()
 assert (r.out/'missing-flags.bin').read_bytes()==b'\0\0'
 for name in ('abi','target','payload','length'):
  assert (r.out/(name+'-flags.bin')).read_bytes()==b'\0\0'
  assert (r.out/(name+'-status.bin')).read_bytes()[0]!=0
 assert (r.out/'retry-flags.bin').read_bytes()==b'\1\1'
 assert (r.out/'missing-doc.bin').read_bytes()==d.PIXELS==(r.out/'retry-doc.bin').read_bytes()
 assert (r.out/'missing-undo.bin').read_bytes()==b'\1\0'==(r.out/'retry-undo.bin').read_bytes()
 return dict(standard='pal',reu_kb=512,passed=True,checks=['missing media','wrong ABI','wrong target','valid-CRC changed payload','oversize metadata','successful retry','drawing undo preserved'])
def handles(standard,kb):
 r=d.Run('brush-handles-'+standard,standard,False,kb)
 cache=r.out/'brush.bin';cache.write_bytes(pack(ROWS))
 r.commands.append(f'bload "{cache}" 0 $e000')
 for k,val in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_key',0),('tool',1),('ui_custom_selected',1),('ui_visible',0),('brush_mode',0)]:r.write(k,[val])
 expected=[]
 for handle,(hx,hy) in enumerate(((0,0),(2,1),(4,0),(0,2),(4,2))):
  for number,(xx,yy) in enumerate(((0,0),(319,199),(140,100))):
   name=f'h{handle}-{number}'
   r.commands.append(f'bload "{B/"blank.bin"}" 0 $4000');r.call('upload');r.write('brush_handle',[handle]);r.call('sync_brush');r.write('px',list(xx.to_bytes(2,'little')));r.write('py',[yy]);r.call('stamp_brush');r.dump(name+'.bin')
   pixels=bytearray(32000)
   for y,row in enumerate(ROWS):
    for x,c in enumerate(row):
     tx=xx-hx+x;ty=yy-hy+y
     if c and 0<=tx<320 and 0<=ty<200:
      at=ty*160+tx//2;shift=0 if tx&1 else 4;pixels[at]=(pixels[at]&(255^(15<<shift)))|c<<shift
   expected.append((name,bytes(pixels)))
 # Verify clean feedback restoration at both menu boundaries for all handles.
 r.write('ui_visible',[1]);v.hook(r,['LDA #0','STA $d015'])
 def shot(name):
  r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/{name}.png" 2')
 for handle in range(5):
  for n,(x,y) in enumerate(((4,14),(273,181))):
   r.commands.append(f'bload "{B/"blank.bin"}" 0 $4000');r.call('upload');r.write('brush_handle',[handle]);r.call('sync_brush');r.write('pointer_x',list(x.to_bytes(2,'little')));r.write('pointer_y',[y]);shot(f'p{handle}-{n}-before');r.call('brush_preview_show');shot(f'p{handle}-{n}-hover');r.call('brush_preview_hide');shot(f'p{handle}-{n}-after')
 r.run()
 for name,data in expected:assert (r.out/(name+'.bin')).read_bytes()==data,name
 from PIL import Image
 for handle in range(5):
  for n in range(2):
   before=Image.open(r.out/f'p{handle}-{n}-before.png');after=Image.open(r.out/f'p{handle}-{n}-after.png');assert before.tobytes()==after.tobytes(),(handle,n,'preview')
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['15 exact signed-handle stamp rasters','10 exact menu-edge feedback restores'])

def main():
 d.VICE=ENH_VICE;d.DATA=ENH_DATA;d.RUN_TIMEOUT=600
 runs=[]
 for standard,kb,jiffy in [('pal',512,False),('ntsc',16384,False),('pal',512,True)]:
  d.EXTRA_ARGS=['-kernal','/root/kawari-paint-test-roms/JiffyDOS_C64.bin','-dos1541','/root/kawari-paint-test-roms/JiffyDOS_C1541.bin'] if jiffy else []
  runs.append(suite(standard,kb,jiffy));print('PASS BRUSH',standard,kb,jiffy,flush=True)
 d.EXTRA_ARGS=[];runs.append(faults());print('PASS MODULE FAULTS',flush=True)
 for standard,kb in [('pal',512),('ntsc',16384)]:
  runs.append(handles(standard,kb));print('PASS HANDLES',standard,kb,flush=True)
 report=dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs)
 (B/'brush-storage-vice-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
