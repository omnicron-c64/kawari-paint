"""Bundle current sources and emulator inputs without private hardware backups."""

import hashlib,json,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'
manifest=json.loads((B/'manifest.json').read_text())
assert hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest()==manifest['sha256']
files=[]
for folder in ('src','tools'):
    files += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and not p.name.startswith(('tc64','upgrade_tc64'))]
names=['manifest.json','symbols.json','kawari-paint.prg','kawari-paint.d64','ui.bin','worker.bin','worker-symbols.json','chrome.bin','pointer.bin','module-tables.inc','palette-module.bin','project-module.bin','resident-equates.inc','compositor-symbols.json','zero56.bin','zero256.bin','zero16.bin','zero40.bin','palette-default.bin','palette-gamma.bin','palette-atan.bin','brush-labels.bin','ui-data.inc','ui-actions.inc','ui-tables.inc','tables.inc','font3x5.bin','blank.bin','brush-baseline-v050.json','KPM7.KPM','KPM8.KPM','brush-module.bin','palette-editor.bin','ui-module.bin','fatbits-module.bin','zoom-worker.bin','zoom-worker-symbols.json','module-abi.inc']
files += [B/x for x in names]+list(B.glob('extra-strings-*.bin'))
with tarfile.open(B/('vice-v'+manifest['version'].replace('.','')+'-source.tar.gz'),'w:gz') as archive:
    for p in files:archive.add(p,arcname=p.relative_to(ROOT).as_posix())
print(manifest['sha256'],len(files),'files')
