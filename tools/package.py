"""Seal a milestone only when all required reports identify the current PRG."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'

def main():
    manifest=json.loads((B/'manifest.json').read_text());version=manifest['version']
    sha=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest();assert manifest['sha256']==sha
    reports=['test-results.json','worker-test-results.json','vice-results.json','worker-vice-results.json','disk-results.json']
    if version not in ('0.4.0',):reports.append('tools-test-results.json')
    if version in ('0.5.0','0.5.1','0.6.0','0.7.0','0.8.0','0.9.0','0.10.0'):reports += ['geometry-test-results.json','geometry-vice-results.json']
    if version in ('0.5.1','0.6.0','0.7.0','0.8.0','0.9.0','0.10.0'):reports += ['increment-test-results.json','increment-vice-results.json','brush-performance.json']
    if version in ('0.6.0','0.7.0','0.8.0','0.9.0','0.10.0'):reports += ['ui-test-results.json','ui-vice-results.json','ui-disk-results.json']
    if version in ('0.7.0','0.8.0','0.9.0','0.10.0'):reports += ['creative-test-results.json','creative-vice-results.json','pointer-disk-results.json']
    if version in ('0.8.0','0.9.0','0.10.0'):reports += ['path-test-results.json','path-vice-results.json']
    if version in ('0.9.0','0.10.0'):reports += ['review-test-results.json','review-vice-results.json','kernal-context-results.json']
    if version=='0.10.0':reports += ['palette-test-results.json','palette-vice-results.json']
    if version=='0.11.0':
        reports=['reu-kernel-test-results.json','reu-art-test-results.json','palette-test-results.json',
                 'reu-kernel-vice-results.json','worker-vice-results.json','kernal-context-results.json',
                 'geometry-vice-results.json','path-vice-results.json','ui-vice-results.json',
                 'creative-vice-results.json','increment-vice-results.json','palette-vice-results.json',
                 'disk-results.json','pointer-disk-results.json','ui-disk-results.json']
    if version=='0.12.0':
        reports=['layers-test-results.json','project-format-test-results.json','palette-test-results.json',
                 'reu-kernel-vice-results.json','worker-vice-results.json','layers-vice-results.json',
                 'layers-jiffy-vice-results.json','layer-workflow-vice-results.json','palette-vice-results.json',
                 'geometry-vice-results.json','path-vice-results.json','ui-vice-results.json',
                 'creative-vice-results.json','increment-vice-results.json','project-compat-vice-results.json']
    if version=='0.12.1':
        reports=['layers-test-results.json','project-format-test-results.json','palette-test-results.json',
                 'ui-vice-results.json','layer-ui-vice-results.json','layer-workflow-vice-results.json','palette-vice-results.json']
    if version in ('0.13.0','0.14.0','0.15.0','0.16.0'):reports=['layers-test-results.json', 'project-format-test-results.json', 'palette-test-results.json', 'zoom-worker-test-results.json', 'reu-kernel-vice-results.json', 'worker-vice-results.json', 'layers-vice-results.json', 'layers-jiffy-vice-results.json', 'layer-workflow-vice-results.json', 'palette-vice-results.json', 'geometry-vice-results.json', 'path-vice-results.json', 'ui-vice-results.json', 'creative-vice-results.json', 'increment-vice-results.json', 'project-compat-vice-results.json', 'layer-ui-vice-results.json', 'ui-modules-vice-results.json', 'fatbits-vice-results.json','fatbits-input-test-results.json']
    if version in ('0.14.0','0.15.0','0.16.0'):reports += ['fatbits-tools-test-results.json','fatbits-tools-vice-results.json']
    if version in ('0.15.0','0.16.0'):reports += ['ranges-test-results.json','ranges-vice-results.json']
    if version=='0.16.0':reports += ['brush-storage-test-results.json','brush-format-test-results.json','brush-storage-vice-results.json']
    checks={}
    for name in reports:
        data=json.loads((B/name).read_text());assert data['prg_sha256']==sha,f'{name} belongs to another build'
        if 'runs' in data:
            assert data['runs'] and all(run['passed'] for run in data['runs']),name
            checks[name]=len(data['runs'])
        else:
            assert data['passed']==len(data['checks']) and data['passed']>0,name
            checks[name]=data['passed']
    if version=='0.11.0':
        expected_counts={'reu-kernel-test-results.json':7,'reu-art-test-results.json':8,'palette-test-results.json':4,
                         'reu-kernel-vice-results.json':20,'worker-vice-results.json':4,'kernal-context-results.json':2,
                         'geometry-vice-results.json':4,'path-vice-results.json':6,'ui-vice-results.json':4,
                         'creative-vice-results.json':6,'increment-vice-results.json':4,'palette-vice-results.json':4,
                         'disk-results.json':6,'pointer-disk-results.json':2,'ui-disk-results.json':1}
        assert checks==expected_counts
    elif version=='0.12.0':
        assert checks=={'layers-test-results.json':10,'project-format-test-results.json':7,'palette-test-results.json':4,
                       'reu-kernel-vice-results.json':20,'worker-vice-results.json':4,'layers-vice-results.json':2,
                       'layers-jiffy-vice-results.json':2,'layer-workflow-vice-results.json':6,'palette-vice-results.json':4,
                       'geometry-vice-results.json':4,'path-vice-results.json':6,'ui-vice-results.json':4,
                       'creative-vice-results.json':6,'increment-vice-results.json':4,'project-compat-vice-results.json':4}
    elif version=='0.12.1':
        assert checks=={'layers-test-results.json':10,'project-format-test-results.json':7,'palette-test-results.json':4,
                       'ui-vice-results.json':4,'layer-ui-vice-results.json':3,'layer-workflow-vice-results.json':6,'palette-vice-results.json':4}
    elif version in ('0.13.0','0.14.0','0.15.0','0.16.0'):
        expected={'layers-test-results.json': 10, 'project-format-test-results.json': 7, 'palette-test-results.json': 4, 'zoom-worker-test-results.json': 6, 'reu-kernel-vice-results.json': 20, 'worker-vice-results.json': 4, 'layers-vice-results.json': 2, 'layers-jiffy-vice-results.json': 2, 'layer-workflow-vice-results.json': 6, 'palette-vice-results.json': 4, 'geometry-vice-results.json': 4, 'path-vice-results.json': 6, 'ui-vice-results.json': 4, 'creative-vice-results.json': 6, 'increment-vice-results.json': 4, 'project-compat-vice-results.json': 4, 'layer-ui-vice-results.json': 3, 'ui-modules-vice-results.json': 2, 'fatbits-vice-results.json': 7,'fatbits-input-test-results.json':7}
        if version in ('0.14.0','0.15.0','0.16.0'):expected.update({'fatbits-input-test-results.json':8,'fatbits-tools-test-results.json':6,'fatbits-tools-vice-results.json':2})
        if version in ('0.15.0','0.16.0'):expected.update({'ranges-test-results.json':7,'ranges-vice-results.json':5})
        if version=='0.16.0':expected.update({'brush-storage-test-results.json':4,'brush-format-test-results.json':4,'brush-storage-vice-results.json':6})
        assert checks==expected
        assert sum(r.get('exact_panes',0) for r in json.loads((B/'fatbits-vice-results.json').read_text())['runs'])==52
    else:
        assert checks['vice-results.json']==20 and checks['worker-vice-results.json']==4 and checks['disk-results.json']==6
    if version in ('0.5.0','0.5.1','0.6.0','0.7.0','0.8.0','0.9.0','0.10.0'):assert checks['geometry-vice-results.json']==4 and checks['geometry-test-results.json']==10
    if version=='0.5.1':assert checks['increment-test-results.json']==8 and checks['increment-vice-results.json']==4 and checks['brush-performance.json']==12
    if version in ('0.6.0','0.7.0','0.8.0','0.9.0','0.10.0'):assert checks['ui-test-results.json']==9 and checks['ui-vice-results.json']==4 and checks['ui-disk-results.json']==1
    if version in ('0.7.0','0.8.0','0.9.0','0.10.0'):assert checks['creative-test-results.json']==8 and checks['creative-vice-results.json']==6 and checks['pointer-disk-results.json']==2
    if version in ('0.8.0','0.9.0','0.10.0'):assert checks['path-test-results.json']==10 and checks['path-vice-results.json']==6
    if version in ('0.9.0','0.10.0'):assert checks['review-test-results.json']==10 and checks['review-vice-results.json']==4 and checks['kernal-context-results.json']==2
    if version=='0.10.0':assert checks['palette-test-results.json']==4 and checks['palette-vice-results.json']==4
    hardware_path=B/f'hardware-results-v{version.replace(".","")}.json'
    hardware=json.loads(hardware_path.read_text()) if hardware_path.exists() else {}
    physical=hardware.get('prg_sha256')==sha and hardware.get('physical_tc64_validated') is True and hardware.get('main_loop_resumed') is True
    status={'version':version,'prg_sha256':sha,'vice_validated':True,'physical_tc64_validated':physical,
        'tc64_session':('Migrated live artwork, palette, brush and undo; verified curve, airbrush, fullscreen and pointer; resumed native loop.' if version=='0.7.0' else ('Migrated current live artwork, palette, brush and undo; verified DPaint menus/toolbox; resumed the native loop.' if version=='0.6.0' else ('Migrated the current live session, verified filled shapes/edge brush/fill/undo, and resumed the native loop.' if hardware.get('restored_from_backup') is False else 'Uploaded, restored the saved session, tested geometry/fill/undo and resumed the native loop.'))) if physical else 'No verified physical upload for this build.','reports':checks,
        'scope':'Implemented milestone only; the DPaint feature parity plan records remaining work.'}
    if version=='0.11.0':
        status.update(minimum_reu_kb=512,reu_arena_kb=320,layer_records_reserved=4,layer_editing_implemented=False,
                      scope='Required REU allocator, four reserved pixel/mask records, bounded object DMA, executable palette module and chrome-data loading. Layer UI/compositing and layer-aware files/undo remain future work.')
    if version=='0.12.0':
        status.update(minimum_reu_kb=512,reu_arena_kb=448,layer_records=4,layer_editing_implemented=True,
                      native_project_format='KWP2',legacy_import_export='KWP1',
                      scope='Four independent pixel/coverage layers, order/visibility/locks/names, active-only tools, clean compositing and feedback, undoable visible/all compaction, compressed staged project I/O, flattened export and stock/JiffyDOS disk tests.')
    if version=='0.12.1':
        status.update(minimum_reu_kb=512,reu_arena_kb=448,layer_records=4,layer_editing_implemented=True,
                      native_project_format='KWP2',legacy_import_export='KWP1',
                      scope='Mouse/joystick layer selection, visibility, locks and close; exact enhanced/fallback pointer pixels; cached edge-only Space toggle; exact popup backing restoration; clean modal transitions. Focused layer/project/palette/interface regressions; broader v0.12.0 suite retained separately.')
    if version in ('0.13.0','0.14.0','0.15.0','0.16.0'):
        status.update(minimum_reu_kb=512,reu_arena_kb=448,layer_records=4,layer_editing_implemented=True,
                      native_project_format='KWP2',legacy_import_export='KWP1',fatbits_scales=[4,8],
                      auxiliary_zoom_worker=True,blitter_zoom_pane=True,
                      scope='Guarded REU UI/FatBits modules, streamed checksum-verified chrome, 4x/8x layer-aware pixel editor with reference/locator/grid/panning, foreground/background/coverage pen, composite picker, shared undo and preserved tool/brush state. Native worker bounds/failures, module corruption, 512KB-16MB PRG/D64, drawing/palette/project/JiffyDOS regressions. Other tools remain in normal view; TC64 milestone pending.')
    if version in ('0.14.0','0.15.0','0.16.0'):
        status['scope']='Layer-aware custom brush stamping and native lines, outline/filled rectangles, circles and ellipses in 4x/8x FatBits; clean feedback, exact coverage, active-only editing, per-gesture undo, native matrix shortcuts, sparse cell refresh and packed reference-row updates. VICE validated; TC64 untouched.'
        status['fatbits_tools']=['custom brush','line','rectangle','filled rectangle','circle','filled circle','ellipse','filled ellipse']
    if version=='0.15.0':
        status.update(palette_ranges=4,project_palette_extension='PCR1',scope='REU-loaded RGB/range editor and conversion/gradient math, packed bootstrap modules, four stored ranges, RGB/YUV Spread, layer-aware horizontal/vertical filled shapes and Shade painting in normal/FatBits views, non-destructive palette cycling, transactional KWP2 palette-settings persistence. VICE validated; TC64 untouched.')
    if version=='0.8.0' and physical:
        status['tc64_session']='Uploaded from fresh BASIC; verified polygon/freehand gestures, exact pixels, undo, graphics and pointer; resumed with 1351 input. See hardware report for detected REU capacity.'
    user_report_path=B/f'tc64-user-report-v{version.replace(".","")}.json'
    if version=='0.16.0':
        status.update(minimum_reu_kb=512,reu_arena_kb=448,layer_records=4,palette_ranges=4,project_palette_extension='PCR1',brush_format='KBR1',disk_modules=['KPM7.KPM','KPM8.KPM'],tc64_session='TC64 explicitly left untouched; VICE-only milestone.',scope='REU overlays and bounded disk-loaded modules, KBR brush files, independent spare brush and center/corner handles with normal/FatBits clipping and feedback; existing drawing, layers, palettes and file regressions.')
    user_report=json.loads(user_report_path.read_text()) if user_report_path.exists() else {}
    user_confirmed=user_report.get('version')==version and user_report.get('release_prg_sha256')==sha and user_report.get('user_reported_working') is True
    status['user_reported_tc64_working']=user_confirmed
    if user_confirmed:
        status['tc64_session']='User confirmed this release works well on the TC64 Kawari. General hardware test report; individual features and the installed binary hash were not independently verified.'
    status_path=B/f'milestone-v{version.replace(".","")}.json';status_path.write_text(json.dumps(status,indent=2)+'\n')
    files=[ROOT/'README.md',ROOT/'requirements.txt',ROOT/'.gitignore']
    for directory in ['src','docs','tools']:
        files += [p for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and not p.name.startswith(('tc64','upgrade_tc64'))]
    allowed=['kawari-paint.prg','kawari-paint.d64','manifest.json','symbols.json','worker.bin','worker-symbols.json','ui.bin','ui-preview.png','chrome.bin','blank.bin','brush-labels.bin','tables.inc','font3x5.bin','ui-data.inc','ui-tables.inc','ui-actions.inc','brush-baseline-v050.json','pointer.bin','module-tables.inc','palette-module.bin','project-module.bin','resident-equates.inc','compositor-symbols.json','zero56.bin','zero256.bin','zero16.bin','zero40.bin','palette-default.bin','palette-gamma.bin','palette-atan.bin','pointer-preview.png','extra-strings-0.bin','extra-strings-1.bin','extra-strings-2.bin','extra-strings-3.bin',f'interface-v{version.replace(".","")}-vice.png',f'interface-v{version.replace(".","")}-vice-preview.png',*reports]
    if version=='0.12.0':
        environment=json.loads((B/'test-environment-v0120.json').read_text())
        assert environment['prg_sha256']==sha and environment['rom_payloads_included'] is False
        allowed.append('test-environment-v0120.json')
    if version=='0.12.1':allowed.append('ui-performance-v0121.json')
    if version in ('0.13.0','0.14.0','0.15.0','0.16.0'):
        allowed += ['palette-editor.bin','ui-module.bin','ui-module-symbols.json','fatbits-module.bin','fatbits-symbols.json','zoom-worker.bin','zoom-worker-symbols.json',f'test-environment-v{version.replace(".","")}.json']
        environment=json.loads((B/f'test-environment-v{version.replace(".","")}.json').read_text())
        assert environment['prg_sha256']==sha and environment['rom_payloads_included'] is False
    if version=='0.16.0':allowed += ['KPM7.KPM','KPM8.KPM','brush-module.bin','module-abi.inc','reproducibility-v0160.json']
    files += [B/name for name in allowed if (B/name).exists()]+[status_path]
    if (ROOT/'validation'/version).exists():files += [p for p in (ROOT/'validation'/version).rglob('*') if p.is_file()]
    if physical:files.append(hardware_path)
    if user_confirmed:files.append(user_report_path)
    evidence_root=B/f'v{version.replace(".","")}-evidence' if version in ('0.7.0','0.8.0','0.9.0','0.10.0','0.11.0','0.12.0','0.12.1','0.13.0','0.14.0','0.15.0','0.16.0') else B
    for directory in evidence_root.iterdir():
        if directory.is_dir() and directory.name.startswith(('vice-','disk-','worker-pal-','worker-ntsc-','geometry-pal-','geometry-ntsc-','increment-','ui-','creative-','path-','review-','palette-','reu-','layer-','layers-','fatbits-','ranges-','brush-')):files += [p for p in directory.rglob('*') if p.is_file()]
    dest=ROOT/'releases'/version;dest.mkdir(parents=True,exist_ok=True);path=dest/f'kawari-paint-{version}.zip'
    for extension in ('prg','d64'):shutil.copyfile(B/('kawari-paint.'+extension),dest/f'kawari-paint-{version}.{extension}')
    if version=='0.16.0':
        for name in ('KPM7.KPM','KPM8.KPM'):shutil.copyfile(B/name,dest/name)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(set(files)):archive.write(file,'kawari-paint/'+file.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read('kawari-paint/build/kawari-paint.prg')).hexdigest()==sha
    print(json.dumps({'release':str(path.resolve()),'bytes':path.stat().st_size,**status},indent=2))

if __name__=='__main__':main()
