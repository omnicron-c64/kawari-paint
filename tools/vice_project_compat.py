"""VICE legacy import and worst-case four-layer project disk capacity checks."""
import hashlib,json
from random import Random
from project_format import *
from disk_image import make_disk,extract
import vice_layers as v
from vice_layer_workflow import compare
B=v.B;d=v.d

def legacy(standard,kb):
 p=v.fixture();flat=export_kwp1(p);expected=decode(flat)
 r=d.Run('layer-legacy-'+standard+'-'+str(kb),standard,False,kb,[('LEGACY.KWP',0x81,flat)])
 r.name('LEGACY');r.call('load_file');r.status('load.bin');r.dump('base.bin');r.dump('undo.bin',d.S['undo_count'],d.S['undo_count']+1)
 out=r.out/'projects.d64';out.write_bytes(make_disk([]));r.commands.append(f'attach "{out}" 8');r.name('IMPORTED');r.call('save_file');r.status('save.bin')
 r.run();r.check_status('load.bin');r.check_status('save.bin');actual=decode(extract(out.read_bytes())['IMPORTED.KWP']['data']);compare(actual,expected)
 assert (r.out/'base.bin').read_bytes()==composite(p) and (r.out/'undo.bin').read_bytes()==bytes(2)
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['Native KWP1 import','Opaque base plus three empty layers','Default names/order/selection','RGB and ink restoration','Successful import clears undo','Save imported project as KWP2'])

def dense(standard,kb):
 rng=Random(1216);p=Project(pixels=[rng.randbytes(PIXELS) for _ in range(4)],masks=[rng.randbytes(MASK) for _ in range(4)],palette=v.fixture().palette,active=3,visible=15,order=bytes((2,0,3,1)))
 raw=encode(p);r=d.Run('layer-dense-'+standard+'-'+str(kb),standard,False,kb)
 # The PRG is loaded by the monitor. Each project gets its own D64.
 r.disk.write_bytes(make_disk([('DENSE.KWP',0x81,raw)]))
 r.name('DENSE');r.call('load_file');r.status('load.bin')
 out=r.out/'projects.d64';out.write_bytes(make_disk([]));r.commands.append(f'attach "{out}" 8');r.name('SAVED');r.call('save_file');r.status('save.bin')
 r.run();r.check_status('load.bin');r.check_status('save.bin');saved=extract(out.read_bytes())['SAVED.KWP'];assert saved['type']==0x81
 actual=decode(saved['data']);compare(actual,p)
 assert (actual.foreground,actual.background,actual.backdrop)==(p.foreground,p.background,p.backdrop)
 return dict(standard=standard,reu_kb=kb,passed=True,bytes=len(saved['data']),checks=['160000 incompressible pixel/mask bytes','All live/staged records and bank boundaries','Native compression with literal and run boundaries','One complete project on dedicated D64','Independent decoded byte comparison'])

def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data';runs=[]
 for standard,kb in [('pal',512),('ntsc',16384)]:
  for fn in (legacy,dense):
   row=fn(standard,kb);runs.append(row);print('PASS',fn.__name__,row,flush=True)
 (B/'project-compat-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs),indent=2)+'\n')
if __name__=='__main__':main()
