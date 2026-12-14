"""Real Kawari VICE zoom brush/shape gestures, exact REU and pane oracles."""
import copy,hashlib,json
import vice_fatbits as f
from test_fatbits_tools import oracle
from project_format import encode,decode
from disk_image import make_disk,extract
from brush_cache import pack
B=f.B;S=f.S;d=f.d

def records(r,name,owners=(2,3,4,5)):
 for owner in owners:
  for offset in range(0,40000,8192):
   n=min(8192,40000-offset)
   for k,v in [('rk_cpu',0x4800),('rk_length',n),('rk_object_offset',offset)]:r.write(k,list(v.to_bytes(2,'little')))
   f.hook(r,[f'LDA #{owner}','LDX #$91',f'JSR ${S["reu_object_dma"]:04x}'])
   r.dump(f'{name}-o{owner}-{offset}.bin',0x4800,0x4800+n-1)

def check_records(r,name,p,owners=(2,3,4,5)):
 for owner in owners:
  raw=b''.join((r.out/f'{name}-o{owner}-{offset}.bin').read_bytes() for offset in range(0,40000,8192))
  assert raw==p.pixels[owner-2]+p.masks[owner-2],(r.out.name,name,owner)

def mouse(r,x,y,button,scale=4):
 f.w(r,'pointer_x',140+x*scale+1);f.w(r,'pointer_y',18+y*scale+1);f.w(r,'buttons',button);r.call('fb_mouse')

def refresh(r):
 f.w(r,'fb_render_pending',0);r.call('fb_render_start');f.wait(r);f.w(r,'buttons',0);r.call('fb_mouse')

