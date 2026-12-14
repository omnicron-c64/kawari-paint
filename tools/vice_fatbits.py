"""Native FatBits panes and layer-aware edits against independent pixels."""
import hashlib,json
from pathlib import Path
from PIL import Image
import vice_layers as v
from project_format import encode,decode,composite
from disk_image import make_disk,extract
from assemble import assemble
from brush_cache import pack as brush_pack
B=v.B;S=v.S;d=v.d

def hook(r,lines):
 p=r.out/'fb-hook.asm';p.write_text('.org $4000\n'+'\n'.join(lines)+'\nRTS\n')
 _,raw,_=assemble(p,r.out);assert len(raw)<256
 r.commands.append('> $4000 '+raw.hex(' '));S['fb_test_hook']=0x4000;r.call('fb_test_hook')
def w(r,k,value):r.write(k,list(value.to_bytes(2,'little')) if k in ('pointer_x','fb_origin_x') else [value])
def wait(r):hook(r,[f'wait: JSR ${S["frame_wait"]:04x}',f'JSR ${S["fb_worker_poll"]:04x}',f'LDA ${S["fb_busy"]:04x}','BNE wait'])
def call_a(r,k,value):hook(r,[f'LDA #{value}',f'JSR ${S[k]:04x}'])
def capture(r,name):
 wait(r);hook(r,['LDA #0','STA $d015']);r.call('frame_wait');r.call('frame_wait')
 r.commands.append(f'screenshot "{r.out}/{name}.png" 2')
 for label in ('fb_origin_x','fb_ref_x','fb_scale','fb_grid','fb_coprocessor','fb_fallback'):
  end=S[label]+(1 if label=='fb_origin_x' else 0)
  r.dump(name+'-'+label+'.bin',S[label],end)
 r.dump(name+'-origin-y.bin',S['fb_origin_y'],S['fb_origin_y'])
 r.dump(name+'-ref-y.bin',S['fb_ref_y'],S['fb_ref_y'])
