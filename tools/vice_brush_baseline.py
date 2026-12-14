"""Measure the previous release on VICE without changing its assets."""
from brush_cache import pack,unpack

import hashlib,json,re,subprocess
from pathlib import Path
from vice_worker import VICE,DATA,B

def main():
    old=Path('/root/kawari-paint-v050-final/build');s=json.loads((old/'symbols.json').read_text());prg=old/'kawari-paint.prg';assert hashlib.sha256(prg.read_bytes()).hexdigest()=='386f8894160b070dd4afd254f484cbdf00b5ed6a1856e271a7b061837318d4ce'
    out=B/'increment-baseline-v050';out.mkdir(exist_ok=True);commands=[f'break ${s["ready"]:04x}',f'load "{prg}" 0','g $0810']
    def w(k,v):commands.append(f'> ${s[k]:04x} '+' '.join(f'{x:02x}' for x in v))
    def call(k):
        target=s['ready']-1;commands.extend([f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${s[k]:04x}'])
    raw=pack([[(3*x+5*y)&15 for x in range(48)] for y in range(43)])
    cache=out/'cache.bin';cache.write_bytes(raw);doc=out/'doc.bin';doc.write_bytes(bytes((i*13+i//160)&255 for i in range(32000)))
    commands.extend([f'bload "{cache}" 0 $e000',f'bload "{doc}" 0 $4000'])
    for k,v in [('brush_width',48),('brush_height',43),('brush_stride',24),('brush_key',0),('brush_valid',1),('tool',1),('foreground',9),('background',3)]:w(k,[v])
    call('sync_brush');call('upload');cases=[]
    for mode in (0,2):
        w('brush_mode',[mode])
        for x,y in ((150,100),(240,100),(273,181),(255,170)):
            w('buttons',[0]);w('pointer_x',[x&255,x>>8]);w('pointer_y',[y]);commands.append('stopwatch reset');call('brush_preview_show');commands.append('stopwatch');cases.append(('show',mode,x,y));call('brush_preview_hide')
            w('px',[x&255,x>>8]);w('py',[y]);w('buttons',[1]);w('ink',[9]);commands.append('stopwatch reset');call('stamp_brush');commands.append('stopwatch');cases.append(('stamp',mode,x,y))
    commands.append('quit');mon=out/'run.mon';mon.write_text('\n'.join(commands)+'\n')
    cmd=[VICE,'-default','-pal','-warp','+sound','-directory',DATA,'+reu','-VICIIfilter','0','-moncommands',str(mon),'-monlog','-monlogname',str(out/'monitor.log'),'-initbreak','ready','-limitcycles','100000000']
    (out/'monitor.log').unlink(missing_ok=True)
    with (out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=180)
    assert p.returncode==0;cycles=[int(c) for c in re.findall(r'Stopwatch:\s+(\d+)',(out/'monitor.log').read_text())];assert len(cases)==len(cycles)
    report={'version':'0.5.0','prg_sha256':hashlib.sha256(prg.read_bytes()).hexdigest(),'standard':'pal','reu_kb':0,'brush_cycles':[{'kind':kind,'mode':mode,'position':[x,y],'cycles':cycles[i]} for i,(kind,mode,x,y) in enumerate(cases)]}
    (B/'brush-baseline-v050.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
