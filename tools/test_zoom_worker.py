"""Execute the shipped auxiliary-6502 image, checking all stage writes."""
import hashlib,json
from pathlib import Path
from py65.devices.mpu6502 import MPU
R=Path(__file__).resolve().parents[1];B=R/'build'

def run(header,source):
 mem=bytearray([0xa5])*65536;code=(B/'zoom-worker.bin').read_bytes();mem[0x200:0x200+len(code)]=code;mem[0x500:0x510]=bytes(header);mem[0x2600:0x2600+len(source)]=source
 before=bytes(mem);cpu=MPU(memory=mem,pc=0x200);park=json.loads((B/'zoom-worker-symbols.json').read_text())['zw_park']
 for _ in range(500000):
  if cpu.pc==park:break
  cpu.step()
 else:raise AssertionError('Unbounded auxiliary job')
 assert mem[0x200:0x500]==before[0x200:0x500] and mem[0x510:0x2c00]==before[0x510:0x2c00]
 assert mem[0x5200:]==before[0x5200:],'Worker wrote outside its pane lease'
 return mem,cpu.processorCycles

def main():
 checks=[]
 for scale in (4,8):
  width=128//scale;height=152//scale;source=bytes((x*3+y*7)&15 for y in range(height) for x in range(width))
  for grid in (0,1):
   header=[0x46,0x5a,1,37,1,scale,width,height,grid,0,0x26,0x2c,0,0,0,0]
   mem,cycles=run(header,source);assert (mem[0x504],mem[0x50c],mem[0x50d],mem[0x50e])==(3,0,37,152)
   expected=bytearray()
   for y in range(152):
    for x in range(0,128,2):
     def color(xx):return 11 if grid and (xx%scale==scale-1 or y%scale==scale-1) else source[(y//scale)*width+xx//scale]
     expected.append((color(x)<<4)|color(x+1))
   assert mem[0x2c00:0x5200]==expected,(scale,grid)
   checks.append(f'{scale}x grid={grid}: all 9728 output bytes, stage bounds and completion identity ({cycles} worker cycles)')
 header=[0x46,0x5a,1,37,1,4,32,38,1,0,0x26,0x2c,0,0,0,0]
 for field,value in [(0,0),(1,0),(2,2),(4,0),(5,0),(5,2),(5,16),(6,31),(7,37),(8,2),(10,0x25),(11,0x51)]:
  bad=header.copy();bad[field]=value;mem,_=run(bad,bytes(1216));assert mem[0x504]==4 and mem[0x50c] and mem[0x2c00:0x5200]==bytes([0xa5])*9728
 checks.append('Malformed signature/version/state/scale/dimensions/grid/source/destination rejected without stage writes')
 mem,_=run(header,bytes([16])+bytes(1215));assert mem[0x504]==4 and mem[0x50c] and mem[0x2c00:0x5200]==bytes([0xa5])*9728
 checks.append('Out-of-range source color rejected before publishing output')
 report=dict(prg_sha256=hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),passed=len(checks),checks=checks)
 (B/'zoom-worker-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
