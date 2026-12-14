"""Native REU UI/FatBits module guards, corruption recovery and contexts."""
import hashlib,json
from pathlib import Path
import vice_disk as d
from assemble import assemble
B=d.B;S=d.S

def suite(standard,kb):
 r=d.Run('ui-modules-'+standard,standard,False,kb)
 doc=bytes((i*17+i//160)&255 for i in range(32000));p=r.out/'seed.bin';p.write_bytes(doc);r.commands.append(f'bload "{p}" 0 $4000');r.call('upload');r.call('snapshot')
 pattern=bytes((i*73+9)&255 for i in range(1792));p=r.out/'workspace.bin';p.write_bytes(pattern);r.commands.append(f'bload "{p}" 0 $c800')
 for i in range(2):r.call('render_ui');r.call('toggle_ui');r.call('toggle_ui')
 r.dump('workspace.bin.out',0xc800,0xceff);r.dump('document-before.bin')
 def hook(lines):
  p=r.out/'guard.asm';p.write_text('.org $ff00\n'+'\n'.join(lines)+'\nRTS\n');_,raw,_=assemble(p,r.out);assert len(raw)<250
  r.commands.append('> $ff00 '+raw.hex(' '));t=S['ready']-1;r.commands.extend((f'> $01fe {t&255:02x} {t>>8:02x}','r sp=$fd','g $ff00'))
  raw=(B/'kawari-paint.prg').read_bytes()[2+0x6f00-0x801:2+0x6ffa-0x801];r.commands.append('> $ff00 '+raw.hex(' '))
 def poison(offset,value):
  hook([f'LDA #{value}','STA $c900'])
  r.write('rk_cpu',[0,0xc9]);r.write('rk_length',[1,0]);r.write('rk_offset',[offset&255,offset>>8]);hook(['LDA #$90',f'JSR ${S["reu_dma"]:04x}'])
 # Scratch buffer is restored even when an executable UI checksum fails.
 for name,offset,file,label in [('ui',0xb400,'ui-module.bin','render_ui'),('chrome',0,'chrome.bin','render_ui'),('fatbits',0x8000,'fatbits-module.bin','fatbits_toggle'),('palette',0xc000,'palette-editor.bin','palette_editor')]:
  # Chrome input is available from the build or captured from the PRG image.
  image=(B/file).read_bytes() if (B/file).exists() else (B/'kawari-paint.prg').read_bytes()[2+0x7800-0x801:2+0x7800-0x801+1610]
  old=image[17];poison(offset+17,old^1);r.call(label);r.dump(name+'-error.bin',S['module_error'],S['module_error']);r.dump(name+'-doc.bin');r.dump(name+'-active.bin',S['module_active'],S['module_active']);poison(offset+17,old)
  r.call('render_ui');r.dump(name+'-repaired.bin',S['module_error'],S['module_error'])
 # Metadata cannot enlarge small modules across CF00 or FatBits past B3FF.
 for ident,length in [(6,0x401),(4,0x401),(5,0x3401),(7,0x3401),(0,1),(9,1)]:
  if ident in (0,9):
   hook([f'LDA #{ident}',f'JSR ${S["module_load"]:04x}','PHP','PLA','STA $c980'])
  else:
   lo=S['module_length_lo']+ident;hi=S['module_length_hi']+ident
   hook([f'LDA ${lo:04x}','PHA',f'LDA ${hi:04x}','PHA',f'LDA #{length&255}',f'STA ${lo:04x}',f'LDA #{length>>8}',f'STA ${hi:04x}',f'LDA #{ident}',f'JSR ${S["module_load"]:04x}','PHP','PLA','STA $c980','PLA',f'STA ${hi:04x}','PLA',f'STA ${lo:04x}'])
  r.dump(f'bound-{ident}.bin',0xc980,0xc980)
 r.call('render_ui');r.dump('document-final.bin');r.dump('depth.bin',S['ui_module_depth'],S['ui_module_depth']);r.dump('undo.bin',S['undo_count'],S['undo_count']+1);r.run()
 assert (r.out/'workspace.bin.out').read_bytes()==pattern,'Nested UI module leaked workspace'
 for name in ('ui','chrome','fatbits','palette'):
  assert (r.out/(name+'-error.bin')).read_bytes()==b'\x03'
  assert (r.out/(name+'-active.bin')).read_bytes()==b'\0'
  assert (r.out/(name+'-doc.bin')).read_bytes()==doc
  assert (r.out/(name+'-repaired.bin')).read_bytes()==b'\0'
 for ident in (6,4,5,7,0,9):assert (r.out/f'bound-{ident}.bin').read_bytes()[0]&1
 assert (r.out/'document-final.bin').read_bytes()==doc and (r.out/'depth.bin').read_bytes()==b'\0'
 assert int.from_bytes((r.out/'undo.bin').read_bytes(),'little')==1
 return dict(standard=standard,reu_kb=kb,passed=True,checks=['Nested UI calls preserve all shared workspace','UI/chrome/FatBits corruption rejected before execution','Large overlay failure restores borrowed active pixels','Small/large module bounds and invalid IDs','Repaired modules recover; artwork and undo preserved'])
def main():
 d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data';runs=[]
 for s,k in [('pal',512),('ntsc',16384)]:
  row=suite(s,k);runs.append(row);print('PASS',row,flush=True)
 (B/'ui-modules-vice-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),runs=runs),indent=2)+'\n')
if __name__=='__main__':main()