def check_frame(r,name,p):
 initial=Image.open(r.out/'calibration.png').convert('RGB');ox,oy=initial.getbbox()[:2]
 im=Image.open(r.out/(name+'.png')).convert('RGB')
 palette=[im.getpixel((ox+2*(284+9*(c%4)),oy+170+8*(c//4))) for c in range(16)]
 assert len(set(palette))==16
 def value(label):return int.from_bytes((r.out/(name+'-'+label+'.bin')).read_bytes(),'little')
 zx=value('fb_origin_x');zy=value('origin-y');rx=value('fb_ref_x');ry=value('ref-y');scale=value('fb_scale');grid=value('fb_grid');pixels=composite(p)
 def pixel(x,y):return (pixels[y*160+x//2]>>(0 if x&1 else 4))&15
 for y in range(152):
  for x in range(128):
   lx=zx-rx;ly=zy-ry;lw=128//scale;lh=152//scale
   locator=(lx<=x<lx+lw and y in (ly,ly+lh-1)) or (ly<=y<ly+lh and x in (lx,lx+lw-1))
   expected=15 if locator else pixel(rx+x,ry+y)
   assert im.getpixel((ox+2*(4+x),oy+18+y))==palette[expected],(name,'reference',x,y,rx,ry)
   expected=11 if grid and (x%scale==scale-1 or y%scale==scale-1) else pixel(zx+x//scale,zy+y//scale)
   assert im.getpixel((ox+2*(140+x),oy+18+y))==palette[expected],(name,'zoom',x,y,zx,zy,scale,grid)

def smoke(standard,kb,fallback=False):
 p=v.fixture();r=d.Run('fatbits-'+standard+('-fallback' if fallback else ''),standard,False,kb,[('INPUT.KWP',0x81,encode(p))])
 r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2')
 r.name('INPUT');r.call('load_file');r.call('snapshot')
 rows=[[1,2,0,3,4],[5,0,6,7,8],[9,10,11,0,12]];cache=brush_pack(rows);path=r.out/'custom-brush.bin';path.write_bytes(cache);r.commands.append(f'bload "{path}" 0 $e000')
 for k,val in [('brush_width',5),('brush_height',3),('brush_stride',3),('brush_valid',1),('brush_key',0),('tool',1),('ui_custom_selected',1),('pen_radius',3)]:w(r,k,val)
 r.call('sync_brush');r.dump('brush-before.bin',0xe000,0xe7ff)
 for k,val in [('fb_initialized',1),('fb_origin_x',10),('fb_origin_y',20),('fb_scale',4),('fb_grid',1)]:w(r,k,val)
 if fallback:w(r,'ui_visible',0);r.call('upload')
 r.commands.append(f'break ${S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2')
 if fallback:
  r.call('worker_stop');w(r,'fb_busy',0);w(r,'fb_coprocessor',0);r.call('fb_render_start')
 capture(r,'four-grid')
 w(r,'fb_grid',0);r.call('fb_render_start');capture(r,'four-plain')
 w(r,'fb_scale',8);w(r,'fb_origin_x',287);w(r,'fb_origin_y',157);w(r,'fb_grid',1);r.call('fb_render_start');capture(r,'eight-edge')
 w(r,'fb_exit_requested',1);r.call('fb_loop');r.dump('brush-after.bin',0xe000,0xe7ff);r.dump('owners-after.bin',0xc000,0xc0ff)
 r.dump('undo.bin',S['undo_count'],S['undo_count']+1);r.dump('ui-after.bin',S['ui_visible'],S['ui_visible'])
 r.dump('tool-after.bin',S['tool'],S['tool']);r.dump('radius-after.bin',S['pen_radius'],S['pen_radius'])
 r.call('flip_brush_x');r.call('worker_wait');r.dump('brush-flipped.bin',0xe000,0xe7ff)
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('ZOOM');r.call('save_file');r.status('save.bin');r.run();r.check_status('save.bin')
 q=decode(extract(dest.read_bytes())['ZOOM.KWP']['data'])
 assert q.pixels==p.pixels and q.masks==p.masks and q.palette==p.palette
 assert (q.active,q.visible,q.locked,q.order)==(p.active,p.visible,p.locked,p.order)
 assert (r.out/'brush-after.bin').read_bytes()==(r.out/'brush-before.bin').read_bytes()
 assert int.from_bytes((r.out/'undo.bin').read_bytes(),'little')==1
 assert (r.out/'ui-after.bin').read_bytes()==bytes([0 if fallback else 1])
 assert (r.out/'tool-after.bin').read_bytes()==b'\x01' and (r.out/'radius-after.bin').read_bytes()==b'\x03'
 assert (r.out/'brush-flipped.bin').read_bytes()==brush_pack([row[::-1] for row in rows]),'Brush worker failed after zoom worker use'
 assert set((r.out/'owners-after.bin').read_bytes()[0x26:0x52])=={0}
 for name in ('four-grid','four-plain','eight-edge'):
  check_frame(r,name,p)
  assert (r.out/(name+'-fb_coprocessor.bin')).read_bytes()==bytes([0 if fallback else 1])
  assert (r.out/(name+'-fb_fallback.bin')).read_bytes()==bytes([int(fallback)])
 return dict(standard=standard,reu_kb=kb,fallback=fallback,passed=True,exact_panes=6,checks=['4x/8x independent pixel projection','Grid overlay and ungridded pixels','Odd X and >255 document positions','Artwork/coverage/palette/brush/undo preserved','Modal exit and VRAM lease release'])
def points(a,b):
 x,y=a;xx,yy=b;dx=abs(xx-x);sx=1 if x<xx else -1;dy=-abs(yy-y);sy=1 if y<yy else -1;err=dx+dy;out=[]
 while True:
  out.append((x,y))
  if (x,y)==(xx,yy):return out
  e=2*err
  if e>=dy:err+=dy;x+=sx
  if e<=dx:err+=dx;y+=sy

def apply(p,coords,color,erase=False):
 pix=bytearray(p.pixels[p.active]);mask=bytearray(p.masks[p.active])
 for x,y in coords:
  at=y*160+x//2;shift=0 if x&1 else 4;k=y*40+x//8;bit=128>>(x%8)
  if erase:mask[k]&=255^bit
  else:pix[at]=(pix[at]&(255^(15<<shift)))|(color<<shift);mask[k]|=bit
 p.pixels[p.active]=bytes(pix);p.masks[p.active]=bytes(mask)

def editing(standard,kb):
 import copy
 p=v.fixture();p.pixels[1]=bytes(32000);p.masks[1]=bytes(8000);original=copy.deepcopy(p)
 r=d.Run('fatbits-edit-'+standard,standard,False,kb,[('INPUT.KWP',0x81,encode(p))]);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2')
 r.name('INPUT');r.call('load_file');r.dump('brush-before.bin',0xe000,0xe7ff)
 for k,val in [('fb_initialized',1),('fb_origin_x',30),('fb_origin_y',40),('fb_scale',4),('fb_grid',1)]:w(r,k,val)
 r.commands.append(f'break ${S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2');wait(r)
 w(r,'buttons',0);r.call('fb_mouse');w(r,'foreground',12)
 for x,y in [(3,6),(31,37)]:
  w(r,'pointer_x',140+x*4+1);w(r,'pointer_y',18+y*4+1);w(r,'buttons',1);r.call('fb_mouse')
 w(r,'pointer_x',140+30*4+1);w(r,'pointer_y',18+37*4+1);w(r,'buttons',3);r.call('fb_mouse')
 apply(p,[(30+x,40+y) for x,y in points((3,6),(31,37))]+[(60,77)],12)
 w(r,'buttons',0);r.call('fb_mouse');capture(r,'stroke')
 # One gesture creates one undo regardless of interpolated points.
 r.dump('stroke-undo.bin',S['undo_count'],S['undo_count']+1)
 w(r,'pointer_x',284);w(r,'pointer_y',139);w(r,'buttons',1);r.call('fb_mouse');wait(r);w(r,'fb_render_pending',0);r.call('fb_render_start');capture(r,'undone')
 # Repaint a background stroke, then erase its center on the same layer.
 w(r,'buttons',0);r.call('fb_mouse');w(r,'pointer_x',293);w(r,'pointer_y',178);w(r,'buttons',2);r.call('fb_mouse');r.dump('background-picked.bin',S['background'],S['background']);w(r,'buttons',0);r.call('fb_mouse')
 for x,y in [(8,8),(10,8)]:
  w(r,'pointer_x',140+x*4+1);w(r,'pointer_y',18+y*4+1);w(r,'buttons',2);r.call('fb_mouse')
 p=copy.deepcopy(original);apply(p,[(38,48),(39,48),(40,48)],5)
 w(r,'buttons',0);r.call('fb_mouse');w(r,'layer_erase',1)
 w(r,'pointer_x',140+9*4+1);w(r,'pointer_y',18+8*4+1);w(r,'buttons',1);r.call('fb_mouse');apply(p,[(39,48)],0,True)
 w(r,'buttons',0);r.call('fb_mouse');w(r,'layer_erase',0);capture(r,'erased')
 r.dump('before-blocked.bin',S['undo_count'],S['undo_count']+1)
 w(r,'layer_locked',p.locked|2);w(r,'buttons',1);r.call('fb_mouse');w(r,'buttons',0);r.call('fb_mouse');w(r,'layer_locked',p.locked)
 w(r,'layer_visible',p.visible&~2);w(r,'buttons',1);r.call('fb_mouse');w(r,'buttons',0);r.call('fb_mouse');w(r,'layer_visible',p.visible)
 r.dump('after-blocked.bin',S['undo_count'],S['undo_count']+1)
 # Picker samples the clean composite under the grid, not its gray line.
 w(r,'pointer_x',140+9*4+3);w(r,'pointer_y',18+8*4+3);w(r,'buttons',0);r.call('fb_pick');r.dump('picked.bin',S['foreground'],S['foreground'])
 if kb==16384:
  w(r,'fb_scale',8);w(r,'fb_origin_x',304);w(r,'fb_origin_y',181);r.call('fb_render_start');wait(r)
  for docx,color in [(319,14),(318,0)]:
   w(r,'buttons',0);r.call('fb_mouse');w(r,'foreground',color);w(r,'pointer_x',140+(docx-304)*8+1);w(r,'pointer_y',18+18*8+1);w(r,'buttons',1);r.call('fb_mouse');apply(p,[(docx,199)],color)
  w(r,'buttons',0);r.call('fb_mouse');capture(r,'last-byte')
 w(r,'fb_exit_requested',1);r.call('fb_loop');r.dump('active.bin');r.dump('brush-after.bin',0xe000,0xe7ff)
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('EDITED');r.call('save_file');r.status('save.bin');r.run();r.check_status('save.bin')
 q=decode(extract(dest.read_bytes())['EDITED.KWP']['data'])
 assert q.pixels==p.pixels,'FatBits changed wrong layer/pixels'
 assert q.masks==p.masks,'Coverage differs from oracle'
 assert q.palette==p.palette and q.order==p.order
 assert (r.out/'active.bin').read_bytes()==p.pixels[p.active]
 assert (r.out/'brush-before.bin').read_bytes()==(r.out/'brush-after.bin').read_bytes()
 assert int.from_bytes((r.out/'stroke-undo.bin').read_bytes(),'little')==1
 assert (r.out/'background-picked.bin').read_bytes()==b'\x05'
 assert (r.out/'before-blocked.bin').read_bytes()==(r.out/'after-blocked.bin').read_bytes()
 pixels=composite(p);expected=(pixels[48*160+39//2]>>0)&15;assert (r.out/'picked.bin').read_bytes()[0]==expected
 check_frame(r,'stroke',apply_copy(original,[(30+x,40+y) for x,y in points((3,6),(31,37))]+[(60,77)],12))
 check_frame(r,'undone',original)
 erased=apply_copy(original,[(38,48),(39,48),(40,48)],5);apply(erased,[(39,48)],0,True);check_frame(r,'erased',erased)
 if kb==16384:check_frame(r,'last-byte',p)
 return dict(standard=standard,reu_kb=kb,passed=True,exact_panes=8 if kb==16384 else 6,checks=['Interpolated layer-only stroke','One history frame per gesture','Undo while module borrows CPU canvas','Background ink and transparent erasing','Hidden/locked paint rejected without losing undo','Grid-independent composite picker','Save/exit restores exact active layer and custom brush'])
def apply_copy(p,coords,color):
 import copy
 q=copy.deepcopy(p);apply(q,coords,color);return q

def navigation(standard,kb):
 p=v.fixture();r=d.Run('fatbits-navigation-'+standard,standard,False,kb,[('INPUT.KWP',0x81,encode(p))]);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2')
 r.name('INPUT');r.call('load_file');r.call('snapshot')
 for k,val in [('fb_initialized',1),('fb_origin_x',10),('fb_origin_y',20),('fb_scale',4),('fb_grid',0)]:w(r,k,val)
 r.commands.append(f'break ${S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2');wait(r)
 def refresh():
  w(r,'fb_render_pending',0);r.call('fb_render_start');wait(r);w(r,'buttons',0);r.call('fb_mouse')
 # Clickable zoom, grid and layer selection use the same hit routing as input.
 for x,expected_scale in [(30,8),(10,4)]:
  w(r,'buttons',0);r.call('fb_mouse');w(r,'pointer_x',x);w(r,'pointer_y',175);w(r,'buttons',1);r.call('fb_mouse');refresh()
  r.dump(f'zoom-{expected_scale}.bin',S['fb_scale'],S['fb_scale'])
 for origin,y,action,name in [(0,0,'fb_pan_left','left'),(0,0,'fb_pan_up','up'),(288,162,'fb_pan_right','right'),(288,162,'fb_pan_down','down')]:
  w(r,'fb_origin_x',origin);w(r,'fb_origin_y',y);r.call(action);refresh();r.dump(name+'-x.bin',S['fb_origin_x'],S['fb_origin_x']+1);r.dump(name+'-y.bin',S['fb_origin_y'],S['fb_origin_y'])
 w(r,'fb_origin_x',288);w(r,'fb_origin_y',162);refresh()
 w(r,'pointer_x',4);w(r,'pointer_y',18);w(r,'buttons',1);r.call('fb_mouse');refresh();capture(r,'recentered')
 w(r,'pointer_x',50);w(r,'pointer_y',175);w(r,'buttons',1);r.call('fb_mouse');refresh();capture(r,'grid-clicked')
 # Return another layer to active through the bottom control row, then restore.
 w(r,'pointer_x',210);w(r,'pointer_y',175);w(r,'buttons',1);r.call('fb_mouse');refresh();r.dump('selected.bin',S['layer_active'],S['layer_active']);call_a(r,'fb_select_layer',p.active);refresh()
 # A stale completion cannot publish its buffer; host falls back and recovers.
 r.call('worker_stop');w(r,'fb_busy',1);w(r,'fb_deadline',120)
 hook(r,['LDA #0','STA $d03f','STA $d035','STA $d036','LDA #5','STA $d03a','LDA #4','STA $d039','LDA #3','STA $d03b','LDA #13','STA $d039','LDA #255','STA $d03b'])
 r.call('fb_worker_poll');capture(r,'stale-fallback')
 w(r,'fb_busy',1);w(r,'fb_deadline',1);r.call('fb_worker_poll');capture(r,'timeout-fallback')
 w(r,'fb_fallback',0);refresh();capture(r,'recovered')
 w(r,'fb_exit_requested',1);r.call('fb_loop');r.dump('undo.bin',S['undo_count'],S['undo_count']+1)
 # An occupied destination lease is preserved; partial allocation is released.
 v.hook(r,['LDA #99','STA $c02c']);r.call('fatbits_toggle');r.dump('collision-owner.bin',0xc02c,0xc02c);r.dump('collision-source.bin',0xc026,0xc02b);v.hook(r,['LDA #0','STA $c02c'])
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('NAV');r.call('save_file');r.status('save.bin');r.run();r.check_status('save.bin')
 q=decode(extract(dest.read_bytes())['NAV.KWP']['data']);assert q.pixels==p.pixels and q.masks==p.masks and q.palette==p.palette
 for scale in (4,8):assert (r.out/f'zoom-{scale}.bin').read_bytes()==bytes([scale])
 for name,xy in [('left',(0,0)),('up',(0,0)),('right',(288,162)),('down',(288,162))]:
  assert int.from_bytes((r.out/(name+'-x.bin')).read_bytes(),'little')==xy[0] and (r.out/(name+'-y.bin')).read_bytes()==bytes([xy[1]])
 assert (r.out/'selected.bin').read_bytes()==b'\x02'
 assert (r.out/'collision-owner.bin').read_bytes()==b'\x63' and (r.out/'collision-source.bin').read_bytes()==bytes(6)
 assert int.from_bytes((r.out/'undo.bin').read_bytes(),'little')==1
 for name in ('recentered','grid-clicked','stale-fallback','timeout-fallback','recovered'):check_frame(r,name,p)
 assert (r.out/'stale-fallback-fb_fallback.bin').read_bytes()==b'\x01' and (r.out/'timeout-fallback-fb_fallback.bin').read_bytes()==b'\x01' and (r.out/'recovered-fb_fallback.bin').read_bytes()==b'\0'
 return dict(standard=standard,reu_kb=kb,passed=True,exact_panes=10,checks=['Clickable zoom/grid/layer controls','Pan clamps at every page edge','Reference click recenters the editing pane','Stale reply and deadline use safe fallback; next worker recovers','Partial VRAM lease failure releases only owned buffers','View operations preserve art/palette/undo'])

def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
 runs=[]
 for s,k,f in [('pal',512,False),('ntsc',16384,False),('pal',512,True)]:
  row=smoke(s,k,f);runs.append(row);print('PASS VIEW',row,flush=True)
 for s,k in [('pal',512),('ntsc',16384)]:
  row=editing(s,k);runs.append(row);print('PASS EDIT',row,flush=True)
 for s,k in [('pal',512),('ntsc',16384)]:
  row=navigation(s,k);runs.append(row);print('PASS NAV',row,flush=True)
 (B/'fatbits-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs),indent=2)+'\n')
if __name__=='__main__':main()
