"""Kawari VICE range editor, cycling, gradients, layered files and FatBits."""
import copy,hashlib,json
from pathlib import Path
import vice_fatbits as f
import vice_layers as v
from vice_fatbits_tools import mouse,refresh,records,check_records
from project_format import encode,decode,crc16
from disk_image import make_disk,extract
from brush_cache import pack
from test_palette import expected as yuv_expected
from test_fatbits_tools import oracle
B=f.B;S=f.S;d=f.d

def setting_bytes(p):return bytes((p.range_index,p.gradient_mode,p.shade_mode,int(p.cycling)))+p.ranges
def hardware(r,name):
 v.hook(r,['LDA #$20','STA $d03f','LDA #0','STA $d035','STA $d03a','LDX #0',
  'rgb: TXA','CLC','ADC #$40','STA $d039','LDA $d03b','STA $c900,X','INX','CPX #64','BNE rgb',
  'LDX #0','yuv: TXA','CLC','ADC #$a0','STA $d039','LDA $d03b','STA $c940,X','INX','CPX #48','BNE yuv','LDA #0','STA $d03f'])
 r.dump(name+'.bin',0xc900,0xc96f)

def normal(standard,kb,jiffy=False):
 d.EXTRA_ARGS=['-kernal','/root/kawari-paint-test-roms/JiffyDOS_C64.bin','-dos1541','/root/kawari-paint-test-roms/JiffyDOS_C1541.bin'] if jiffy else []
 p=v.fixture();original=copy.deepcopy(p);bad=bytearray(encode(p));bad[160:184]=b'PCR1'+bytes((0,0,0,0))+bytes((2,7,0,0))*4;bad[-2:]=crc16(bad[:-2]).to_bytes(2,'little')
 r=d.Run('ranges-'+standard+('-jiffy' if jiffy else ''),standard,jiffy,kb,[('INPUT.KWP',0x81,encode(p))]);r.name('INPUT');r.call('load_file');r.status('load.bin')
 cache=pack([[1,0,2],[3,4,5]]);path=r.out/'brush.bin';path.write_bytes(cache);r.commands.append(f'bload "{path}" 0 $e000')
 for k,val in [('brush_width',3),('brush_height',2),('brush_stride',2),('brush_valid',1),('brush_key',0)]:f.w(r,k,val)
 r.call('sync_brush');r.call('snapshot')
 r.commands.append(f'break ${S["pal_loop"]:04x}');r.call('palette_editor');r.commands.append('disable 2')
 for x,y,slot in [(84,152,None),(140,152,2),(170,152,7),(210,152,None),(142,166,None),(80,180,None),(152,180,None),(190,180,None)]:
  if slot is not None:f.w(r,'pal_slot',slot)
  f.w(r,'pointer_x',x);f.w(r,'pointer_y',y);f.w(r,'pal_held',0);r.call('pe_click')
 r.dump('black.bin',S['pal_black'],S['pal_black']);r.dump('config-ui.bin',S['range_config'],S['range_config']+19)
 r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/range-editor.png" 2');r.call('pal_accept_key')
 r.dump('undo-after-ui.bin',S['undo_count'],S['undo_count']+1);r.dump('brush-after-ui.bin',0xe000,0xe7ff)
 for _ in range(7):r.call('cycle_tick')
 hardware(r,'cycled');r.call('build_file_header');r.dump('canonical-rgb.bin',0xc810,0xc83f);r.call('cycle_suspend');hardware(r,'base')
 dest=r.out/'result.d64';dest.write_bytes(make_disk([]));r.commands.append(f'attach "{dest}" 8');r.name('RANGES');r.call('save_file');r.status('save.bin')
 # A real normal-view gradient gesture commits against the active layer.
 for k,val in [('tool',5),('anchor_x',250),('anchor_y',80),('end_x',270),('end_y',88),('ink',12)]:
  r.write(k,list(val.to_bytes(2,'little')) if k.endswith('_x') else [val])
 r.call('snapshot');r.call('draw_shape');r.call('layer_refresh');r.name('ART');r.call('save_file');r.status('art-save.bin')
 r.call('undo');r.dump('before-bad-undo.bin',S['undo_count'],S['undo_count']+1)
 bad_disk=r.out/'bad.d64';crc_project=copy.deepcopy(original);crc_project.range_index=3;crc_project.gradient_mode=1;crc_bad=bytearray(encode(crc_project));crc_bad[-1]^=1
 bad_disk.write_bytes(make_disk([('BAD.KWP',0x81,bytes(bad)),('CRC.KWP',0x81,bytes(crc_bad))]));r.commands.append(f'attach "{bad_disk}" 8');r.name('BAD');r.call('load_file');r.status('bad-status.bin');r.name('CRC');r.call('load_file');r.status('crc-status.bin');r.dump('after-bad-undo.bin',S['undo_count'],S['undo_count']+1)
 r.commands.append(f'attach "{dest}" 8');r.name('AFTERBAD');r.call('save_file');r.status('after-save.bin');r.dump('brush-final.bin',0xe000,0xe7ff);r.run()
 for name in ('load.bin','save.bin','art-save.bin','after-save.bin'):r.check_status(name)
 r.check_status('bad-status.bin',4);r.check_status('crc-status.bin',6)
 palette=bytearray(p.palette);black=(r.out/'black.bin').read_bytes()[0]
 for i in range(6):palette[(2+i)*3:(3+i)*3]=bytes((a*(5-i)+b*i+2)//5 for a,b in zip(p.palette[6:9],p.palette[21:24]))
 p.palette=bytes(palette);p.yuv=bytes(v for v in p.yuv)
 yy=bytearray(p.yuv)
 for slot in range(2,8):
  for channel,value in enumerate(yuv_expected(p.palette[3*slot:3*slot+3],black)):yy[channel*16+slot]=value
 p.yuv=bytes(yy);p.range_index=1;p.gradient_mode=2;p.ranges=bytes((0,15,6,0,2,7,7,1,0,15,6,0,0,15,6,0));p.cycling=True
 assert (r.out/'config-ui.bin').read_bytes()==setting_bytes(p)
 assert (r.out/'canonical-rgb.bin').read_bytes()==p.palette
 files=extract(dest.read_bytes());q=decode(files['RANGES.KWP']['data']);assert q==p,('settings/project mismatch',standard,jiffy)
 painted=copy.deepcopy(p)
 for y in range(80,89):f.apply(painted,[(x,y) for x in range(250,271)],2+(y-80)*5//8)
 assert decode(files['ART.KWP']['data'])==painted
 assert decode(files['AFTERBAD.KWP']['data'])==p
 assert (r.out/'before-bad-undo.bin').read_bytes()==(r.out/'after-bad-undo.bin').read_bytes()
 assert (r.out/'brush-final.bin').read_bytes()==(r.out/'brush-after-ui.bin').read_bytes()==cache
 assert int.from_bytes((r.out/'undo-after-ui.bin').read_bytes(),'little')==1
 base=(r.out/'base.bin').read_bytes();cycled=(r.out/'cycled.bin').read_bytes()
 for slot in range(16):
  source=2+(slot-2+1)%6 if 2<=slot<=7 else slot
  assert cycled[4*slot:4*slot+3]==p.palette[source*3:source*3+3]
  assert base[4*slot:4*slot+3]==p.palette[slot*3:slot*3+3]
  for c in range(3):assert cycled[64+c*16+slot]==p.yuv[c*16+source] and base[64+c*16+slot]==p.yuv[c*16+slot]
 return dict(standard=standard,reu_kb=kb,jiffydos=jiffy,passed=True,checks=['Mouse range controls, Spread RGB/YUV and editor accepts','Canonical palette survives non-destructive reverse cycling','Four-layer PCR1 project save/load and active-only gradient/undo','Invalid range header rejected without losing settings, layers, palette, brush or history'])

def zoom(standard,kb,scale):
 d.EXTRA_ARGS=[];p=v.fixture();p.pixels[1]=bytes(32000);p.masks[1]=bytes(8000);p.gradient_mode=1 if scale==4 else 2;p.ranges=bytes((2,7,2,0))*4
 r=d.Run('ranges-zoom-'+standard,standard,False,kb,[('INPUT.KWP',0x81,encode(p))]);r.call('frame_wait');r.call('frame_wait');r.commands.append(f'screenshot "{r.out}/calibration.png" 2');r.name('INPUT');r.call('load_file')
 for k,val in [('fb_initialized',1),('fb_origin_x',250),('fb_origin_y',70),('fb_scale',scale),('fb_grid',1)]:f.w(r,k,val)
 r.commands.append(f'break ${S["fb_loop"]:04x}');r.call('fatbits_toggle');r.commands.append('disable 2');f.wait(r);f.w(r,'tool',10)
 b=(20,23) if scale==4 else (12,15);mouse(r,2,3,0,scale);mouse(r,2,3,1,scale);mouse(r,*b,1,scale);records(r,'preview',(3,));mouse(r,0,0,0,scale)
 points=oracle(10,(252,73),(250+b[0],70+b[1]));axis=p.gradient_mode-1;lo=min(a[axis] for a in points);hi=max(a[axis] for a in points)
 for point in points:f.apply(p,[point],2+(point[axis]-lo)*5//max(1,hi-lo))
 records(r,'gradient');f.capture(r,'gradient');gradient=copy.deepcopy(p)
 f.w(r,'gradient_mode',0);f.w(r,'shade_mode',1);f.w(r,'tool',0);x=(2+b[0])//2;y=(3+b[1])//2
 mouse(r,x,y,1,scale);mouse(r,x,y,0,scale);packed=p.pixels[1][(70+y)*160+(250+x)//2];old=(packed>>(0 if (250+x)&1 else 4))&15;f.apply(p,[(250+x,70+y)],min(7,old+1));records(r,'shade');f.capture(r,'shade')
 r.call('fb_undo');refresh(r);f.capture(r,'undo-shade');records(r,'undo-shade')
 f.w(r,'fb_exit_requested',1);r.call('fb_loop');r.run()
 blank=copy.deepcopy(gradient);blank.pixels[1]=bytes(32000);blank.masks[1]=bytes(8000);check_records(r,'preview',blank,(3,));check_records(r,'gradient',gradient);check_records(r,'shade',p);check_records(r,'undo-shade',gradient)
 for name,q in [('gradient',gradient),('shade',p),('undo-shade',gradient)]:f.check_frame(r,name,q)
 return dict(standard=standard,reu_kb=kb,scale=scale,passed=True,exact_panes=6,checks=['Layer-only zoom ellipse gradients and exact clean previews','Shade shifts covered indices and undo preserves range settings','Exact reference/grid/zoom projections after gradient, Shade and undo'])

def main():
 d.RUN_TIMEOUT=600
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data';runs=[]
 for s,k,j in [('pal',512,False),('ntsc',16384,False),('pal',512,True)]:row=normal(s,k,j);runs.append(row);print('PASS',row,flush=True)
 for s,k,z in [('pal',512,4),('ntsc',16384,8)]:row=zoom(s,k,z);runs.append(row);print('PASS',row,flush=True)
 (B/'ranges-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs),indent=2)+'\n')
if __name__=='__main__':main()
