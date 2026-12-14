"""Real enhanced-sprite pointer restoration across native file operations."""

import hashlib,json
from pathlib import Path
import vice_disk as d
from assemble import assemble
Base=d.Run
class PointerRun(Base):
    def __init__(self,name,*args,**kwargs):super().__init__('creative-pointer-'+name,*args,**kwargs)
    def run(self):
        page=0xfd if self.reu else 0xff;lo=0 if self.reu else 0x80
        source=self.out/'pointer-check.asm';source.write_text('.org $ff00\nLDA $d015\nSTA $c980\nLDA #0\nSTA $d03f\nSTA $d035\n'+f'LDA #${page:02x}\nSTA $d03a\nLDA #${lo:02x}\nSTA $d039\n'+ 'LDA #1\nSTA $d03f\nLDX #0\ncopy: LDA $d03b\nSTA $c900,X\nINX\nCPX #128\nBNE copy\nLDA #0\nSTA $d03f\nRTS\n')
        origin,raw,_=assemble(source,self.out);self.commands += ['> $ff00 '+raw.hex(' ')];target=d.S['ready']-1;self.commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd','g $ff00'];self.dump('pointer-extra-after.bin',0xc900,0xc97f);self.dump('pointer-enable-after.bin',0xc980,0xc980)
        result=super().run();patterns=(d.B/'pointer.bin').read_bytes();expected=bytes(a|b for a,b in zip(patterns[128:192],patterns[192:256]))+bytes(64)
        assert (self.out/'pointer-extra-after.bin').read_bytes()==expected,'Native disk exit did not restore enhanced VRAM planes'
        assert (self.out/'pointer-enable-after.bin').read_bytes()[0]&7==1,'Native disk exit did not enable enhanced sprite alone'
        return result

def main():
    d.Run=PointerRun;d.VICE='/root/kawari-vice-color/src/x64sc';d.DATA='/root/kawari-vice-color/data'
    runs=[d.roundtrip('pal',False,512),d.roundtrip('ntsc',False,16384)]
    result={'prg_sha256':hashlib.sha256((d.B/'kawari-paint.prg').read_bytes()).hexdigest(),'vice_binary_sha256':hashlib.sha256(Path(d.VICE).read_bytes()).hexdigest(),'runs':runs,'scope':'Native save/load/save and failed save restore CPU masks, enhanced VRAM bitplanes, sprite enable, palette and brush minimum/maximum REU'}
    (d.B/'pointer-disk-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
