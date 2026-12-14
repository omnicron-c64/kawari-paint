"""Warm caches for unrelated tests using actual executed REU DMA.
The monitor's direct I/O writes do not consistently trigger MMIO side effects.
Cold KERNAL disk loading is tested separately by vice_brush_storage.py.
"""
def warm_cache(r):
 from vice_disk import B,S
 bank=r.reu//64-7
 for ident,name,offset in ((7,'palette-editor.bin',0xc000),(8,'brush-module.bin',0x7400)):
  raw=(B/name).read_bytes();assert len(raw)<=1792
  r.commands.append(f'bload "{B/name}" 0 $c800')
  regs=[(0xdf02,0),(0xdf03,0xc8),(0xdf04,offset&255),(0xdf05,offset>>8),(0xdf06,bank),(0xdf07,len(raw)&255),(0xdf08,len(raw)>>8),(0xdf09,0),(0xdf0a,0),(0xdf01,0x90)]
  code=b''.join(bytes((0xa9,v,0x8d,ad&255,ad>>8)) for ad,v in regs)+b'\x60'
  target=S['ready']-1
  r.commands += ['> $ff00 '+code.hex(' '),f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd','g $ff00',f'> ${S["cold_cached"]+ident-7:04x} 01']
  saved=(B/'kawari-paint.prg').read_bytes()[2+0x6f00-0x801:2+0x6ffa-0x801]
  r.commands.append('> $ff00 '+saved.hex(' '))
