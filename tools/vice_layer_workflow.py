"""VICE layer compositing, active-only tools, compaction/undo and load faults."""
import copy,json,hashlib
from collections import deque
import vice_layers as v
from project_format import *
from disk_image import make_disk,extract
from test_geometry import circle,ellipse
from test_increment import solid
from brush_cache import pack as brush_pack
B=v.B;S=v.S;d=v.d

def w(r,k,n):r.write(k,list(n.to_bytes(2,'little')) if k.endswith('_x') or k=='px' else [n])
def draw(p,points,color,erase=False):
 pixels=bytearray(p.pixels[p.active]);mask=bytearray(p.masks[p.active])
 for x,y in points:
  if not(0<=x<320 and 0<=y<200):continue
  k=y*160+x//2;shift=0 if x&1 else 4
  pixels[k]=(pixels[k]&(255^(15<<shift)))|(color<<shift)
  k=y*40+x//8;bit=128>>(x%8)
  mask[k]=mask[k]&~bit if erase else mask[k]|bit
 p.pixels[p.active]=bytes(pixels);p.masks[p.active]=bytes(mask)
def flood(p,point,color,erase=False):
 pixels=p.pixels[p.active];mask=p.masks[p.active]
 def state(x,y):
  covered=bool(mask[y*40+x//8]&(128>>(x%8)))
  return ((pixels[y*160+x//2]>>(0 if x&1 else 4))&15,True) if covered else (0,False)
 target=state(*point);seen={point};queue=deque([point]);area=set()
 while queue:
  x,y=queue.popleft()
  if state(x,y)!=target:continue
  area.add((x,y))
  for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
   if 0<=q[0]<320 and 0<=q[1]<200 and q not in seen:seen.add(q);queue.append(q)
 draw(p,area,color,erase)
def compare(actual,p):
 assert actual.pixels==p.pixels,'Pixels changed on an unintended layer or disagree with oracle'
 assert actual.masks==p.masks,'Coverage disagrees with oracle'
 assert actual.palette==p.palette
 assert (actual.active,actual.visible,actual.locked,actual.order,actual.names)==(p.active,p.visible,p.locked,p.order,p.names)

def drawing(standard,kb):
 p=v.fixture();p.pixels[1]=bytes(PIXELS);p.masks[1]=bytes(MASK)
 r=d.Run('layer-tools-'+standard+'-'+str(kb),standard,False,kb,[('INPUT.KWP',0x81,encode(p))])
 r.name('INPUT');r.call('load_file');r.status('load.bin')
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8')
 for tool,a,b,color,oracle in [(5,(50,50),(60,60),0,None),(7,(80,60),(150,100),9,ellipse),(6,(180,100),(200,100),5,circle),(9,(220,120),(230,130),6,circle),(10,(30,130),(90,160),11,ellipse)]:
  for k,n in [('anchor_x',a[0]),('anchor_y',a[1]),('end_x',b[0]),('end_y',b[1]),('tool',tool),('ink',color),('pen_radius',0)]:w(r,k,n)
  r.call('draw_shape');r.call('layer_refresh')
  points={(x,y) for y in range(a[1],b[1]+1) for x in range(a[0],b[0]+1)} if oracle is None else oracle(a,b)
  draw(p,solid(points) if tool>=9 else points,color)
 rows=[[2,0,3,4,0],[0,5,6,0,7],[8,0,9,10,11]];cache=brush_pack(rows);path=r.out/'brush.bin';path.write_bytes(cache);r.commands.append(f'bload "{path}" 0 $e000')
 for k,n in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_mode',0),('brush_key',0),('tool',1)]:w(r,k,n)
 r.call('sync_brush')
 for x,y,visible in [(17,23,2),(270,175,11)]:
  w(r,'layer_visible',visible);r.call('layer_dirty_all');r.call('layer_refresh');w(r,'px',x);w(r,'py',y);w(r,'ink',1);r.call('stamp_brush');r.call('layer_refresh')
  for yy,row in enumerate(rows):
   for xx,c in enumerate(row):
    if c:draw(p,{(x+xx,y+yy)},c)
 for point,erase in [((5,15),False),((55,55),True)]:
  w(r,'layer_erase',int(erase));w(r,'pointer_x',point[0]);w(r,'pointer_y',point[1]);w(r,'foreground',3);w(r,'buttons',1);r.call('flood_fill');r.call('layer_refresh');flood(p,point,3,erase)
 w(r,'layer_erase',0);w(r,'buttons',0);w(r,'pointer_x',55);w(r,'pointer_y',55);r.call('eyedropper')
 pixels=composite(p);p.foreground=(pixels[55*160+55//2]>>0)&15
 r.name('TOOLS');r.call('save_file');r.status('save.bin');r.dump('active.bin')
 r.name('FLAT');r.call('export_file_direct');r.status('export.bin')
 r.write('ui_visible',[0]);r.call('upload');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/tools.png" 2')
 # Fetch clean backing pixels without depending on screenshot color calibration.
 for k,values in [('rk_cpu',[0,0x40]),('rk_length',[0,0x7d]),('rk_object_offset',[0,0])]:r.write(k,values)
 v.hook(r,['LDA #7','LDX #$91',f'JSR ${S["reu_object_dma"]:04x}']);r.dump('composite.bin')
 r.run();files=extract(dest.read_bytes())
 for name in ('load.bin','save.bin','export.bin'):r.check_status(name)
 saved=decode(files['TOOLS.KWP']['data']);compare(saved,p)
 assert saved.foreground==p.foreground
 assert (r.out/'active.bin').read_bytes()==p.pixels[p.active]
 assert (r.out/'composite.bin').read_bytes()==composite(p)
 assert decode(files['FLAT.KWP']['data']).pixels[0]==composite(p)
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['Active-only conics and filled shapes','Hardware/CPU custom brush coverage','Painting behind UI','Transparent-region flood and coverage erasing','Visible eyedropper','Exact four-layer project and flattened composite'])

def compaction(standard,kb):
 p=v.fixture();r=d.Run('layer-compact-'+standard+'-'+str(kb),standard,False,kb,[('INPUT.KWP',0x81,encode(p))])
 r.name('INPUT');r.call('load_file');r.status('load.bin');dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8')
 r.commands.append(f'break ${S["lp_poll"]:04x}');r.call('layers_panel');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/layers.png" 2')
 r.call('lp_compact_visible');r.call('lp_close');r.commands.append('disable 2')
 r.name('COMPACT');r.call('save_file');r.status('compact.bin');r.call('undo');r.name('UNDONE');r.call('save_file');r.status('undo.bin')
 r.run();files=extract(dest.read_bytes());q=copy.deepcopy(p);q.pixels[q.active]=composite(p);q.masks[q.active]=bytes(a|b|c for a,b,c in zip(p.masks[0],p.masks[1],p.masks[3]));q.masks[0]=q.masks[3]=bytes(MASK);q.visible=2
 for name in ('load.bin','compact.bin','undo.bin'):r.check_status(name)
 compare(decode(files['COMPACT.KWP']['data']),q);compare(decode(files['UNDONE.KWP']['data']),p)
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['Actual Layers requester','Compact visible into active','Hidden locked layer unchanged','Restore all source coverage and destination pixels with Undo'])

def failures(standard,kb):
 p=v.fixture();blank=encode(Project(palette=p.palette));bad=bytearray(blank);bad[-1]^=1
 head=bytearray(blank);head[18:22]=b'\0\0\2\3';head[-2:]=crc16(head[:-2]).to_bytes(2,'little')
 cases=[('CRC',bytes(bad),6),('SHORT',blank[:-20],5),('EXTRA',blank+b'x',7),('ORDER',bytes(head),4)]
 files=[('INPUT.KWP',0x81,encode(p))]+[(n+'.KWP',0x81,data) for n,data,_ in cases]
 r=d.Run('layer-errors-'+standard+'-'+str(kb),standard,False,kb,files);r.name('INPUT');r.call('load_file');r.call('snapshot')
 for name,data,code in cases:
  r.commands.append(f'attach "{r.disk}" 8');r.name(name);r.call('load_file');r.status(name+'-status.bin');r.dump(name+'-undo.bin',S['undo_count'],S['undo_count']+1)
  out=r.out/(name+'.d64');out.write_bytes(make_disk([]));r.commands.append(f'attach "{out}" 8');r.name('PRESERVED');r.call('save_file');r.status(name+'-save.bin')
 r.run()
 for name,data,code in cases:
  r.check_status(name+'-status.bin',code);r.check_status(name+'-save.bin');assert int.from_bytes((r.out/(name+'-undo.bin')).read_bytes(),'little')==1
  compare(decode(extract((r.out/(name+'.d64')).read_bytes())['PRESERVED.KWP']['data']),p)
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['CRC rejection','Truncation rejection','Trailing-data rejection','Metadata validation','Four layers, palette and undo preserved on every failure'])

def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
 result=[]
 for standard,kb in [('pal',512),('ntsc',16384)]:
  for fn in (drawing,compaction,failures):
   row=fn(standard,kb);result.append(row);print('PASS',fn.__name__,row,flush=True)
 (B/'layer-workflow-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=result),indent=2)+'\n')
if __name__=='__main__':main()
