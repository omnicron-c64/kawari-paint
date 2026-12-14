"""Monitor cycle measurements, using emulator cycles rather than warp time."""
import json,re,sys,hashlib
import vice_disk as d
B=d.B;S=d.S
def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
 r=d.Run('ui-timing','pal',False,512)
 path=r.out/'monitor.log'
 r.commands+=['logname "'+str(path)+'"','log on']
 for label in ('toggle_ui','toggle_ui'):
  r.commands.append('stopwatch reset');r.call(label);r.commands.append('stopwatch')
 r.write('ui_menu',[7]);r.commands.append('stopwatch reset');r.call('ui_menu_render');r.commands.append('stopwatch')
 r.commands.append('stopwatch reset');r.call('ui_close_menu');r.commands.append('stopwatch')
 r.commands+=['log off'];r.run()
 text=path.read_text();print(text[-9000:])
 values=list(map(int,re.findall(r'Stopwatch:\s+(\d+)',text)))
 assert len(values)==4,values
 baseline=B/'ui-timing-v0120.log'
 report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'standard':'pal','reu_kb':512,'unit':'emulated CPU cycles','cycles':dict(zip(('hide','show','menu_open','menu_close'),values))}
 if baseline.exists():
  old=list(map(int,re.findall(r'Stopwatch:\s+(\d+)',baseline.read_text())));assert len(old)==4
  report['baseline_prg_sha256']='8b0ffcca7cb4b24a26e7cd51e3171427736d6470b72f7677e975bc7fb0ca779d'
  report['baseline_log_sha256']=hashlib.sha256(baseline.read_bytes()).hexdigest()
  report['baseline_cycles']=dict(zip(report['cycles'],old))
  report['reduction_percent']={name:round(100*(1-new/previous),2) for name,new,previous in zip(report['cycles'],values,old)}
 (B/'ui-performance-v0121.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
