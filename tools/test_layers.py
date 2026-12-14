"""Native 6502 layer/codec tests, with independent project-format oracle."""
import unittest,json,hashlib
from pathlib import Path
from random import Random
from py65.devices.mpu6502 import MPU
from test import Memory,run,SYMS as S,PRG,get,set_byte,put,word
from project_format import Project,encode,decode,composite,crc16,pack,PIXELS,MASK
B=Path(__file__).resolve().parents[1]/'build'

def machine(size=512):
 m=Memory(size*1024);m.enabled=True
 run(m,'vram_init');run(m,'layer_init');set_byte(m,'ui_visible',0)
 return m

def base(m,owner):return get(m,'reu_arena_bank')*65536+m.ram[S['reu_obj_start']+owner]*8192

def project_to_reu(m,p):
 for i in range(4):
  at=base(m,i+2);m.reu[at:at+40000]=p.pixels[i]+p.masks[i]
 set_byte(m,'layer_active',p.active);set_byte(m,'layer_visible',p.visible);set_byte(m,'layer_locked',p.locked);set_byte(m,'layer_backdrop',p.backdrop)
 m.ram[S['layer_order']:S['layer_order']+4]=p.order
 m.ram[S['layer_names']:S['layer_names']+32]=b''.join(p.names)
 run(m,'layer_fetch_active')

def run_io(m,label,data=b'',limit=12000000,stop=None):
 cpu=MPU(memory=m,pc=S[label]);cpu.sp=0xfd;m.ram[0x1fe:0x200]=b'\xfe\x02'
 out=bytearray();pos=0;status=0
 def rts():
  nonlocal cpu
  cpu.sp=(cpu.sp+1)&255;lo=m[cpu.sp+256];cpu.sp=(cpu.sp+1)&255;hi=m[cpu.sp+256];cpu.pc=(lo+256*hi+1)&65535
 for _ in range(limit):
  if cpu.pc==0x02ff or (stop and cpu.pc==S[stop]):return bytes(out),pos,cpu
  if cpu.pc==0xffd2:out.append(cpu.a);cpu.p&=~4;rts();continue
  if cpu.pc==0xffcf:
   if pos>=len(data):raise AssertionError('read beyond encoded input')
   cpu.a=data[pos];pos+=1;status=64 if pos==len(data) else 0;cpu.p&=~4;rts();continue
  if cpu.pc==0xffb7:
   cpu.a=status;cpu.p=(cpu.p&~0x82)|(2 if status==0 else 0)|(status&128);rts();continue
  if m.ram[1]==0x35 and not cpu.p&4:raise AssertionError("IRQ enabled with painter RAM vectors")
  cpu.step()
 raise AssertionError((label,hex(cpu.pc)))

