"""Required-REU milestone: explicit startup rejection and supported profiles."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[1]
def group(names):
    for name in names:
        print('START',name,flush=True)
        path=R/'build'/('validation-'+name+'.log')
        with path.open('w') as log:p=subprocess.run([sys.executable,str(R/'tools'/(name+'.py'))],stdout=log,stderr=subprocess.STDOUT,cwd=R,timeout=1500)
        print('PASS' if not p.returncode else 'FAIL',name,flush=True)
        if p.returncode:print(path.read_text()[-4000:],flush=True);raise RuntimeError(name)
if __name__=='__main__':
    groups=[['test_reu_kernel','test_reu_art','test_palette'],
            ['vice_reu_kernel','vice_worker','vice_kernal_context'],
            ['vice_geometry','vice_paths'],
            ['vice_ui','vice_creative','vice_increment'],
            ['vice_palette','vice_disk','vice_pointer_disk','vice_ui_disk']]
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs=[pool.submit(group,n) for n in groups]
        for job in jobs:job.result()
    print('ALL REQUIRED-REU VALIDATION PASSED',flush=True)
