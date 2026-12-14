"""Generate a documentation image with shipped palette and native zoom tools."""
import hashlib,json
import vice_fatbits as f
from vice_fatbits_tools import mouse
from test_fatbits_tools import oracle
from project_format import Project,encode
from brush_cache import pack

def main():
 f.d.VICE='/root/kawari-vice-color/src/x64sc';f.d.DATA='/root/kawari-vice-color/data'
 rgb=(f.B/'palette-default.bin').read_bytes();p=Project(active=1,visible=3,palette=bytes(rgb[4*i+c] for i in range(16) for c in range(3)),foreground=2)
 f.apply(p,oracle(10,(152,92),(168,108)),6)
 r=f.d.Run('fatbits-demo-pal','pal',False,512,[('DEMO.KWP',0x81,encode(p))]);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2');r.name('DEMO');r.call('load_file')
 rows=[[0,2,0],[2,7,2],[0,2,0]];cache=pack(rows);path=r.out/'brush.bin';path.write_bytes(cache);r.commands.append(f'bload "{path}" 0 $e000')
 for k,v in [('brush_width',3),('brush_height',3),('brush_stride',2),('brush_valid',1),('brush_key',0),('brush_mode',0),('ui_custom_selected',1),('tool',1),('fb_initialized',1),('fb_origin_x',146),('fb_origin_y',85),('fb_scale',4),('fb_grid',1)]:f.w(r,k,v)
 r.call('sync_brush');r.commands.append(f'break ${f.S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2');f.wait(r)
 f.w(r,'tool',6);mouse(r,14,15,0);mouse(r,14,15,1);mouse(r,24,15,1);mouse(r,24,15,0)
 # Generated documentation fixture; exact rasters are covered by the tool suite.
 f.capture(r,'demo');r.run()
 (r.out/'demo.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((f.B/'kawari-paint.prg').read_bytes()).hexdigest(),generated_artwork=True,physical_tc64_tested=False,scope='Documentation screenshot of native custom-brush circle in FatBits, using the shipped default palette'),indent=2)+'\n')
if __name__=='__main__':main()
