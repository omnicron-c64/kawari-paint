"""VICE mouse hit targets, clean text transition and cached UI restoration."""
import hashlib,json
from PIL import Image
from pointer_assets import ROWS
import vice_layers as v
from project_format import encode,decode,composite
from disk_image import make_disk,extract
B=v.B;S=v.S;d=v.d

def suite(standard,kb,tag="enhanced"):
 p=v.fixture()
 if tag=='fallback':p.pixels=[bytes(32000) for _ in range(4)];p.masks=[bytes(8000) for _ in range(4)]
 r=d.Run('layer-ui-'+standard+'-'+tag,standard,False,kb,[('INPUT.KWP',0x81,encode(p))])
 r.name('INPUT');r.call('load_file');r.call('snapshot');r.checks=[]
 if tag=='fallback':
  # Exercise the ordinary sprite path on the same supported Kawari build,
  # with enhancement explicitly disabled and the driver capability forced off.
  v.hook(r,['LDA #0','LDY #$e0',f'JSR ${S["worker_register"]:04x}'])
  r.write('pointer_cap',[0])
 r.dump('active-before.bin');r.dump('brush-before.bin',0xe000,0xe7ff);r.dump('undo-before.bin',S['undo_count'],S['undo_count']+1)
 # Exact composite stays clean through repeated Space toggles and menus.
 for _ in range(2):r.call('toggle_ui')
 r.dump('active-toggle.bin')
 r.commands.append(f'break ${S["lp_poll"]:04x}')
 r.call('layers_panel');r.call('frame_wait');r.call('frame_wait')
 r.commands.append(f'screenshot "{r.out}/layers-mouse.png" 2')
 r.dump('text.bin',0x400,0x7e7)
 r.write('pointer_x',[220,0]);r.write('pointer_y',[60]);r.write('input_mode',[0]);r.call('lp_pointer_poll')
 r.dump('text-polled.bin',0x400,0x7e7)
 r.dump('sprites-polled.bin',0x340,0x3ff)
 r.dump('sprite-registers.bin',0xd000,0xd02e)
 r.dump('sprite-pointers.bin',0x7f8,0x7ff)
 r.dump('pointer-coordinates.bin',S['pointer_x'],S['pointer_y'])
 r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/layers-pointer.png" 2')
 for i,(old,new) in enumerate(((0,1),(1,1),(1,0),(0,1))):
  r.write('lp_buttons',[old]);r.write('buttons',[new])
  t=S['ready']-1;a=S['lp_click_edge']
  r.commands.append('> $4000 '+bytes((0x20,a&255,a>>8,0x08,0x68,0x29,1,0x8d,0,0x41,0x60)).hex(' '))
  r.commands.extend((f'> $01fe {t&255:02x} {t>>8:02x}','r sp=$fd','g $4000'))
  r.dump(f'carry-{i}.bin',0x4100,0x4100)
  r.commands.append(f'bsave "{r.out}/edge-{i}.bin" 0 ${S["lp_buttons"]:04x} ${S["lp_buttons"]:04x}')
 r.dump('sprites.bin',0x340,0x3ff);r.dump('pointer-cap.bin',S['pointer_cap'],S['pointer_cap'])
 def click(x,y):
  r.write('pointer_x',[x&255,x>>8]);r.write('pointer_y',[y]);r.call('lp_mouse_click')
  r.dump(f'state-{len(r.checks)}.bin',S['layer_active'],S['layer_active'])
  r.dump(f'visible-{len(r.checks)}.bin',S['layer_visible'],S['layer_visible'])
  r.dump(f'locked-{len(r.checks)}.bin',S['layer_locked'],S['layer_locked'])
  r.checks.append((p.active,p.visible,p.locked))
 p.active=2;click(50,64)
 p.visible^=1;click(120,32)
 p.locked^=8;click(152,80)
 click(120,40) # gap between rows: no change
 click(300,64) # outside controls: no change
 r.write('pointer_x',[160,0]);r.write('pointer_y',[184]);r.call('lp_mouse_click');r.commands.append('disable 2')
 r.dump('active-after.bin');r.dump('brush-after.bin',0xe000,0xe7ff);r.dump('undo-after.bin',S['undo_count'],S['undo_count']+1)
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8')
 r.name('MOUSE');r.call('save_file');r.status('save.bin');r.run();r.check_status('save.bin')
 assert (r.out/'active-before.bin').read_bytes()==(r.out/'active-toggle.bin').read_bytes()
 assert (r.out/'active-after.bin').read_bytes()==p.pixels[p.active]
 assert (r.out/'brush-before.bin').read_bytes()==(r.out/'brush-after.bin').read_bytes()
 assert (r.out/'undo-before.bin').read_bytes()==(r.out/'undo-after.bin').read_bytes()
 for i,state in enumerate(r.checks):
  actual=tuple((r.out/f'{k}-{i}.bin').read_bytes()[0] for k in ('state','visible','locked'))
  assert actual==state,(i,actual,state)
 q=decode(extract(dest.read_bytes())['MOUSE.KWP']['data'])
 assert (q.active,q.visible,q.locked)==(p.active,p.visible,p.locked)
 assert q.pixels==p.pixels and q.masks==p.masks and q.palette==p.palette
 offset=0 if (r.out/'pointer-cap.bin').read_bytes()[0] else 64
 assert (r.out/'sprites.bin').read_bytes()==(B/'pointer.bin').read_bytes()[offset:offset+192]
 text=(r.out/'text.bin').read_bytes()
 assert [(r.out/f'carry-{i}.bin').read_bytes()[0] for i in range(4)]==[1,0,0,1],'Held click repeated or new click lost'
 assert text==(r.out/'text-polled.bin').read_bytes(),'Pointer polling changed text screen'
 im=Image.open(r.out/'layers-pointer.png').convert('RGB')
 # Text-mode PAL/NTSC screenshot cropping differs from Kawari bitmap mode.
 # Find the complete independently specified arrow near its hardware position.
 matches=[]
 for oy in range(32+60-24,32+60+25):
  for ox in range(32+220*2-8,32+220*2+9):
   inks={key:im.getpixel((ox+xx*2,oy+yy)) for key,(xx,yy) in {'K':(0,0),'W':(1,1),'R':(2,2)}.items()}
   if len(set(inks.values()))!=3 or inks['K']!=(0,0,0) or inks['W']!=(255,255,255):continue
   if all(im.getpixel((ox+xx*2,oy+yy))==inks[key] for yy,row in enumerate(ROWS) for xx,key in enumerate(row) if key!='.'):
    matches.append((ox,oy))
 assert matches,('Pointer mask/VRAM base/color mismatch',tag)
 assert text[4*40+1]==49 and text[10*40+1]==52
 return dict(standard=standard,reu_kb=kb,sprites=tag,passed=True,checks=['Mouse name/visibility/lock targets and gaps','Text screen separated from pointer patterns','Cached Space toggle preserves active pixels','Selection restores correct active pixels','Layer/palette/brush/undo preserved','KWP2 records mouse edits'])

def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
 results=[]
 for standard,kb in [('pal',512),('ntsc',16384)]:
  row=suite(standard,kb);results.append(row);print('PASS',row,flush=True)
 # The fallback run injects enhancement-off on the supported VICE build.
 row=suite('pal',512,'fallback');results.append(row);print('PASS',row,flush=True)
 (B/'layer-ui-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=results),indent=2)+'\n')
if __name__=='__main__':main()
