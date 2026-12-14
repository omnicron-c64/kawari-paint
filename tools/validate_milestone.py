from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys,json,time
root=Path(__file__).resolve().parents[1]
def group(names):
 for name in names:
  print('START',name,flush=True)
  with (root/'build'/('validation-'+name+'.log')).open('w') as log:
   p=subprocess.run([sys.executable,str(root/'tools'/(name+'.py'))],stdout=log,stderr=subprocess.STDOUT,cwd=root,timeout=1200)
  print('PASS' if p.returncode==0 else 'FAIL',name,flush=True)
  if p.returncode:print((root/'build'/('validation-'+name+'.log')).read_text()[-4000:],flush=True);raise RuntimeError(name)
 return True
if __name__=='__main__':
 groups=[['test_palette','test_review','test_paths','test_creative','test','test_worker','test_tools','test_increment','test_ui'],
         ['test_geometry','vice_paths'],
         ['vice_review','vice_ui','vice_creative','vice_pointer_disk','vice_ui_disk','vice_kernal_context'],
         ['vice_geometry','vice_increment','compare_brush'],
         ['vice_palette','vice_smoke','vice_worker','vice_disk']]
 with ThreadPoolExecutor(max_workers=5) as pool:
  jobs=[pool.submit(group,names) for names in groups]
  for job in jobs:job.result()
 print('ALL VALIDATION PASSED',flush=True)
