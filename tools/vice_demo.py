"""Capture a small native-tool demonstration; no external artwork is loaded."""

import json,subprocess,math,hashlib
from pathlib import Path
from vice_worker import Run,B,S
r=Run('pal',128,'demo-setup');r.out=B/'creative-demo';r.out.mkdir(exist_ok=True);r.count=0;r.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810']
def w(k,v):r.write(k,[v&255,v>>8] if k.endswith('_x') else [v])
for color,a,b,c in [(3,(25,155),(120,12),(245,125)),(7,(45,158),(165,35),(260,145))]:
 w('tool',11);w('ink',color)
 for name,p in [('anchor',a),('curve_control',b),('end',c)]:w(name+'_x',p[0]);w(name+'_y',p[1])
 w('curve_cache_valid',0);r.call('draw_curve')
w('tool',12);w('air_nozzle',3);w('air_density',3);w('pen_radius',0)
for color,x0,y0 in [(6,50,90),(14,80,90)]:
 w('foreground',color)
 for i in range(45):
  w('pointer_x',x0+3*i);w('pointer_y',y0+round(14*math.sin(i/9)));w('buttons',1);r.call('dispatch')
 w('buttons',0);r.call('dispatch')
def point(p,button):
 w('pointer_x',p[0]);w('pointer_y',p[1]);w('buttons',button);r.call('dispatch')
for tool,color,points in [(14,5,[(40,145),(55,90),(95,65),(135,95),(105,150),(65,160)]),(13,7,[(165,75),(250,85),(260,140),(210,160),(165,125)]),(15,2,[(120,135),(125,110),(145,95),(165,110),(160,135),(140,145)])]:
 w('tool',tool);w('foreground',color)
 for p in points:
  point(p,1)
  if tool!=15:point(p,0)
 if tool==15:point(points[-1],0)
 else:point(points[-1],2);point(points[-1],0)
r.call('render_status');w('pointer_x',230);w('pointer_y',110);r.call('cursor');r.call('frame_wait');r.call('frame_wait');r.commands += [f'screenshot "{r.out/"demo.png"}" 2','quit'];mon=r.out/'run.mon';mon.write_text('\n'.join(r.commands)+'\n')
cmd=['/root/kawari-vice-color/src/x64sc','-default','-pal','-warp','+sound','-directory','/root/kawari-vice-color/data','-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-reu','-reusize','128','-limitcycles','150000000']
with (r.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=120)
assert p.returncode==0
(r.out/'capture.json').write_text(json.dumps({'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'source':'native curves, airbrush, polygon, filled freehand and enhanced pointer; no imported artwork'},indent=2)+'\n')
print('Captured native drawing tools demo',flush=True)
