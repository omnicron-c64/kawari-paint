"""Run bounded native regression groups against one frozen PRG."""
from pathlib import Path
import concurrent.futures,subprocess,sys
R=Path(__file__).resolve().parents[1]
FILES=('test_layers.py','test_project_format.py','test_palette.py','test_zoom_worker.py','test_fatbits_input.py','test_fatbits_tools.py','test_ranges.py')
def one(name):
 with (R/'build'/('native-final-'+name+'.log')).open('w') as log:subprocess.run([sys.executable,str(R/'tools'/name)],cwd=R,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('PASS NATIVE',name,flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(one,FILES))
