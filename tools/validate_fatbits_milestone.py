"""Run independent v0.16 VICE groups, never mixing report hashes."""
import concurrent.futures,subprocess,sys,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=R/'build'
GROUPS={
 'fatbits':['vice_fatbits.py'],
 'brush-storage':['vice_brush_storage.py'],
 'zoom-tools':['vice_fatbits_tools.py'],
 'modules':['vice_ui_modules.py','vice_layer_ui.py'],
 'kernel':['vice_reu_kernel.py','vice_worker.py'],
 'palette':['vice_palette.py'],
 'ranges':['vice_ranges.py'],
 'interface':['vice_ui.py','vice_creative.py'],
 'drawing':['vice_geometry.py','vice_paths.py','vice_increment.py'],
 'project':['vice_layers.py','vice_layers.py --jiffy','vice_project_compat.py'],
 'layers':['vice_layer_workflow.py'],
}
def group(name):
 with (B/('fatbits-validation-'+name+'.log')).open('w') as out:
  for command in GROUPS[name]:
   out.write('RUN '+command+'\n');out.flush()
   subprocess.run([sys.executable,str(R/'tools'/command.split()[0]),*command.split()[1:]],cwd=R,stdout=out,stderr=subprocess.STDOUT,check=True)
 print('PASS GROUP',name,flush=True)
def verify():
 expected={'brush-storage-vice-results.json':6,'reu-kernel-vice-results.json':20,'worker-vice-results.json':4,'layers-vice-results.json':2,'layers-jiffy-vice-results.json':2,'layer-workflow-vice-results.json':6,'palette-vice-results.json':4,'geometry-vice-results.json':4,'path-vice-results.json':6,'ui-vice-results.json':4,'creative-vice-results.json':6,'increment-vice-results.json':4,'project-compat-vice-results.json':4,'layer-ui-vice-results.json':3,'ui-modules-vice-results.json':2,'fatbits-vice-results.json':7,'fatbits-tools-vice-results.json':2,'ranges-vice-results.json':5}
 sha=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest()
 for name,count in expected.items():
  report=json.loads((B/name).read_text());assert report['prg_sha256']==sha and len(report['runs'])==count and all(r['passed'] for r in report['runs']),name
 assert sum(r.get('exact_panes',0) for r in json.loads((B/'fatbits-vice-results.json').read_text())['runs'])==52
 assert sum(r.get('exact_panes',0) for r in json.loads((B/'fatbits-tools-vice-results.json').read_text())['runs'])==116
 print('PASS VERIFY',len(expected),'VICE reports;',sum(expected.values()),'profiles;',sha,flush=True)
def main():
 required=('kawari-paint.prg','kawari-paint.d64','symbols.json','ui.bin','pointer.bin','brush-labels.bin','chrome.bin','palette-module.bin','palette-editor.bin','ui-module.bin','fatbits-module.bin','worker.bin','worker-symbols.json')
 missing=[name for name in required if not (B/name).is_file()]
 if missing:raise SystemExit('Missing generated test assets: '+', '.join(missing))
 if '--verify-only' in sys.argv:verify();return
 failures=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
  futures={pool.submit(group,k):k for k in GROUPS}
  for f in concurrent.futures.as_completed(futures):
   try:f.result()
   except Exception as e:failures.append(futures[f]);print('FAIL GROUP',futures[f],str(e),flush=True)
 if failures:raise SystemExit('Failed: '+', '.join(failures))
 verify()
if __name__=='__main__':main()
