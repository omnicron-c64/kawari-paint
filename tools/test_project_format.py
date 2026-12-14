from project_format import *
from random import Random
import unittest

class CodecTests(unittest.TestCase):
 def test_blank(self):
  p=Project();raw=encode(p);self.assertLess(len(raw),3000);self.assertEqual(decode(raw),p)
 def test_random(self):
  r=Random(120);p=Project(pixels=[r.randbytes(PIXELS) for _ in range(4)],masks=[r.randbytes(MASK) for _ in range(4)],palette=bytes(r.randrange(64) for _ in range(48)),yuv=r.randbytes(48),yuv_present=True,visible=13,active=2,locked=5,order=bytes((3,0,2,1)))
  self.assertEqual(decode(encode(p)),p)
 def test_composite_alpha_all_colors(self):
  p=Project();p.pixels[0]=bytes([0x23])*PIXELS;p.visible=15
  p.pixels[1]=bytes([0])*PIXELS;p.masks[1]=bytes([0xaa])*MASK
  p.pixels[2]=bytes([0xff])*PIXELS;p.masks[2]=bytes([0x11])*MASK
  self.assertEqual(composite(p)[:4],bytes((3,15,3,15)))
  p.visible=1;self.assertEqual(composite(p),p.pixels[0])
 def test_kwp1(self):
  p=Project();p.pixels[0]=bytes([0x17])*PIXELS
  q=decode(export_kwp1(p));self.assertEqual(q,p)
 def test_invalid(self):
  raw=encode(Project())
  for offset in (0,4,12,64,255,256,len(raw)//2,len(raw)-1):
   b=bytearray(raw);b[offset]^=128
   with self.assertRaises(ValueError):decode(b)
  for length in (0,4,255,256,300,len(raw)-1):
   with self.assertRaises(ValueError):decode(raw[:length])
  with self.assertRaises(ValueError):decode(raw+b'x')
 def test_packet_overrun(self):
  with self.assertRaises(ValueError):unpack(b'\xff\x00',0,127)
  with self.assertRaises(ValueError):unpack(b'\x7fabc',0,128)
 def test_reserved_and_order(self):
  for offset in (18,22,160):
   b=bytearray(encode(Project()));b[offset]=4;b[-2:]=crc16(b[:-2]).to_bytes(2,'little')
   with self.assertRaises(ValueError):decode(b)

if __name__=='__main__':
 result=unittest.main(exit=False).result
 if result.wasSuccessful():
  import json,hashlib
  from pathlib import Path
  b=Path(__file__).resolve().parents[1]/'build';checks=unittest.defaultTestLoader.getTestCaseNames(CodecTests)
  if result.testsRun==len(checks):(b/'project-format-test-results.json').write_text(json.dumps(dict(prg_sha256=hashlib.sha256((b/'kawari-paint.prg').read_bytes()).hexdigest(),passed=len(checks),checks=checks),indent=2)+'\n')
 else:raise SystemExit(1)
