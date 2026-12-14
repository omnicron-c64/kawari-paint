"""Execute FatBits/native drawing bytes against independent layer rasters."""
import copy, hashlib, json
from pathlib import Path
import test as t
import test_layers as l
from project_format import Project, composite
from brush_cache import pack
from test_geometry import circle, ellipse
from vice_fatbits import points, apply
B=t.ROOT/'build'; S=t.SYMS

def setup(origin=(250,70),scale=4):
 m=l.machine();p=Project(active=1,visible=3)
 p.pixels[0]=bytes([0x66])*32000;p.masks[0]=bytes([255])*8000
 l.project_to_reu(m,p);t.run(m,'layer_dirty_all');t.run(m,'layer_compose',limit=5000000)
 raw=(B/'fatbits-module.bin').read_bytes();m.ram[0x8000:0x8000+len(raw)]=raw
 for k,v in [('fb_active',1),('layer_composite_reu',1),('fb_view_ready',1),('fb_grid',1),('fb_scale',scale),('fb_origin_y',origin[1]),('fb_block_buttons',0),('pen_radius',0),('ui_builtin_shape',1),('ui_visible',1)]:t.set_byte(m,k,v)
 t.put(m,'fb_origin_x',origin[0]);t.put(m,'fb_dot_vector',S['fb_dot']);t.put(m,'fb_span_vector',S['fb_span']);t.put(m,'fb_gradient_vector',S['fb_gradient_point']);t.run(m,'fb_limit')
 return m,p

def records(m,p):
 for i in range(4):
  at=l.base(m,i+2)
  assert m.reu[at:at+32000]==p.pixels[i],('pixels',i)
  assert m.reu[at+32000:at+40000]==p.masks[i],('mask',i)

def mouse(m,x,y,buttons):
 t.put(m,'pointer_x',140+x*t.get(m,'fb_scale')+1);t.set_byte(m,'pointer_y',18+y*t.get(m,'fb_scale')+1);t.set_byte(m,'buttons',buttons);t.run(m,'fb_mouse',limit=10000000)

def oracle(tool,a,b):
 if tool==3:return set(points(a,b))
 if tool in (4,5):
  lft,rgt=sorted((a[0],b[0]));top,bot=sorted((a[1],b[1]));return {(x,y) for y in range(top,bot+1) for x in range(lft,rgt+1) if tool==5 or x in (lft,rgt) or y in (top,bot)}
 out=(circle if tool in (6,9) else ellipse)(a,b)
 if tool in (9,10):out={(x,y) for y in {y for x,y in out} for x in range(min(x for x,yy in out if y==yy),max(x for x,yy in out if y==yy)+1)}
 return {(x,y) for x,y in out if 0<=x<320 and 0<=y<200}

