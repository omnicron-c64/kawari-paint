"""Actual Kawari VICE worker/allocator protocol, math and rollback integration.

Run with /root/kawari-testbench-venv/bin/python on the authorized VICE host.
The real emulator's auxiliary CPU executes the shipped worker.bin; monitor
hooks only seed inputs, inspect outcomes and inject faults. No transform is
calculated in a monitor hook.
"""
import argparse
from brush_cache import pack,unpack
import hashlib
import json
import subprocess
from pathlib import Path
from assemble import assemble

ROOT=Path(__file__).resolve().parents[1];B=ROOT/'build'
S=json.loads((B/'symbols.json').read_text())
VICE='/root/kawari-christmas-test/vice/src/x64sc';DATA='/root/kawari-christmas-test/vice/data'
DOC=bytes((i*13+i//160)&255 for i in range(32000))
SMALL=[[(x*3+y*5)&15 for x in range(5)] for y in range(3)]
LARGE=[[(x*7+y*3)&15 for x in range(64)] for y in range(48)]

class Run:
    def __init__(self,standard,reu,out_prefix="worker"):
        self.standard=standard;self.reu=reu;self.out=B/f'{out_prefix}-{standard}-{reu}k';self.out.mkdir(exist_ok=True)
        for p in self.out.glob('*.bin'):p.unlink()
        self.commands=[f'break ${S["ready"]:04x}',f'load "{B}/kawari-paint.prg" 0','g $0810']
        if reu>=512:
            from vice_modules import warm_cache
            warm_cache(self)
        doc=self.out/'seed-doc.bin';doc.write_bytes(DOC)
        self.commands += [f'bload "{doc}" 0 $4000'];self.call('upload');self.call('snapshot')
        self.cases=[];self.math=[];self.count=0
    def write(self,label,values):self.commands.append(f'> ${S[label]:04x} '+' '.join(f'{v:02x}' for v in values))
    def call(self,label):
        addr=S[label] if isinstance(label,str) else label;target=S['ready']-1
        self.commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${addr:04x}']
        # Direct monitor calls stop at ready before the application's frame
        # scheduler can compose dirty layer pixels. Reproduce that boundary.
        if not getattr(self,'manual_frame_boundary',False) and label in ('dispatch','draw_shape','draw_circle','draw_ellipse','draw_filled_rect','stamp_brush','line','dot','pencil','airbrush_paint','flood_fill'):
            self.commands += [f'> $01fe {target&255:02x} {target>>8:02x}','r sp=$fd',f'g ${S["layer_refresh"]:04x}']
    def dump(self,name,start,end):self.commands += [f'bsave "{self.out/name}" 0 ${start:04x} ${end:04x}']
    def hook(self,lines):
        source=self.out/f'hook-{self.count}.asm';self.count+=1
        source.write_text('.org $ff00\n'+'\n'.join(lines)+'\nRTS\n')
        origin,raw,_=assemble(source,self.out);assert origin==0xff00 and len(raw)<0xfa
        self.commands += ['> $ff00 '+raw.hex(' ')];self.call(0xff00)
        saved=(B/'kawari-paint.prg').read_bytes()[2+0x6f00-0x801:2+0x6ffa-0x801]
        self.commands.append('> $ff00 '+saved.hex(' '))
    def port(self,address,increment=False):
        return ['LDA #$00','STA $d03f','STA $d035','STA $d036',f'LDA #${address&255:02x}','STA $d039',f'LDA #${address>>8:02x}','STA $d03a',f'LDA #${int(increment):02x}','STA $d03f']
    def poke(self,address,value):self.hook(self.port(address)+[f'LDA #${value:02x}','STA $d03b'])
    def control(self,value):
        self.hook(['LDA #$00','STA $d035','STA $d036','STA $d03a','LDA #$22','STA $d039','LDA #$20','STA $d03f',f'LDA #${value:02x}','STA $d03b','LDA #$00','STA $d03f'])
    def complete_without_commit(self):
        self.hook(self.port(0x504)+['LDX #$00','LDY #$00','spin: LDA $d03b','CMP #$03','BEQ finished','CMP #$04','BEQ finished','DEX','BNE spin','DEY','BNE spin','LDA #$ee','STA $02f4','finished: RTS'])
    def mailbox(self,name):
        self.hook(self.port(0x500,True)+['LDX #$00','copy: LDA $d03b','STA $c900,X','INX','CPX #$10','BNE copy','LDA #$00','STA $d03f'])
        self.dump(name,0xc900,0xc90f)
    def seed(self,rows):
        raw=pack(rows,initial=bytes([0xa5])*2048)
        path=self.out/f'seed-{hashlib.sha256(raw).hexdigest()[:8]}.bin';path.write_bytes(raw)
        self.commands += [f'bload "{path}" 0 $e000']
        for key,value in [('brush_width',len(rows[0])),('brush_height',len(rows)),('brush_stride',(len(rows[0])+1)//2),('brush_valid',1),('brush_key',0),('brush_error',0),('tool',1)]:self.write(key,[value])
        self.call('sync_brush')
        return bytes(raw)
    def record(self,name,expected,error=0,original=None):
        self.dump(name+'-cache.bin',0xe000,0xe7ff);self.dump(name+'-doc.bin',0x4000,0xbcff)
        self.dump(name+'-state.bin',S['worker_busy'],S['worker_reply']+15);self.dump(name+'-owners.bin',0xc000,0xc0ff)
        self.dump(name+'-dimensions.bin',S['brush_width'],S['brush_height'])
        self.cases.append((name,expected,error,original))
    def run(self):
        self.commands+=['quit'];mon=self.out/'run.mon';mon.write_text('\n'.join(self.commands)+'\n')
        cmd=[VICE,'-default','-'+self.standard,'-warp','+sound','-directory',DATA,'-VICIIfilter','0','-moncommands',str(mon),'-initbreak','ready','-limitcycles','400000000','-8',str(B/'kawari-paint.d64'),'+drive8truedrive','-virtualdev8']
        cmd+=['-reu','-reusize',str(self.reu)] if self.reu else ['+reu']
        with (self.out/'vice.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=180)
        assert p.returncode==0,(p.returncode,self.out)
        expected_owners=bytes([3])*6+bytes([10])*32+bytes(0x7a-38)+bytes([2])*6+bytes([1])*125+bytes(3) if self.reu else bytes([1])*125+bytes([6])*125+bytes([2])*6
        for name,rows,error,original in self.cases:
            state=(self.out/(name+'-state.bin')).read_bytes();get=lambda key:state[S[key]-S['worker_busy']]
            assert get('worker_busy')==0 and get('worker_error')==error,(self.standard,self.reu,name,get('worker_busy'),get('worker_error'))
            assert (self.out/(name+'-doc.bin')).read_bytes()==DOC,(name,'artwork changed')
            assert (self.out/(name+'-owners.bin')).read_bytes()==expected_owners,(name,'reservations leaked')
            cache=(self.out/(name+'-cache.bin')).read_bytes();actual=unpack(cache,len(rows[0]),len(rows))
            assert actual==rows,(name,'brush result mismatch',actual[:2],rows[:2])
            assert (self.out/(name+'-dimensions.bin')).read_bytes()==bytes([len(rows[0]),len(rows)]),(name,'dimensions')
            if original is not None:assert cache==original,(name,'failed job changed cache padding or pixels')
        for name,a,b,op in self.math:
            result=int.from_bytes((self.out/name).read_bytes(),'little');expected=(a*b)&65535 if op==0 else a//b
            assert result==expected,(name,result,expected)
        assert (self.out/'history-restored.bin').read_bytes()==DOC,'Transform jobs changed history'
        assert (self.out/'relocated-extension.bin').read_bytes()==(B/'kawari-paint.prg').read_bytes()[2+0x4000-0x801:2+0x4700-0x801],'Compact extension relocation differs'
        for name,_,_,_ in self.cases:
            if (self.out/(name+'-mailbox.bin')).exists():
                mailbox=(self.out/(name+'-mailbox.bin')).read_bytes();assert mailbox[:3]==b'KW\1' and mailbox[4]==3 and mailbox[13]==mailbox[3],(name,'worker protocol')
        return {'standard':self.standard,'reu_kb':self.reu,'passed':True,'cases':[c[0] for c in self.cases],'math_vectors':len(self.math)}

def suite(standard,reu):
    r=Run(standard,reu);r.dump('relocated-extension.bin',0xc100,0xc7ff)
    cases=[('flip-x','flip_brush_x',SMALL,[row[::-1] for row in SMALL]),('flip-y','flip_brush_y',SMALL,SMALL[::-1]),
        ('rotate','rotate_brush',SMALL,[list(row) for row in zip(*SMALL[::-1])]),
        ('double','grow_brush',SMALL,[[c for v in row for c in (v,v)] for row in SMALL for _ in range(2)]),
        ('half-odd','shrink_brush',SMALL,[row[::2] for row in SMALL[::2]]),
        ('resize','resize_brush',SMALL,[[SMALL[y*3//4][x*5//3] for x in range(3)] for y in range(4)]),
        ('rotate-max','rotate_brush',LARGE,[list(row) for row in zip(*LARGE[::-1])])]
    for name,operation,source,expected in cases:
        r.seed(source)
        if operation=='resize_brush':r.write('new_width',[3]);r.write('new_height',[4])
        if name=='rotate-max':r.write('worker_seq',[255])
        r.call(operation);r.complete_without_commit();r.mailbox(name+'-mailbox.bin');r.call('worker_wait');r.record(name,expected)
    for fault,error in [('stale-sequence',6),('bad-pixel',6),('timeout',1),('cancel',4),('kernel-bounds',5),('kernel-opcode',5)]:
        original=r.seed(SMALL);r.call('rotate_brush');r.complete_without_commit();r.control(8)
        if fault=='stale-sequence':r.poke(0x50d,0xfe)
        elif fault=='bad-pixel':
            r.hook(r.port(0)+[f'LDA ${S["worker_dst_hi"]:04x}','STA $d03a','LDA #$f0','STA $d03b'])
        elif fault=='timeout':r.poke(0x504,2);r.write('worker_deadline',[2])
        elif fault=='cancel':r.call('worker_cancel')
        else:
            r.control(1);r.poke(0x504,1)
            r.poke(0x50b,0x80) if fault=='kernel-bounds' else r.poke(0x505,7)
            r.control(0)
        r.call('worker_wait');r.record(fault,SMALL,error,original)
        r.call('flip_brush_x');r.call('worker_wait');r.record(fault+'-recovery',[row[::-1] for row in SMALL])
    for a,b in [(63,64),(1536,2),(65535,13)]:
        for op,label in [(0,'math_mul'),(1,'math_div')]:
            r.write('math_a',[a&255,a>>8]);r.write('math_b',[b&255,b>>8]);r.call(label)
            name=f'math-{op}-{a}-{b}.bin';r.dump(name,S['math_result'],S['math_result']+1);r.math.append((name,a,b,op))
    alt=r.out/'alternate-doc.bin';alt.write_bytes(bytes([0x77])*32000);r.commands += [f'bload "{alt}" 0 $4000'];r.call('undo');r.dump('history-restored.bin',0x4000,0xbcff)
    return r.run()

def main():
    p=argparse.ArgumentParser();p.add_argument('--quick',action='store_true');args=p.parse_args()
    configs=[('pal',512),('ntsc',16384)] if args.quick else [(std,kb) for std in ('pal','ntsc') for kb in (512,16384)]
    path=B/('worker-vice-results-quick.json' if args.quick else 'worker-vice-results.json')
    if path.exists():path.unlink()
    results=[]
    for std,kb in configs:results.append(suite(std,kb));print(f'PASS worker {std} {kb}KB',flush=True)
    report={'prg_sha256':hashlib.sha256((B/'kawari-paint.prg').read_bytes()).hexdigest(),'worker_sha256':hashlib.sha256((B/'worker.bin').read_bytes()).hexdigest(),
        'vice_binary_sha256':hashlib.sha256(Path(VICE).read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':results,
        'scope':'Real Kawari VICE auxiliary CPU transforms, MUL/DIV, banked rendering, native loader, rejected worker jobs, rollback/recovery and history preservation'}
    path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
