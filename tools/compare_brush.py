"""Compare identical brush phases against the retained v0.5.0 VICE binary."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'
def main():
    old=json.loads((B/'brush-baseline-v050.json').read_text());new=json.loads((B/'increment-vice-results.json').read_text());sha=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest()
    assert old['prg_sha256']=='386f8894160b070dd4afd254f484cbdf00b5ed6a1856e271a7b061837318d4ce' and new['prg_sha256']==sha
    assert all(r['passed'] for r in new['runs']);run=next(r for r in new['runs'] if r['standard']=='pal' and r['reu_kb']==0)
    rows=[];checks=[]
    for before in old['brush_cycles']:
        if before['position']==[150,100]:continue
        after=next(r for r in run['brush_cycles'] if r['mode']==before['mode'] and r['position']==before['position'] and r['case'].endswith(before['kind']))
        if before['kind']=='show':assert after['cycles']*10<before['cycles'],(before,after)
        rows.append({'kind':before['kind'],'mode':before['mode'],'position':before['position'],'before_cycles':before['cycles'],'after_cycles':after['cycles'],'speedup':round(before['cycles']/after['cycles'],2)})
        checks.append(f"{before['kind']} mode {before['mode']} at {before['position']}: {before['cycles']} -> {after['cycles']} emulated CPU cycles")
    assert len(rows)==12
    result={'prg_sha256':sha,'passed':len(checks),'checks':checks,'baseline_prg_sha256':old['prg_sha256'],'standard':'pal','reu_kb':0,'brush_size':[48,43],'comparisons':rows,'scope':'VICE stopwatch for individual draw/stamp phases; restore, input and physical FPGA timing are separate'}
    (B/'brush-performance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
