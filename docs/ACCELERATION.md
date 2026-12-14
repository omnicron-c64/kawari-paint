# Hardware acceleration plan

Use the Kawari blitter, video RAM, auxiliary 6502, hardware MUL/DIV and REU as
core design resources. Do not build the complete DPaint toolset as per-pixel
6510 routines and treat the accelerators as optional polish.

## Work allocation

| Resource | Intended responsibility |
|---|---|
| C64 6510 | Mouse/joystick, keyboard, UI, disk/KERNAL services, scheduling and document/history commits |
| Kawari blitter / block operations | Brush pickup/stamping, masked compositing, rectangular copies/fills, feedback restoration and suitable zoom/pan transfers |
| Auxiliary 6502 | Bounded brush transforms, scan conversion, fill/pattern/effect work on allocated staging regions; keep the host responsive between job submissions |
| Hardware MUL/DIV | Transform coefficients, scale ratios, coordinate mapping, geometry setup and palette/range interpolation where register setup is cheaper than software arithmetic |
| REU, 128 KB–16 MB | Undo/redo, spare documents, large brushes, backing storage and staging; use DMA for transfers between REU and host RAM |
| VRAM | Resident display, packed brushes, worker code/stack/mailbox/scratch and active graphics jobs, all under one allocation plan |

MUL/DIV do not replace the drawing algorithms. Compute setup values once,
then use fixed-point increments or tables in inner loops where that is faster.
Benchmark total operation latency, including register setup, DMA, cache misses,
VRAM contention, synchronization and updating the canonical document.

## Verified worker memory constraint

The TC64 integration inspected at
`/root/chameleon/c64cart/chameleon64/rtl/kawari/coproc_sdram.v` maps the
auxiliary 6502's entire 64 KB address space to the **same 64 KB video RAM**.
It has a 4 KB cache, write-through buffering and invalidation on host/blitter
writes. `registers.v` connects its reads/writes to the shared VRAM port and
stalls port traffic during copy/fill/DMA/blitter work. Cached worker reads may
continue, so reset/hold and ownership rules still matter.

This is not an additional independent 64 KB pool to add to the VRAM budget.
If a later core provides separate worker RAM, detect/document that configuration
and give it a separate allocation. The current worker interface does not expose
the host's $d000 I/O space as ordinary worker memory; host register commands
and worker algorithms must be scheduled through the actual supported interface.

## Integration requirements

1. Reserve worker code, zero page, stack, mailbox and scratch explicitly.
   The current display + VRAM undo + brush arrangement uses all 65,536 bytes;
   move/reduce an allocation before loading worker code. Prefer REU-backed
   history when available; keep an explicit no-REU layout.
2. Reset/hold the worker while installing its program. Use a bounded command
   protocol with a job ID, operation, source/destination bounds, completion,
   error and cancellation state. A C64 reset must not leave old worker code
   writing over the next application's framebuffer.
3. Assign destination ownership for each job. Keep worker code, stack, masks,
   source data and visible output from overwriting each other. Serialize shared
   blitter and arithmetic registers; do not assume all engines can use the same
   port simultaneously at their peak rate.
4. Initially keep the host's document shadow authoritative: the worker prepares
   staged results, then a validated completion commits affected packed rows and
   history. A future VRAM-authoritative document model needs its own reviewed
   undo, UI-compositing and disk-I/O design.
5. REU DMA reaches host RAM; a direct REU-to-Kawari-VRAM path has not been
   established. Account for the host staging leg until an actual supported path
   is verified on VICE and the TC64.
6. Test with a worker left active, overlapping requests, clipped regions,
   interrupted/cancelled jobs, PAL/NTSC, no REU and each supported REU capacity.
   Measure input responsiveness and first-stroke undo as well as stamp speed.

## Present build versus planned work

