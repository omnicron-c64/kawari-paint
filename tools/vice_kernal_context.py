"""Fault-inject resident page-$02 data, then exercise real KERNAL disk I/O."""

import hashlib,json
from pathlib import Path
from vice_disk import Run,B,PIXELS,PALETTE
from native_format import encode

def suite(reu):
    r=Run('review-kernal-context-'+str(reu),reu=reu)
    r.seed();poison=bytes((i*73+91)&255 for i in range(256));path=r.out/'resident-page.bin';path.write_bytes(poison)
    r.commands.append(f'bload "{path}" 0 $0200');r.name('CONTEXT');r.call('save_file');r.status('save-status.bin');r.dump('page-after-save.bin',0x200,0x2ff)
    blank=r.out/'blank.bin';blank.write_bytes(bytes(32000));r.commands.append(f'bload "{blank}" 0 $4000')
    r.call('load_file');r.status('load-status.bin');r.dump('restored-art.bin');r.dump('page-after-load.bin',0x200,0x2ff)
    files=r.run();r.check_status('save-status.bin');r.check_status('load-status.bin')
    assert (r.out/'restored-art.bin').read_bytes()==PIXELS
    assert (r.out/'page-after-save.bin').read_bytes()==poison and (r.out/'page-after-load.bin').read_bytes()==poison
    assert files['CONTEXT.KWP']['data']==encode(PIXELS,PALETTE,5,9)
    result=dict(reu_kb=reu,passed=True,system_variable_page_independent=True,resident_page_restored=True,artwork_palette_exact=True)
    print('PASS KERNAL context',result,flush=True);return result

def main():
    runs=[suite(k) for k in (512,16384)]
    report=dict(runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs,scope='Actual KERNAL save/load after replacing every page-$02 byte; native resident data is restored exactly after each handoff')
    (B/'kernal-context-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