def main():
 checks=[]
 for tool in (3,4,5,6,7,9,10):
  print('SHAPE',tool,flush=True)
  m,p=setup();t.set_byte(m,'tool',tool);t.set_byte(m,'foreground',0)
  mouse(m,2,3,1);mouse(m,20,23,1);records(m,p);assert t.word(m,'undo_count')==0
  mouse(m,0,0,0);apply(p,oracle(tool,(252,73),(270,93)),0);records(m,p);assert t.word(m,'undo_count')==1
  t.run(m,'fb_undo',limit=10000000);records(m,Project(active=1,visible=3,pixels=[bytes([0x66])*32000,*[bytes(32000)]*3],masks=[bytes([255])*8000,*[bytes(8000)]*3]))
 checks.append('Seven line/outline/filled shape tools match independent rasters across X=255; preview leaves layers and undo untouched; commit and undo preserve opaque zero')
 rows=[[1,0,2,3,4],[0,5,6,0,7],[8,9,0,10,11]]
 for scale in (4,8):
  for mode,button,erase in [(0,1,0),(1,1,0),(2,1,0),(0,2,0),(2,2,0),(0,1,1)]:
   print('BRUSH',scale,mode,button,erase,flush=True)
   m,p=setup((304,181),scale);p.pixels[1]=bytes([0xbb])*32000;p.masks[1]=bytes([255])*8000
   at=l.base(m,3);m.reu[at:at+40000]=p.pixels[1]+p.masks[1]
   cache=pack(rows);m.ram[0xe000:0xe800]=cache
   for k,v in [('brush_valid',1),('brush_width',5),('brush_height',3),('brush_key',0),('ui_custom_selected',1),('tool',1),('brush_mode',mode),('foreground',12),('background',4),('layer_erase',erase)]:t.set_byte(m,k,v)
   ox=t.word(m,'fb_origin_x');oy=t.get(m,'fb_origin_y')
   x=min(14,128//scale-1);y=min(17,152//scale-1);mouse(m,x,y,button);mouse(m,x,y,0)
   for yy,row in enumerate(rows):
    for xx,c in enumerate(row):
     dx=ox+x+xx;dy=oy+y+yy
     if dx>=320 or dy>=200 or (c==0 and mode!=2):continue
     apply(p,[(dx,dy)],4 if button==2 else 12 if mode==1 else c,bool(erase))
   records(m,p);assert m.ram[0xe000:0xe800]==cache;assert t.word(m,'undo_count')==1
 checks.append('4x/8x custom brush Matte/Color/Replace, background silhouette, coverage eraser, transparency key, and right/bottom clipping preserve all other layers and brush bytes')
 for locked,visible in [(2,3),(0,1)]:
  for tool in (1,3,5,9,10):
   m,p=setup();t.set_byte(m,'tool',tool);t.set_byte(m,'layer_locked',locked);t.set_byte(m,'layer_visible',visible);mouse(m,2,3,1);mouse(m,20,23,1);mouse(m,0,0,0);records(m,p);assert t.word(m,'undo_count')==0
 checks.append('Locked and hidden active layers reject brush and shape gestures without undo loss')
 m,p=setup();t.set_byte(m,'tool',6);mouse(m,10,10,1);mouse(m,20,20,1);t.run(m,'fb_cancel_shape');mouse(m,0,0,0);records(m,p);assert t.word(m,'undo_count')==0
 checks.append('Cancelled live shape never paints or consumes history')
 for tool in (3,4,6,7):
  m,p=setup();rows=[[1,0,1],[0,1,0]];m.ram[0xe000:0xe800]=pack(rows)
  for k,v in [('tool',tool),('ui_custom_selected',1),('brush_valid',1),('brush_width',3),('brush_height',2),('brush_key',0),('brush_mode',0),('background',5)]:t.set_byte(m,k,v)
  mouse(m,3,3,2);mouse(m,12,13,2);mouse(m,12,13,3);mouse(m,0,0,0)
  samples={(x+xx,y+yy) for x,y in oracle(tool,(253,73),(262,83)) for yy,row in enumerate(rows) for xx,c in enumerate(row) if c}
  apply(p,samples,5);records(m,p);assert t.word(m,'undo_count')==1
 checks.append('Custom silhouettes follow line/rectangle/circle/ellipse outlines; a later button chord retains press-time background ink')
 m,p=setup();rows=[[(x+y)%15+1 for x in range(64)] for y in range(48)];cache=pack(rows);m.ram[0xe000:0xe800]=cache
 for k,v in [('tool',1),('ui_custom_selected',1),('brush_valid',1),('brush_width',64),('brush_height',48),('brush_key',0),('brush_mode',0)]:t.set_byte(m,k,v)
 mouse(m,10,10,1);mouse(m,10,10,0)
 for y,row in enumerate(rows):
  for x,c in enumerate(row):
   if 260+x<320:apply(p,[(260+x,80+y)],c)
 records(m,p);assert m.ram[0xe000:0xe800]==cache
 checks.append('A maximum 64x48 custom brush paints beyond the zoom pane and clips at the document edge without point-list overflow')
 report=dict(prg_sha256=hashlib.sha256(t.PRG).hexdigest(),passed=len(checks),checks=checks)
 (B/'fatbits-tools-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
