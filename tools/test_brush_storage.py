"""Independent pixel checks for handles and bounded brush overlay state."""
import hashlib,json,copy
import test as t
import test_layers as l
from brush_cache import pack
from test_fatbits_tools import setup,records
from vice_fatbits import apply
B=t.ROOT/'build';S=t.SYMS
ROWS=[[2,0,3,4,5],[6,7,8,9,10],[11,12,13,14,15]]
def main():
 checks=[]
 baseline=l.machine();fb_base,fb_project=setup()
 for handle,(hx,hy) in enumerate(((0,0),(2,1),(4,0),(0,2),(4,2))):
  for hotspot in ((0,0),(319,199),(1,198),(100,80)):
   m=copy.deepcopy(baseline);t.set_byte(m,'ui_visible',0);t.set_byte(m,'brush_handle',handle);t.seed_brush(m,ROWS)
   assert (t.get(m,'brush_hx'),t.get(m,'brush_hy'))==(hx,hy)
   t.put(m,'px',hotspot[0]);t.set_byte(m,'py',hotspot[1]);t.set_byte(m,'brush_mode',0)
   t.run(m,'stamp_brush');expected=bytearray(32000)
   for y,row in enumerate(ROWS):
    for x,c in enumerate(row):
     xx=hotspot[0]-hx+x;yy=hotspot[1]-hy+y
     if c and 0<=xx<320 and 0<=yy<200:
      at=yy*160+xx//2;expected[at]=expected[at]& (240 if xx&1 else 15) | (c if xx&1 else c<<4)
   assert t.document(m)==expected,(handle,hotspot,'stamp')
 print('PASS SECTION',len(checks)+1,flush=True)
 checks.append('Five handles stamp exact pixels at every canvas corner without wrapping')
 for view in (0,1):
  for handle in range(5):
   for x,y in ((4,14),(273,181),(140,100),(0,0),(319,199)):
    if view and (x,y) in ((0,0),(319,199)):continue
    m=copy.deepcopy(baseline);t.set_byte(m,'ui_visible',view);t.set_byte(m,'tool',1);t.set_byte(m,'brush_handle',handle);t.seed_brush(m,ROWS);t.run(m,'upload')
    before=t.display(m);doc=t.document(m);t.put(m,'pointer_x',x);t.set_byte(m,'pointer_y',y);t.run(m,'brush_preview_show');t.run(m,'brush_preview_hide')
    assert t.display(m)==before and t.document(m)==doc,(view,handle,x,y,'preview restore')
 print('PASS SECTION',len(checks)+1,flush=True)
 checks.append('Handle-aware preview restores exact menu-edge and fullscreen pixels')
 m=copy.deepcopy(baseline);t.seed_brush(m,ROWS);t.set_byte(m,'brush_handle',4);t.run(m,'brush_store_spare');cache=bytes(m.ram[0xe000:0xe800]);t.seed_brush(m,[[1,2],[3,4]]);t.run(m,'brush_restore_spare')
 assert t.cache(m)==ROWS and bytes(m.ram[0xe000:0xe800])==cache and t.get(m,'brush_handle')==4
 print('PASS SECTION',len(checks)+1,flush=True)
 checks.append('REU spare brush restores exact cache, dimensions, transparency and handle')
 for handle,(hx,hy) in enumerate(((0,0),(2,1),(4,0),(0,2),(4,2))):
  for hotspot in ((0,0),(319,199),(251,71)):
   m,p=copy.deepcopy(fb_base),copy.deepcopy(fb_project);t.set_byte(m,'brush_handle',handle);t.seed_brush(m,ROWS);t.set_byte(m,'ui_custom_selected',1);t.set_byte(m,'fb_stroke_button',1);t.set_byte(m,'fb_ink',1);t.put(m,'fb_doc_x',hotspot[0]);t.set_byte(m,'fb_doc_y',hotspot[1]);t.run(m,'fb_dab')
   for y,row in enumerate(ROWS):
    for x,c in enumerate(row):
     xx=hotspot[0]-hx+x;yy=hotspot[1]-hy+y
     if c and 0<=xx<320 and 0<=yy<200:apply(p,[(xx,yy)],c)
   records(m,p)
 print('PASS SECTION',len(checks)+1,flush=True)
 checks.append('FatBits honors all five handles and signed clipping on the active layer')
 report=dict(prg_sha256=hashlib.sha256(t.PRG).hexdigest(),passed=len(checks),checks=checks)
 (B/'brush-storage-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
