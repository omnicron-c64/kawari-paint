"""Allocator properties and adversarial dual-6502 job tests of assembled bytes.

Focused MMIO/CPU model; actual arbitration, cache and video timing are tested
separately by the Kawari VICE runners and physical milestone checks.
"""
import hashlib
import json
import random
from pathlib import Path
import test as t

B=t.ROOT/'build'

def owners(m):return bytes(m.ram[0xc000:0xc100])

def setup(reu=False,rows=None,coprocessor=True):
    m=t.Memory(128*1024 if reu else 0,coprocessor=coprocessor);m.enabled=True
    if reu:t.run(m,'reu_detect')
    m.ram[0x4000:0xbd00]=bytes((i*13+i//160)&255 for i in range(32000));t.run(m,'upload')
    t.seed_brush(m,rows or [[(x*3+y*5)&15 for x in range(5)] for y in range(3)])
    t.set_byte(m,'tool',1);t.run(m,'snapshot')
    return m

def execute_only_worker(m):
    m.worker_frozen=False
    for _ in range(300):
        if m.vram[0x504] in (3,4):return
        m.tick(1000)
    raise AssertionError('Auxiliary 6502 did not finish')

def main():
    checks=[]
    m=t.Memory(0);m.enabled=True;t.run(m,'vram_init')
    assert owners(m)==bytes([1])*125+bytes([6])*125+bytes([2])*6
    m=t.Memory(128*1024);m.enabled=True;t.run(m,'reu_detect');t.run(m,'vram_init')
    assert owners(m)==bytes([3])*6+bytes(0x7a-6)+bytes([2])*6+bytes([1])*125+bytes(3)
    assert t.get(m,'canvas_base')==0x80 and t.get(m,'brush_vram_base')==0x7a
    checks.append('No-REU and REU page ownership exactly matches nonoverlapping display/history/worker/brush layouts')
    rng=random.Random(31415)
    for _ in range(120):
        m.ram[0xc000:0xc100]=bytes(rng.randrange(3) for _ in range(256));before=owners(m)
        count=rng.randrange(1,30);owner=77
        starts=[x for x in range(257-count) if not any(before[x:x+count])]
        cpu=t.run(m,'vram_alloc',a=owner,y=count)
        if starts:
            start=starts[0];assert not cpu.p&1 and cpu.a==start
            assert owners(m)==before[:start]+bytes([owner])*count+before[start+count:]
            t.run(m,'vram_free',a=owner);assert owners(m)==before
        else:assert cpu.p&1 and owners(m)==before
    m.ram[0xc000:0xc100]=bytes(256)
    assert not t.run(m,'vram_claim',a=8,x=250,y=6).p&1
    before=owners(m)
    for owner,start,count in [(7,249,2),(7,251,6),(0,1,1),(7,1,0)]:
        assert t.run(m,'vram_claim',a=owner,x=start,y=count).p&1 and owners(m)==before
    checks.append('Contiguous first-fit allocation, release, overlap rejection, wrap bounds and exhaustion preserve ownership atomically')
    for a,b in [(0,7),(63,64),(1536,2),(65535,13)]:
        t.put(m,'math_a',a);t.put(m,'math_b',b);t.run(m,'math_mul');assert t.word(m,'math_result')==(a*b)&65535
        t.put(m,'math_a',a);t.put(m,'math_b',b);t.run(m,'math_div');assert t.word(m,'math_result')==a//b
    t.put(m,'math_b',0);before=t.word(m,'math_result');calls=len(m.math_calls)
    assert t.run(m,'math_div').p&1 and t.word(m,'math_result')==before and len(m.math_calls)==calls
    checks.append('Hardware MUL/DIV setup and result ordering match integer arithmetic; zero divisors are rejected before issuing an operation')
    source=[[(x*3+y*5)&15 for x in range(5)] for y in range(3)]
    operations=[('flip_brush_x',[r[::-1] for r in source]),('flip_brush_y',source[::-1]),
        ('rotate_brush',[list(row) for row in zip(*source[::-1])]),
        ('grow_brush',[[v for c in row for v in (c,c)] for row in source for _ in range(2)]),
        ('shrink_brush',[row[::2] for row in source[::2]]),
        ('resize_brush',[[source[y*3//4][x*5//3] for x in range(3)] for y in range(4)])]
    for reu in (False,True):
        for operation,expected in operations:
            m=setup(reu,source);before_doc=t.document(m);before_map=owners(m);before_cache=bytes(m.ram[0xe000:0xe800]);before_reu=bytes(m.reu)
            undo=bytes(m.vram[0x7d00:0xfa00]) if not reu else None
            m.worker_frozen=True
            if operation=='resize_brush':t.set_byte(m,'new_width',3);t.set_byte(m,'new_height',4)
            t.run(m,operation,drain=False);assert t.get(m,'worker_busy')==1 and t.document(m)==before_doc
            assert bytes(m.ram[0xe000:0xe800])==before_cache
            src=t.get(m,'worker_src_hi')*256;dst=t.get(m,'worker_dst_hi')*256
            assert src>=0x600 and dst>=0x600 and abs(src-dst)>=4096
            m.vram[dst:dst+4096]=bytes([0xa5])*4096;before_vram=bytes(m.vram)
            execute_only_worker(m);assert m.vram[0x504]==3 and m.worker_steps>0
            width=len(expected[0]);height=len(expected)
            for y in range(64):
                for x in range(64):assert m.vram[dst+y*64+x]==(expected[y][x] if y<height and x<width else 0xa5)
            allowed=set(range(0x600))|set(range(dst,dst+4096))
            assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before_vram,m.vram)))
            assert bytes(m.ram[0xe000:0xe800])==before_cache and t.document(m)==before_doc
            t.run(m,'worker_poll');assert not t.get(m,'worker_busy') and not t.get(m,'worker_error')
            assert t.cache(m)==expected and owners(m)==before_map and t.document(m)==before_doc
            assert bytes(m.reu)==before_reu
            if undo is not None:assert bytes(m.vram[0x7d00:0xfa00])==undo
            assert t.display(m)==t.composed(m) and m.overlay[0x22]==1
            if operation in ('grow_brush','resize_brush'):assert any(op==1 for op,_,_ in m.math_calls)
        checks.append(f'All six worker transforms execute on the auxiliary CPU with exact pixels, bounded writes, unchanged artwork/history and released reservations (REU={reu})')
    for reu in (False,True):
        for fault in ('timeout','cancel','stale_sequence','bad_dimension','bad_pixel','lost_reservation','bad_opcode'):
            m=setup(reu,source);before_doc=t.document(m);before_cache=bytes(m.ram[0xe000:0xe800]);before_map=owners(m)
            m.worker_frozen=True;t.run(m,'rotate_brush',drain=False)
            if fault=='timeout':
                for _ in range(121):t.run(m,'worker_poll')
            elif fault=='cancel':m.keys={0x7f:0x7f};t.run(m,'worker_poll');m.keys={}
            else:
                if fault=='bad_dimension':m.vram[0x508]=65
                if fault=='bad_opcode':m.vram[0x505]=7
                execute_only_worker(m)
                if fault=='stale_sequence':m.vram[0x50d]^=1
                if fault=='bad_pixel':m.vram[t.get(m,'worker_dst_hi')*256]=0xf0
                if fault=='lost_reservation':m.ram[0xc000+t.get(m,'worker_src_hi')]=0
                t.run(m,'worker_poll')
            assert not t.get(m,'worker_busy') and t.get(m,'worker_error'),(reu,fault)
            assert t.document(m)==before_doc and bytes(m.ram[0xe000:0xe800])==before_cache and t.cache(m)==source,(reu,fault)
            assert owners(m)==before_map and t.display(m)==t.composed(m),(reu,fault)
            m.worker_frozen=False;t.run(m,'flip_brush_x');assert t.cache(m)==[r[::-1] for r in source] and not t.get(m,'worker_error')
        checks.append(f'Timeout, cancellation, stale completion, bad dimensions/pixels/opcode and lost reservation roll back atomically and recover (REU={reu})')
    m=setup(True,source);m.worker_frozen=True;t.run(m,'rotate_brush',drain=False);before_map=owners(m);header=bytes(m.ram[t.SYMS['worker_header']:t.SYMS['worker_header']+16])
    t.run(m,'flip_brush_x',drain=False);t.set_byte(m,'new_width',7);t.set_byte(m,'new_height',9);t.run(m,'resize_brush',drain=False)
    assert bytes(m.ram[t.SYMS['worker_header']:t.SYMS['worker_header']+16])==header
    assert t.run(m,'vram_free',a=4).p&1 and owners(m)==before_map
    assert t.run(m,'vram_alloc',a=77,y=1).p&1 and owners(m)==before_map
    execute_only_worker(m);t.run(m,'worker_poll');assert t.cache(m)==[list(row) for row in zip(*source[::-1])]
    checks.append('Busy transforms and allocator mutations are rejected; completion uses frozen job dimensions rather than overwritten API inputs')
    m=setup(False,source,coprocessor=False);before=t.document(m);old=t.cache(m);before_map=owners(m)
    t.run(m,'rotate_brush');assert t.cache(m)==[list(row) for row in zip(*source[::-1])] and t.document(m)==before and owners(m)==before_map and t.get(m,'worker_error')==0
    checks.append('Missing worker hardware rotates on the main CPU without claiming VRAM or changing artwork')
    report={'prg_sha256':hashlib.sha256(t.PRG).hexdigest(),'worker_sha256':hashlib.sha256((B/'worker.bin').read_bytes()).hexdigest(),
        'passed':len(checks),'checks':checks,'scope':'Assembled host plus a separately executed 6502 worker, MMIO model; actual VICE video/cache/arbitration tested separately'}
    (B/'worker-test-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