class NativeLayers(unittest.TestCase):
 def test_draw_and_masks(self):
  m=machine();set_byte(m,'layer_active',1);set_byte(m,'layer_visible',3);run(m,'layer_fetch_active')
  for x,y,c in ((0,0,0),(319,199,15),(255,99,7),(256,100,2)):
   put(m,'px',x);set_byte(m,'py',y);set_byte(m,'ink',c);run(m,'plot')
   self.assertTrue(m.vram[0x600+y*40+x//8]&(128>>(x%8)))
  run(m,'layer_flush_active');self.assertEqual(m.reu[base(m,2):base(m,2)+32000],bytes(32000))
  run(m,'layer_compose',limit=5000000)
  p=Project(visible=3);p.pixels[1]=bytes(m.ram[0x4000:0xbd00]);p.masks[1]=bytes(m.vram[0x600:0x2540])
  self.assertEqual(bytes(m.vram[0x8000:0xfd00]),composite(p))
  set_byte(m,'layer_erase',1);put(m,'px',319);set_byte(m,'py',199);run(m,'plot');self.assertEqual(m.vram[0x253f]&1,0)
 def test_overlap_order_and_visibility(self):
  r=Random(12);p=Project(pixels=[r.randbytes(PIXELS) for _ in range(4)],masks=[r.randbytes(MASK) for _ in range(4)],visible=15,active=2,order=bytes((3,1,0,2)),backdrop=9)
  m=machine();project_to_reu(m,p);run(m,'layer_compose',limit=5000000)
  self.assertEqual(bytes(m.vram[0x8000:0xfd00]),composite(p))
  p.visible=10;set_byte(m,'layer_visible',10);run(m,'layer_dirty_all');run(m,'layer_compose',limit=5000000)
  self.assertEqual(bytes(m.vram[0x8000:0xfd00]),composite(p))
 def test_span_coverage_and_lock(self):
  m=machine();set_byte(m,'layer_active',1);set_byte(m,'layer_visible',3);run(m,'layer_fetch_active')
  run(m,'snapshot',limit=5000000)
  put(m,'anchor_x',3);put(m,'end_x',317);set_byte(m,'anchor_y',12);set_byte(m,'end_y',13);set_byte(m,'ink',8);run(m,'draw_filled_rect')
  for y in (12,13):
   for x in range(320):self.assertEqual(bool(m.vram[0x600+y*40+x//8]&(128>>(x%8))),3<=x<=317)
  before=bytes(m.ram[0x4000:0xbd00]);set_byte(m,'layer_locked',2);set_byte(m,'ink',4);run(m,'draw_filled_rect');self.assertEqual(bytes(m.ram[0x4000:0xbd00]),before)
  put(m,'pointer_x',10);set_byte(m,'pointer_y',20);set_byte(m,'buttons',1);run(m,'dispatch');set_byte(m,'buttons',0);run(m,'dispatch')
  run(m,'undo',limit=6000000);self.assertEqual(bytes(m.ram[0x4000:0xbd00]),bytes(32000));self.assertEqual(bytes(m.vram[0x600:0x2540]),bytes(MASK))
  set_byte(m,'ink',8);run(m,'draw_filled_rect');set_byte(m,'layer_locked',2)
  mask=bytes(m.vram[0x600:0x2540]);run(m,'clear_canvas');self.assertEqual(bytes(m.vram[0x600:0x2540]),mask)
  set_byte(m,'layer_locked',0);run(m,'clear_canvas',limit=6000000);self.assertEqual(bytes(m.vram[0x600:0x2540]),bytes(MASK));self.assertEqual(bytes(m.ram[0x4000:0xbd00]),before)
  self.assertEqual(bytes(m.reu[base(m,2):base(m,2)+32000]),bytes(32000))
  run(m,'undo',limit=6000000);self.assertEqual(bytes(m.vram[0x600:0x2540]),mask);self.assertEqual(bytes(m.ram[0x4000:0xbd00]),before)
 def test_undo_all_masks(self):
  r=Random(120);p=Project(pixels=[r.randbytes(PIXELS) for _ in range(4)],masks=[r.randbytes(MASK) for _ in range(4)],visible=15,active=2)
  m=machine();project_to_reu(m,p);run(m,'snapshot',limit=5000000)
  m.ram[0x4000:0xbd00]=bytes([123])*PIXELS
  for i in (0,1,3):m.reu[base(m,i+2)+PIXELS:base(m,i+2)+40000]=bytes(MASK)
  set_byte(m,'layer_visible',4);run(m,'undo',limit=6000000)
  self.assertEqual(get(m,'layer_visible'),15)
  for i in range(4):self.assertEqual(bytes(m.reu[base(m,i+2):base(m,i+2)+40000]),p.pixels[i]+p.masks[i])
 def test_compaction_undo_hidden(self):
  r=Random(124);p=Project(pixels=[r.randbytes(PIXELS) for _ in range(4)],masks=[r.randbytes(MASK) for _ in range(4)],visible=3,active=1)
  m=machine();project_to_reu(m,p);run(m,'layer_flush_active');run(m,'module_load',a=3);set_byte(m,'layer_composite_reu',1);m.ram[1]=0x36
  _,_,cpu=run_io(m,'lp_compact_visible',stop='lp_draw');self.assertEqual(word(m,'undo_count'),1)
  for i in (2,3):self.assertEqual(bytes(m.reu[base(m,i+2):base(m,i+2)+40000]),p.pixels[i]+p.masks[i])
  self.assertEqual(bytes(m.reu[base(m,2)+PIXELS:base(m,2)+40000]),bytes(MASK))
  self.assertEqual(bytes(m.reu[base(m,3):base(m,3)+PIXELS]),composite(p))
  self.assertEqual(bytes(m.reu[base(m,3)+PIXELS:base(m,3)+40000]),bytes(a|b for a,b in zip(p.masks[0],p.masks[1])))
  m.ram[1]=0x35;set_byte(m,'layer_composite_reu',0);run(m,'layer_fetch_active');run(m,'undo',limit=6000000)
  for i in range(4):self.assertEqual(bytes(m.reu[base(m,i+2):base(m,i+2)+40000]),p.pixels[i]+p.masks[i])
 def test_hardware_brush_coverage(self):
  from brush_cache import pack as brush_pack
  rows=[[2,0,3,4,0],[0,5,6,0,7],[8,0,9,10,11]]
  for visible in (2,3):
   m=machine();set_byte(m,'layer_active',1);set_byte(m,'layer_visible',visible);run(m,'layer_fetch_active')
   raw=brush_pack(rows);m.ram[0xe000:0xe800]=raw
   for k,v in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_key',0),('brush_mode',0),('tool',1)]:set_byte(m,k,v)
   run(m,'sync_brush');put(m,'px',17);set_byte(m,'py',23);set_byte(m,'ink',1);run(m,'stamp_brush')
   self.assertEqual(m.blits>0,visible==2)
   for y,row in enumerate(rows):
    for x,c in enumerate(row):
     xx=x+17;yy=y+23;self.assertEqual(bool(m.vram[0x600+yy*40+xx//8]&(128>>(xx%8))),c!=0)
     self.assertEqual((m.ram[0x4000+yy*160+xx//2]>>(0 if xx&1 else 4))&15,c)
   run(m,'layer_compose',limit=5000000);self.assertEqual(get(m,'layer_dirty_left'),160);self.assertEqual(get(m,'layer_dirty_bottom'),0)
   put(m,'px',17);set_byte(m,'py',23);set_byte(m,'ink',4);run(m,'plot');self.assertEqual(get(m,'layer_dirty_bottom'),23)
 def test_preview_restores_layered_composite(self):
  from brush_cache import pack as brush_pack
  r=Random(128);p=Project(pixels=[r.randbytes(PIXELS) for _ in range(4)],masks=[r.randbytes(MASK) for _ in range(4)],visible=3,active=1)
  for visible,point in ((1,(270,175)),(0,(317,198))):
   m=machine();project_to_reu(m,p);set_byte(m,'ui_visible',visible)
   m.ram[0xe000:0xe800]=brush_pack([[2,0,3,4,0],[0,5,6,0,7],[8,0,9,10,11]])
   for k,v in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_key',0),('brush_mode',0),('tool',1),('ui_custom_selected',1)]:set_byte(m,k,v)
   run(m,'sync_brush');run(m,'upload',limit=5000000)
   before=bytes(m.vram[0x8000:0xfd00]);doc=bytes(m.ram[0x4000:0xbd00]);records=[bytes(m.reu[base(m,i+2):base(m,i+2)+40000]) for i in range(4)]
   put(m,'pointer_x',point[0]);set_byte(m,'pointer_y',point[1]);run(m,'brush_preview_show');self.assertEqual(get(m,'brush_preview_active'),1)
   run(m,'brush_preview_hide');self.assertEqual(bytes(m.vram[0x8000:0xfd00]),before)
   self.assertEqual(bytes(m.ram[0x4000:0xbd00]),doc)
   self.assertEqual([bytes(m.reu[base(m,i+2):base(m,i+2)+40000]) for i in range(4)],records)
 def test_transparent_flood(self):
  m=machine();set_byte(m,'layer_active',1);set_byte(m,'layer_visible',3);run(m,'layer_fetch_active')
  # Index zero is a real opaque color, distinct from uncovered pixels.
  put(m,'anchor_x',100);put(m,'end_x',105);set_byte(m,'anchor_y',100);set_byte(m,'end_y',105);set_byte(m,'ink',0);run(m,'draw_filled_rect')
  # An opaque zero-color boundary encloses the transparent target area.
  for x in range(90,111):
   for y in (90,110):put(m,'px',x);set_byte(m,'py',y);run(m,'plot')
  for y in range(91,110):
   for x in (90,110):put(m,'px',x);set_byte(m,'py',y);run(m,'plot')
  put(m,'pointer_x',95);set_byte(m,'pointer_y',95);set_byte(m,'foreground',7);set_byte(m,'buttons',1)
  run(m,'flood_fill',limit=18000000)
  for y in (0,90,91,99,100,105,106,109,110,199):
   for x in (0,90,91,99,100,105,106,109,110,319):
    actual=(m.ram[0x4000+y*160+x//2]>>(0 if x&1 else 4))&15
    self.assertEqual(actual,7 if 91<=x<=109 and 91<=y<=109 and not (100<=x<=105 and 100<=y<=105) else 0)
  self.assertTrue(m.vram[0x600+95*40+95//8]&(128>>(95%8)))
  set_byte(m,'layer_erase',1);put(m,'pointer_x',102);set_byte(m,'pointer_y',102);run(m,'flood_fill',limit=3000000)
  self.assertEqual(m.vram[0x600+102*40+102//8]&(128>>(102%8)),0)
 def test_conic_rasters(self):
  from test_geometry import circle,ellipse
  from test_increment import solid
  for tool,oracle in ((6,circle),(7,ellipse),(9,circle),(10,ellipse)):
   m=machine();set_byte(m,'layer_active',1);set_byte(m,'layer_visible',3);run(m,'layer_fetch_active')
   a,b=(90,70),(120,90)
   put(m,'anchor_x',a[0]);set_byte(m,'anchor_y',a[1]);put(m,'end_x',b[0]);set_byte(m,'end_y',b[1]);set_byte(m,'tool',tool);set_byte(m,'ink',9);set_byte(m,'pen_radius',0)
   run(m,'draw_shape',limit=4000000);points=oracle(a,b);points=solid(points) if tool>=9 else points
   actual={(x,y) for y in range(200) for x in range(320) if (m.ram[0x4000+y*160+x//2]>>(0 if x&1 else 4))&15}
   self.assertEqual(actual,points)
 def test_codec_native(self):
  m=machine();run(m,'module_load',a=3)
  original=bytes((i*17^(i>>7))&255 for i in range(32000));at=base(m,2);m.reu[at:at+32000]=original
  set_byte(m,'ps_owner',2);put(m,'ps_offset',0);put(m,'ps_left',32000);run(m,'crc_init');m.ram[1]=0x36
  encoded,_,cpu=run_io(m,'ps_encode_stream');self.assertFalse(cpu.p&1)
  from project_format import unpack
  self.assertEqual(unpack(encoded,0,32000),(original,len(encoded)))
  data=pack(original);set_byte(m,'ps_owner',8);put(m,'ps_offset',0);put(m,'ps_left',32000);set_byte(m,'disk_eof',0);run(m,'crc_init')
  _,pos,cpu=run_io(m,'ps_decode_stream',data);self.assertFalse(cpu.p&1);self.assertEqual(pos,len(data));self.assertEqual(bytes(m.reu[base(m,8):base(m,8)+32000]),original)

if __name__=='__main__':
 result=unittest.main(exit=False).result
 if result.wasSuccessful():
  checks=unittest.defaultTestLoader.getTestCaseNames(NativeLayers)
  if result.testsRun==len(checks):
   (B/'layers-test-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256(PRG).hexdigest(),passed=len(checks),checks=checks),indent=2)+'\n')
 else:raise SystemExit(1)
