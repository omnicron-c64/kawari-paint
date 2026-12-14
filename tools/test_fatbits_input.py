"""Execute the real FatBits keyboard code with C64 matrix/button wiring."""
from pathlib import Path
import hashlib,json
from py65.devices.mpu6502 import MPU
R=Path(__file__).resolve().parents[1];B=R/'build';S=json.loads((B/'symbols.json').read_text())
class Matrix:
 def __init__(self):
  self.ram=bytearray(65536);p=(B/'kawari-paint.prg').read_bytes();start=int.from_bytes(p[:2],'little');self.ram[start:start+len(p)-2]=p[2:]
  manifest=json.loads((B/'manifest.json').read_text())
  for load,run,size in [('extension_load','extension_run','extension_bytes'),('geometry_load','geometry_run','geometry_bytes'),('geometry_host_load','geometry_host_run','geometry_host_bytes'),('ui_events_load','ui_events_run','ui_events_bytes'),('creative_load','creative_run','creative_bytes'),('services_load','services_run','services_bytes')]:
   src=manifest[load];dst=manifest[run];n=manifest[size];self.ram[dst:dst+n]=self.ram[src:src+n]
  image=(B/'fatbits-module.bin').read_bytes();self.ram[0x8000:0x8000+len(image)]=image;self.keys={};self.button_mask=255
 def __getitem__(self,a):
  if a==0xdc00:return (self.ram[a]&self.ram[0xdc02])|(255^self.ram[0xdc02])
  if a==0xdc01:return self.keys.get(self.ram[0xdc00],255)&self.button_mask
  return self.ram[a]
 def __setitem__(self,a,v):self.ram[a]=v
 def set(self,k,v):self.ram[S[k]]=v
 def get(self,k):return self.ram[S[k]]
 def call(self,k,stop=None):
  self.ram[0x1fe]=0xfe;self.ram[0x1ff]=0xff;c=MPU(memory=self,pc=S[k]);c.sp=0xfd
  for _ in range(30000):
   if c.pc==(S[stop] if stop else 0xffff):return
   c.step()
  raise AssertionError('Input handler did not return')
def main():
 checks=[];m=Matrix();m.call('fb_module_entry','worker_stop');assert m.get('fb_key_old')==255
 checks.append('Entry latches held keyboard state before the first worker operation')
 m.set('buttons',0);m.set('input_mode',0);m.set('fb_exit_requested',0);m.keys={0xef:0xef};m.call('fb_keyboard');assert not m.get('fb_exit_requested') and m.get('fb_key_old')==255
 checks.append('Held activation M does not immediately exit FatBits')
 m.keys={};m.set('buttons',1);m.button_mask=0xef;m.call('fb_keyboard');assert m.get('fb_key_old')==255
 m.set('buttons',0);m.button_mask=255;m.call('fb_keyboard');assert m.get('fb_key_old')==0 and not m.get('fb_exit_requested')
 m.keys={0xef:0xef};m.call('fb_keyboard');assert m.get('fb_exit_requested')==1
 checks.append('Release followed by a new M press exits through the normal request flag')
 m.set('fb_key_old',0);m.set('fb_exit_requested',0);m.set('buttons',1);m.button_mask=0xef;m.keys={};m.call('fb_keyboard');assert not m.get('fb_exit_requested') and m.get('fb_key_old')==0
 checks.append('1351 left-button PB4 cannot masquerade as the M key')
 m.set('buttons',2);m.button_mask=0xfe;m.keys={0xdf:0x7f};m.set('pointer_y',0);m.call('fb_keyboard');assert not m.get('fb_exit_requested') and m.get('fb_key_old')==6
 checks.append('1351 right-button PB0 leaves comma picking available without false digits')
 m.set('input_mode',1);m.set('buttons',1);m.set('fb_key_old',0);m.keys={0xef:0xef};m.call('fb_keyboard');assert not m.get('fb_exit_requested') and m.get('fb_key_old')==0
 m.set('buttons',0);m.set('joy',0xfb);m.call('fb_keyboard');assert not m.get('fb_exit_requested') and m.get('fb_key_old')==0
 checks.append('Joystick fire/motion suppress interfering keyboard scans')
 m.call('fb_exit','worker_stop');assert m.get('old_key')==255
 m.set('buttons',0);m.set('worker_busy',0);m.set('preview_active',0);m.set('curve_stage',0);m.set('p_active',0);m.button_mask=255;m.keys={0xef:0xef};m.ram[0xdc02]=0xc0
 m.call('keyboard');assert m.get('old_key')==255 and m.get('key_selected')==15
 m.keys={};m.call('keyboard');assert m.get('old_key')==0
 m.keys={0xef:0xef};m.call('keyboard','fatbits_toggle');assert m.get('old_key')==15
 checks.append('Exit consumes its held key in the normal scanner; only release/new press reenters')
 for row,mask,tool in [(0xfb,4,0),(0xf7,128,3),(0xfb,2,4),(0xfb,16,6),(0xfd,64,7),(0xf7,16,1)]:
  for shifted in (False,True):
   m=Matrix();m.set('buttons',0);m.set('input_mode',0);m.set('fb_key_old',0);m.set('brush_valid',1)
   m.keys={row:255^mask}
   if shifted:m.keys[0xbf]=255^16
   m.call('fb_keyboard','fb_controls')
   expected={4:5,6:9,7:10}.get(tool,tool) if shifted else tool
   assert m.get('tool')==expected,(row,mask,shifted,m.get('tool'),expected)
 for row,mask,shifted,mode in [(0xfe,16,False,0),(0xfe,16,True,1),(0xfe,32,False,2)]:
  m=Matrix();m.set('buttons',0);m.set('input_mode',0);m.set('fb_key_old',0);m.keys={row:255^mask}
  if shifted:m.keys[0xbf]=239
  m.call('fb_keyboard','fb_controls');assert m.get('brush_mode')==mode
 for x,y,tool in [(282,52,3),(282,75,4),(298,84,5),(302,75,6),(318,84,9),(282,87,7),(298,96,10),(312,29,1)]:
  m=Matrix();m.set('brush_valid',1);m.set('pointer_x',x&255);m.ram[S['pointer_x']+1]=1;m.set('pointer_y',y)
  m.call('fb_tool_click','fb_controls');assert m.get('tool')==tool,(x,y,m.get('tool'),tool)
 for row,mask,target in [(0x7f,4,'cycle_toggle'),(0xfe,64,'shade_toggle')]:
  m=Matrix();m.set('buttons',0);m.set('input_mode',0);m.set('fb_key_old',0);m.keys={row:255^mask};m.call('fb_keyboard',target)
  m=Matrix();m.set('buttons',0);m.set('old_key',0);m.ram[0xdc02]=0xc0;m.keys={row:255^mask};m.call('keyboard',target)
 m=Matrix();m.set('buttons',0);m.set('fb_key_old',0);m.keys={0xfe:191,0xbf:239};m.call('fb_keyboard');assert m.get('shade_mode')==0
 checks.append('Actual tool/filled keys, F1-F3 modes, Control cycling, F5 Shade, Shift-F5 exclusion, and diagonal/custom-brush targets select the intended operations')
 report=dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),passed=len(checks),checks=checks)
 (B/'fatbits-input-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