def suite(standard,kb):
 p=f.v.fixture();p.pixels[1]=bytes(32000);p.masks[1]=bytes(8000);original=copy.deepcopy(p)
 r=d.Run('fatbits-tools-'+standard,standard,False,kb,[('INPUT.KWP',0x81,encode(p))])
 r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2');r.name('INPUT');r.call('load_file')
 rows=[[1,0,2,3,4],[0,5,6,0,7],[8,9,0,10,11]];cache=pack(rows);path=r.out/'brush.bin';path.write_bytes(cache);r.commands.append(f'bload "{path}" 0 $e000')
 for k,v in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_key',0),('brush_valid',1),('tool',0),('ui_custom_selected',0),('fb_initialized',1),('fb_origin_x',250),('fb_origin_y',70),('fb_scale',4),('fb_grid',1)]:f.w(r,k,v)
 r.call('sync_brush');r.commands.append(f'break ${S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2');f.wait(r)
 expected=[]
 for tool in (3,4,5,6,7,9,10):
  f.w(r,'tool',tool);f.w(r,'foreground',0);mouse(r,0,0,0);mouse(r,2,3,1);mouse(r,20,23,1)
  records(r,f'preview-{tool}',(3,));r.dump(f'preview-undo-{tool}.bin',S['undo_count'],S['undo_count']+1)
  mouse(r,0,0,0);q=copy.deepcopy(original);f.apply(q,oracle(tool,(252,73),(270,93)),0)
  records(r,f'shape-{tool}');f.capture(r,f'shape-{tool}');expected.append((f'shape-{tool}',q))
  r.dump(f'commit-undo-{tool}.bin',S['undo_count'],S['undo_count']+1);r.call('fb_undo');refresh(r);records(r,f'undo-{tool}',(3,));f.capture(r,f'undo-{tool}');expected.append((f'undo-{tool}',original))
 # The real key handler routes D/V/R/C/E/B independently from layer controls.
 for key,tool in [(19,0),(20,3),(21,4),(22,6),(23,7),(24,1)]:
  f.w(r,'fb_key',key);r.call('fb_tool_key');r.dump(f'key-{key}.bin',S['tool'],S['tool'])
 f.w(r,'ui_custom_selected',1);f.w(r,'tool',1)
 for tool in (3,6):
  f.w(r,'tool',tool);f.w(r,'brush_mode',1);f.w(r,'background',5)
  mouse(r,3,3,2);mouse(r,12,13,2);mouse(r,12,13,3);mouse(r,0,0,0)
  q=copy.deepcopy(original)
  coords={(x+xx,y+yy) for x,y in oracle(tool,(253,73),(262,83)) for yy,row in enumerate(rows) for xx,c in enumerate(row) if c and x+xx<320 and y+yy<200}
  f.apply(q,coords,5);records(r,f'brush-shape-{tool}');f.capture(r,f'brush-shape-{tool}');expected.append((f'brush-shape-{tool}',q))
  r.call('fb_undo');refresh(r)
 f.w(r,'tool',1)
 for scale in (4,8):
  f.w(r,'fb_scale',scale);f.w(r,'fb_origin_x',288 if scale==4 else 304);f.w(r,'fb_origin_y',162 if scale==4 else 181);refresh(r)
  ox=288 if scale==4 else 304;oy=162 if scale==4 else 181;xx=30 if scale==4 else 14;yy=37 if scale==4 else 18
  for mode,button,erase in [(0,1,0),(1,1,0),(2,1,0),(0,2,0),(2,2,0),(0,1,1)]:
   tag=f'brush-{scale}-{mode}-{button}-{erase}';f.w(r,'brush_mode',mode);f.w(r,'foreground',12);f.w(r,'background',4);f.w(r,'layer_erase',erase)
   mouse(r,xx,yy,button,scale);mouse(r,xx,yy,0,scale)
   for y,row in enumerate(rows):
    for x,c in enumerate(row):
     dx=ox+xx+x;dy=oy+yy+y
     if dx>=320 or dy>=200 or (c==0 and mode!=2):continue
     f.apply(p,[(dx,dy)],4 if button==2 else 12 if mode==1 else c,bool(erase))
   records(r,tag);f.capture(r,tag);expected.append((tag,copy.deepcopy(p)))
  f.w(r,'layer_erase',0)
 # Brush footprint enters and leaves the zoom grid without changing artwork.
 mouse(r,3,3,0,8);r.call('fb_hover_update');records(r,'hover',(3,));r.call('fb_hover_hide');f.capture(r,'hover-restored');expected.append(('hover-restored',copy.deepcopy(p)))
 for locked,visible,tag in [(p.locked|2,p.visible,'locked'),(p.locked,p.visible&~2,'hidden')]:
  f.w(r,'layer_locked',locked);f.w(r,'layer_visible',visible);mouse(r,3,3,1,8);mouse(r,4,4,0,8);records(r,tag);r.dump(tag+'-undo.bin',S['undo_count'],S['undo_count']+1)
 f.w(r,'layer_locked',p.locked);f.w(r,'layer_visible',p.visible)
 # Cancel a shape before a view change; no accidental commit on release.
 f.w(r,'tool',6);f.w(r,'ui_custom_selected',0);mouse(r,3,3,1,8);mouse(r,7,7,1,8);r.call('fb_cancel_shape');mouse(r,0,0,0,8);records(r,'cancelled')
 f.w(r,'fb_exit_requested',1);r.call('fb_loop');r.dump('brush-after.bin',0xe000,0xe7ff)
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('ZOOMTOOLS');r.call('save_file');r.status('save.bin');r.run();r.check_status('save.bin')
 for tool in (3,4,5,6,7,9,10):
  check_records(r,f'preview-{tool}',original,(3,));check_records(r,f'shape-{tool}',dict(expected)[f'shape-{tool}']);check_records(r,f'undo-{tool}',original,(3,))
  assert int.from_bytes((r.out/f'preview-undo-{tool}.bin').read_bytes(),'little')==0
  assert int.from_bytes((r.out/f'commit-undo-{tool}.bin').read_bytes(),'little')==1
 for name,q in expected:
  f.check_frame(r,name,q)
  if name.startswith('brush-'):check_records(r,name,q)
 for tag in ('hover','locked','hidden','cancelled'):check_records(r,tag,p,(3,) if tag=='hover' else (2,3,4,5))
 assert (r.out/'locked-undo.bin').read_bytes()==(r.out/'hidden-undo.bin').read_bytes()
 for key,tool in [(19,0),(20,3),(21,4),(22,6),(23,7),(24,1)]:assert (r.out/f'key-{key}.bin').read_bytes()==bytes([tool])
 assert (r.out/'brush-after.bin').read_bytes()==cache
 q=decode(extract(dest.read_bytes())['ZOOMTOOLS.KWP']['data']);assert q.pixels==p.pixels and q.masks==p.masks and q.palette==p.palette
 return dict(standard=standard,reu_kb=kb,passed=True,exact_panes=len(expected)*2,checks=['Seven shape tools: clean live previews, exact four-layer bytes, opaque zero and one-step undo','4x/8x Matte/Color/Replace custom stamps, background ink, coverage erase and page-edge clipping','Pixel-exact reference and zoom panes after edits/undo/hover','Hidden/locked rejection, cancellation and preserved custom brush','Tool selection and unchanged KWP2 save path'])

def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data';runs=[]
 for standard,kb in [('pal',512),('ntsc',16384)]:
  row=suite(standard,kb);runs.append(row);print('PASS',row,flush=True)
 (B/'fatbits-tools-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs),indent=2)+'\n')
if __name__=='__main__':main()
