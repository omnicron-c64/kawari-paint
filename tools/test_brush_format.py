"""Independent KBR1 codec and shipped 6502 validators/packing."""
import copy,json,hashlib
from binascii import crc_hqx
import test as t,test_layers as l
from brush_format import encode,decode
B=t.ROOT/'build';S=t.SYMS
ROWS=[[2,0,3,4,5],[6,7,8,9,10],[11,12,13,14,15]]
def main():
 checks=[];pal=bytes((i*7+3)%64 for i in range(48));raw=encode(ROWS,0,4,pal)
 assert decode(raw)==dict(rows=ROWS,key=0,handle=4,palette=pal)
 for rows in ([[1]*64 for _ in range(48)],[[1]*48 for _ in range(64)],[[1] for _ in range(64)],[[1]*63 for _ in range(48)]):assert decode(encode(rows))['rows']==rows
 for bad in (raw[:-1],raw+b'X',raw[:70]+bytes([raw[70]^1])+raw[71:]):
  try:decode(bad)
  except ValueError:pass
  else:raise AssertionError('Damaged KBR accepted')
 checks.append('Independent KBR codec covers odd widths, max axes, transparency, RGB and exact CRC/EOF')
 m=l.machine();t.seed_brush(m,ROWS);t.set_byte(m,'brush_handle',4);t.run(m,'brush_store_spare');t.run(m,'module_load',a=3);baseline=copy.deepcopy(m)
 mutations=((0,0),(4,2),(5,0),(5,65),(6,0),(6,65),(7,16),(8,5),(9,1),(10,6),(11,1),(15,1),(16,64))
 cache=bytes(m.ram[0xe000:0xe800]);base=t.get(m,'reu_arena_bank')*65536;spare=bytes(m.reu[base+0xe000:base+0xe930])
 for index,value in mutations:
  m=copy.deepcopy(baseline);m.ram[0xc800:0xc840]=raw[:64];m.ram[0xc800+index]=value;m.ram[1]=0x36
  _,_,cpu=l.run_io(m,'br_validate');assert cpu.p&1 and t.get(m,'disk_result')==4,(index,value)
  assert bytes(m.ram[0xe000:0xe800])==cache and bytes(m.reu[base+0xe000:base+0xe930])==spare
 m=copy.deepcopy(baseline);m.ram[0xc800:0xc840]=raw[:64];m.ram[1]=0x36;assert not l.run_io(m,'br_validate')[2].p&1
 checks.append('Shipped KBR header validator rejects 13 malformed cases without changing current or spare brush')
 m=copy.deepcopy(baseline);t.run(m,'br_pack');n=len(raw)-66;assert bytes(m.ram[0x4000:0x4000+n])==raw[64:-2]
 m.ram[0xe000:0xe800]=bytes(2048);t.run(m,'br_unpack');assert t.cache(m)==ROWS
 checks.append('Native tightly packed brush file rows round-trip to the sparse 32-byte CPU cache')
 module=(B/'KPM7.KPM').read_bytes();m=copy.deepcopy(baseline);m.ram[0xc800:0xc818]=module[:24];t.set_byte(m,'cold_id',7);m.ram[1]=0x36
 assert not l.run_io(m,'cold_validate')[2].p&1 and m.ram[1]==0x36
 for index,value in ((0,0),(4,2),(5,8),(6,1),(7,0xcb),(8,1),(9,0x34),(10,module[10]^1),(11,module[11]^1),(12,module[12]^1),(20,1)):
  m=copy.deepcopy(baseline);m.ram[0xc800:0xc818]=module[:24];m.ram[0xc800+index]=value;t.set_byte(m,'cold_id',7);m.ram[1]=0x36
  assert l.run_io(m,'cold_validate')[2].p&1 and m.ram[1]==0x36,(index,value)
 checks.append('Native disk module validator enforces ID, target, length, expected checksum and build ABI while restoring the KERNAL bank')
 report=dict(prg_sha256=hashlib.sha256(t.PRG).hexdigest(),passed=len(checks),checks=checks)
 (B/'brush-format-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
