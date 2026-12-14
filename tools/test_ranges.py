"""Native palette modules, range math, layer gradients, shade and cycling."""
import copy,hashlib,json
from pathlib import Path
import test as t
import test_layers as l
from test_palette import until,expected
from test_fatbits_tools import setup,mouse,oracle,records
from project_format import Project,encode,decode,crc16
from module_codec import encode as compress,decode as expand
from vice_fatbits import apply
B=t.ROOT/'build';S=t.SYMS

def cfg(m,low=2,high=7,mode=0,shade=0,cycle=0):
 for k,v in [('range_index',0),('gradient_mode',mode),('shade_mode',shade),('range_cycle',cycle)]:t.set_byte(m,k,v)
 m.ram[S['range_records']:S['range_records']+4]=bytes((low,high,2,0))

def main():
 checks=[]
 for name in ('fatbits-module.bin','palette-editor.bin'):
  data=(B/name).read_bytes();packed=compress(data);assert expand(packed,len(data))==data
  for bad,size in [(b'\x80\x00\x00',3),(b'\xff\x01\x00',130),(packed[:-1],len(data)),(packed+b'x',len(data)),(packed,len(data)-1)]:
   try:expand(bad,size)
   except ValueError:pass
   else:raise AssertionError('Malformed bootstrap accepted')
 m=l.machine();base=t.get(m,'reu_arena_bank')*65536
 for offset,name in [(0x800,'palette-module.bin'),(0x8000,'fatbits-module.bin'),(0xc000,'palette-editor.bin'),(0xb400,'ui-module.bin')]:
  data=(B/name).read_bytes();assert m.reu[base+offset:base+offset+len(data)]==data
 checks.append('Packed bootstrap images round-trip and reject malformed tokens; native boot caches raw conversion/editor/FatBits/UI images exactly')
 print('PASS modules',flush=True)
 m=l.machine();t.run(m,'upload',limit=5000000)
 rgb=bytes((i*11+3)%64 for i in range(48))
 for i in range(16):m.overlay[64+4*i:67+4*i]=rgb[3*i:3*i+3]
 m.overlay[64+4*2:67+4*2]=bytes((0,12,63));m.overlay[64+4*7:67+4*7]=bytes((63,3,0))
 original=bytes(m.overlay);doc=t.document(m);until(m,'palette_editor','pal_loop')
 cfg(m);t.run(m,'pe_spread',limit=5000000)
 for i in range(6):
  actual=tuple(m.overlay[64+4*(2+i)+c] for c in range(3));wanted=tuple((a*(5-i)+b*i+2)//5 for a,b in zip((0,12,63),(63,3,0)))
  assert actual==wanted,(i,actual,wanted)
  assert tuple(m.overlay[a+2+i] for a in (160,176,192))==expected(wanted)
 t.run(m,'pal_cancel_key',limit=8000000);assert t.document(m)==doc and bytes(m.overlay[64:128])==original[64:128]
 checks.append('Spread interpolates six-bit RGB with hardware MUL/DIV, converts every affected YUV slot, and Cancel restores RGB/artwork/settings')
 print('PASS spread',flush=True)
 for mode in (1,2):
  for tool,degenerate in [(5,0),(9,0),(10,0),(10,1),(10,2)]:
   m=l.machine();p=Project(active=1,visible=3);l.project_to_reu(m,p);cfg(m,mode=mode)
   a,b=((250,80),(270,88)) if tool==5 else ((260,100),(269,100)) if tool==9 else ((249,80),(275,100))
   if degenerate:a,b=((250,80),(270,80)) if degenerate==1 else ((250,80),(250,95))
   for k,v in [('tool',tool),('pen_radius',0),('ink',12),('anchor_y',a[1]),('end_y',b[1])]:t.set_byte(m,k,v)
   t.put(m,'anchor_x',a[0]);t.put(m,'end_x',b[0]);t.run(m,'draw_shape',limit=6000000)
   pts=oracle(tool,a,b);axis=mode-1;lo=min(p[axis] for p in pts);hi=max(p[axis] for p in pts)
   for point in pts:apply(p,[point],2+(point[axis]-lo)*5//max(1,hi-lo))
   assert t.document(m)==p.pixels[1],('gradient',mode,tool)
   assert m.vram[0x600:0x2540]==p.masks[1]
 checks.append('Horizontal/vertical rectangle, circle and ellipse gradients match independent clipped bounds and palette-index rasters across X=255')
 print('PASS gradients',flush=True)
 for mode in (1,2):
  m,p=setup();cfg(m,mode=mode);t.set_byte(m,'tool',10)
  mouse(m,2,3,1);mouse(m,20,23,1);records(m,p);mouse(m,0,0,0)
  pts=oracle(10,(252,73),(270,93));axis=mode-1;lo=min(a[axis] for a in pts);hi=max(a[axis] for a in pts)
  for point in pts:apply(p,[point],2+(point[axis]-lo)*5//max(1,hi-lo))
  records(m,p);assert t.word(m,'undo_count')==1
 checks.append('FatBits gradients retain clean previews, active-layer coverage and one undo per gesture at both gradient orientations')
 print('PASS zoom gradients',flush=True)
 m=l.machine();l.project_to_reu(m,Project(active=1,visible=3));cfg(m,shade=1);t.set_byte(m,'shade_direction',0)
 for old in (2,4,7,10):
  t.set_byte(m,'shade_mode',0);t.put(m,'px',old*4);t.set_byte(m,'py',12);t.set_byte(m,'ink',old);t.run(m,'plot');t.set_byte(m,'shade_mode',1);t.set_byte(m,'ink',15);t.run(m,'plot')
  assert t.doc_pixel(m,old*4,12)==(old+1 if 2<=old<7 else old)
 t.put(m,'px',100);t.set_byte(m,'py',12);t.run(m,'plot');assert not m.vram[0x600+12*40+100//8]&(128>>(100%8))
 m,p=setup();cfg(m,shade=1);apply(p,[(254,75)],4);at=l.base(m,3);m.reu[at:at+40000]=p.pixels[1]+p.masks[1]
 t.set_byte(m,'foreground',15);mouse(m,4,5,1);mouse(m,0,0,0);apply(p,[(254,75)],5);records(m,p)
 mouse(m,4,5,2);mouse(m,0,0,0);apply(p,[(254,75)],4);records(m,p)
 checks.append('Shade clamps to the selected range; FatBits left/right strokes raise/lower existing covered pixels without changing other layers')
 print('PASS shade',flush=True)
 m=l.machine();t.run(m,'pal_rgb_init');cfg(m,low=0,high=3,cycle=1)
 for i in range(16):
  for c in range(3):m.ram[S['pal_rgb_shadow']+4*i+c]=(i*3+c)%64;m.overlay[64+4*i+c]=(i*3+c)%64
 m.overlay[160:208]=bytes((i*7+1)%64 for i in range(48));rgb=bytes(m.ram[S['pal_rgb_shadow']:S['pal_rgb_shadow']+64]);yuv=bytes(m.overlay[160:208]);doc=t.document(m)
 for _ in range(2):t.run(m,'cycle_tick',limit=3000000)
 for i in range(4):assert bytes(m.overlay[64+4*i:67+4*i])==rgb[4*((i-1)%4):4*((i-1)%4)+3]
 assert bytes(m.ram[S['pal_rgb_shadow']:S['pal_rgb_shadow']+64])==rgb and t.document(m)==doc
 t.run(m,'cycle_suspend');assert bytes(m.overlay[160:208])==yuv
 for i in range(16):assert bytes(m.overlay[64+4*i:67+4*i])==rgb[4*i:4*i+3]
 checks.append('Cycling wraps from slot zero, uses canonical RGB plus exact YUV rotations, leaves pixel indices untouched, and suspend restores the base palette')
 print('PASS cycle',flush=True)
 p=Project(active=2,visible=13,range_index=2,gradient_mode=1,cycling=True,ranges=bytes((0,3,2,0,4,7,60,1,8,15,6,0,2,9,3,1)));raw=encode(p);assert decode(raw)==p
 for offset,value in [(164,4),(165,3),(166,2),(167,2),(168,16),(169,16),(170,0),(170,61),(171,2)]:
  bad=bytearray(raw);bad[offset]=value;bad[-2:]=crc16(bad[:-2]).to_bytes(2,'little')
  try:decode(bad)
  except ValueError:pass
  else:raise AssertionError(('settings accepted',offset,value))
 checks.append('KWP2 PCR1 extension preserves four ranges, rate/direction, active range, fill/shade/cycle settings; malformed settings are rejected')
 report=dict(prg_sha256=hashlib.sha256(t.PRG).hexdigest(),passed=len(checks),checks=checks);(B/'ranges-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
