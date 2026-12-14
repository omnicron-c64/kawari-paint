"""Documentation capture of the shipped palette/range UI on Kawari VICE."""
import hashlib,json
import vice_fatbits as f
from project_format import Project,encode

def main():
 f.d.VICE='/root/kawari-vice-color/src/x64sc';f.d.DATA='/root/kawari-vice-color/data'
 rgb=(f.B/'palette-default.bin').read_bytes();p=Project(active=1,visible=3,palette=bytes(rgb[4*i+c] for i in range(16) for c in range(3)))
 for y in range(30,150):
  for x in range(12,125):
   if (x//8+y//8)%2:f.apply(p,[(x,y)],6 if x<65 else 14)
 r=f.d.Run('ranges-demo-pal','pal',False,512,[('DEMO.KWP',0x81,encode(p))]);r.name('DEMO');r.call('load_file')
 r.commands.append(f'break ${f.S["pal_loop"]:04x}');r.call('palette_editor');r.commands.append('disable 2')
 for x,y,slot in [(140,152,2),(170,152,7),(210,152,None),(110,166,None),(80,180,None)]:
  if slot is not None:f.w(r,'pal_slot',slot)
  f.w(r,'pointer_x',x);f.w(r,'pointer_y',y);f.w(r,'pal_held',0);r.call('pe_click')
 f.w(r,'pointer_x',245);f.w(r,'pointer_y',62);r.call('cursor');r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/ranges-demo.png" 2');r.run()
 (r.out/'demo.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((f.B/'kawari-paint.prg').read_bytes()).hexdigest(),generated_artwork=True,physical_tc64_tested=False,scope='Documentation capture using shipped RGB palette, Spread and range controls'),indent=2)+'\n')
if __name__=='__main__':main()