0.4.0 implements the page allocator, bounded asynchronous auxiliary-6502 brush
jobs, and MUL/DIV coordinate-map preparation. See the implemented
[worker protocol and layouts](WORKER-PROTOCOL.md). It retains the blitter and
packed region synchronization from 0.3.3. The worker is reset between jobs and
receives explicitly owned buffers; it is no longer left permanently unused.
Larger-brush allocation, worker fills/effects and lower-latency no-REU undo
remain subsequent work. The current no-REU profile temporarily blanks and leases
display VRAM for transforms; the REU profile keeps the canvas visible.

## Geometry milestone (0.5.0)

Circles and ellipses use hardware MUL to prepare their integer midpoint state;
32-bit terms keep full-screen ellipses within range. Connected flood fill uses
packed CPU spans and Kawari block fills. In 0.5.1, no-REU fills use the existing
undo image to identify visited pixels and a CPU seed ring, so the display stays
visible. REU fills retain allocator-owned bitmap/seed buffers. Explicit overflow
recovery handles complex regions in either profile without corrupting the brush.
The auxiliary 6502 brush worker remains reset/idle while geometry uses shared
VRAM and arithmetic. See [geometry and banked-code details](GEOMETRY.md).



## Feedback and filled conics (0.5.1)

Filled circles and ellipses accumulate row extrema from the existing midpoint
boundary, then commit clipped packed spans with hardware block fills. Feedback
remains an outline and undo remains per gesture. MATTE/REPLACE brush blits now
clip their dimensions while preserving source stride and restoring brush size.

The retained PAL/no-REU VICE benchmark uses a 48x43 brush at x=240, y=100.
MATTE preview drawing changed from 585781 to 1164 emulated CPU cycles; stamping
changed from 572943 to 18561 cycles. These are individual operation phases,
excluding feedback removal and input. They describe emulator CPU timing, not a
physical TC64 frame-rate claim. Complete before/after cases are recorded in
`build/brush-performance.json`; mid-fill screenshots verify that display and UI
remain visible before the fill finishes. The TC64 milestone now runs v0.5.1 with its current live drawing, palette,
brush and undo preserved. Filled shapes, clipped feedback/stamping and no-REU
fill/undo passed native hardware pixel checks. Timing numbers above remain VICE
measurements; no physical frame-rate claim is inferred from them.

## Required-REU foundation (0.11.0)

The native allocator and first executable/data module paths are implemented.
The [REU kernel layout](REU-KERNEL.md) specifies the pinned system region,
four initialized 40 KiB layer records, bounded object transfers, shared RAM
overlay ownership and separate undo prefix. This does not add an independent
worker RAM pool or implement the layer compositor.

## FatBits milestone (0.13.0)

The new bounded zoom worker expands rows at 4x/8x in allocated VRAM source
and output leases, reusing packed rows vertically. The host remains responsible
for input, REU layer commits, history and composite generation. The blitter
copies completed magnified panes; dirty pixel commits update both projections.
The worker is reset before lease release and normal brush-worker reinstallation.
Unit execution checks all 9,728 output bytes and malformed headers/colors. A
native CPU fallback handles missing or rejected/expired auxiliary jobs. See
[FATBITS.md](FATBITS.md); physical frame rates remain a TC64 milestone measure.

## FatBits drawing (0.14.0)

FatBits uses the same native Bresenham and conic engines as normal drawing,
with document-coordinate callbacks into canonical REU layer records. The 6510
handles brush transparency, coverage changes, and the first-change history
snapshot. The auxiliary 6502 still prepares complete zoom panes for entry,
panning and scale changes; the blitter copies those prepared panes. This is
not a claim that the blitter independently edits REU-backed layers.

A 152-byte dirty bitmap tracks the maximum 32 x 38 source region. Blank bitmap
bytes skip eight cells at once; only changed zoom cells are refreshed. The 1:1
reference uses clipped packed row transfers. This avoids redrawing an entire
bounding box for a diagonal pixel stroke and removes the old point-list limit
for large brushes and filled shapes. Large edits remain synchronous; physical
frame-rate and input-latency measurements await an available TC64 milestone.
