"""Run independent v0.12 validation groups; all reports must match this PRG."""
import argparse,concurrent.futures,hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'
GROUPS={
 'native':['test_project_format.py','test_layers.py','test_palette.py'],
 'kernel':['vice_reu_kernel.py','vice_worker.py'],
 'stock':['vice_layers.py'],
 'jiffy':['vice_layers.py --jiffy'],
 'workflow':['vice_layer_workflow.py'],
 'compat':['vice_project_compat.py'],
 'drawing':['vice_geometry.py','vice_paths.py','vice_increment.py'],
 'interface':['vice_palette.py','vice_ui.py','vice_creative.py'],
}
def group(name):
 path=B/('layer-validation-'+name+'.log')
 with path.open('w') as log:
  for command in GROUPS[name]:
   log.write('RUN '+command+'\n');log.flush()
   subprocess.run([sys.executable,str(ROOT/'tools'/command.split()[0]),*command.split()[1:]],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('PASS GROUP',name,flush=True)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--group',choices=GROUPS);args=parser.parse_args()
 if args.group:group(args.group);return
 failures=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures={pool.submit(group,n):n for n in GROUPS}
  for f in concurrent.futures.as_completed(futures):
   try:f.result()
   except Exception as e:failures.append(futures[f]);print('FAIL GROUP',futures[f],str(e),flush=True)
 if failures:raise SystemExit('Failed groups: '+', '.join(failures))
if __name__=='__main__':main()
