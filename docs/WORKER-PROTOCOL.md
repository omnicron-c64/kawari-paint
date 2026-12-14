# Shared VRAM allocator and brush worker — 0.4.0

The native program now runs flips, 90-degree rotation, half/double and the
native resize API on the auxiliary 6502. The host prepares coordinate maps
using the FPGA MUL/DIV registers; the worker performs the pixel transform.
This is an implementation milestone, not a claim of full DPaint parity.

## Memory ownership

`vram_owners` at C64 `$c000–$c0ff` assigns one owner to each 256-byte VRAM
page. `vram_claim` validates the complete range before claiming any page.
`vram_alloc` finds contiguous free pages; failed/exhausted allocations leave
ownership unchanged. `vram_free` releases an owner's reservations and
`vram_owned` verifies them. Mutating allocator calls are rejected during a
worker transaction. Owner IDs are 1 display, 2 packed brush, 3 worker system,
4 source, 5 destination, and 6 VRAM undo; zero means free.

| Resource | Without REU, idle | With REU |
|---|---|---|
| Canvas | `$0000–$7cff` | `$8000–$fcff` |
| Full-document undo | `$7d00–$f9ff` | REU slots |
| Packed brush | `$fa00–$ffff` | `$7a00–$7fff` |
| Worker zero page, stack, program and mailbox | Temporarily leases display pages `$0000–$05ff` | Permanently reserved `$0000–$05ff` |
| Transform input/output | Contiguous 16-page allocations inside the leased display | Contiguous 16-page allocations in free VRAM |

The 320×200 packed mode selects its 32 KB graphics bank with `$d038` bit 0.
`$d037` remains `$50`; its low character-generator bits do not move this
bitmap. Every plotting, UI, blitter and preview path uses the selected canvas
and brush bases.

Without an REU the canvas is blanked while its VRAM is leased, and rebuilt
from the canonical C64 document afterward. Undo and packed-brush allocations
stay protected. With an REU the canvas remains visible; source/destination
allocations are outside it. Worker code remains resident but reset between
jobs, and is reinstalled on submission because native disk loading may use
the graphics RAM as an inactive staging area.

## Mailbox and transaction

The worker has its own VRAM zero page and stack. Its program starts at `$0200`
and must end before `$0500`. The fixed mailbox starts at `$0500`:

| Offset | Meaning |
|---|---|
| 0–2 | `KW`, protocol version 1 |
| 3 | Job sequence, modulo 256 |
| 4 | 1 submitted, 2 running, 3 complete, 4 worker error |
| 5 | 1 flip X, 2 flip Y, 3 rotate clockwise, 4 double, 5 half, 6 resize |
| 6–7 | Original width/height |
| 8–9 | Requested width/height |
| 10–11 | Source/destination VRAM high bytes; each owns 16 pages |
| 12 | Worker error code |
| 13 | Acknowledged job sequence |
| 14 | Completed rows |
| 15 | Exclusive scratch-region upper page: `$7d` without REU, `$7a` with REU |

X/Y coordinate maps occupy `$0540–$057f` and `$0580–$05bf`. Both buffers use
64-byte unpacked rows. The worker checks magic, version, operation, nonzero
dimensions <=64, region bounds/nonoverlap, source coordinates and pixel indices.
It writes completion only after every output pixel and the acknowledgement.

The host validates the reply against its frozen descriptor and verifies both
allocation owners. It reads and validates output into a **packed C64 staging
buffer at `$c800–$cdff`**, then commits the brush. Invalid results never modify
the old CPU brush. Canvas, RGB palette and history are not transform outputs.
Native disk operations cancel outstanding jobs before reusing their workspace;
their header/palette is captured afresh after worker staging.

The main loop polls asynchronously and continues sampling the pointer. Painting
and tool commands wait while a job owns VRAM. Run/Stop cancels; a fixed
120-frame deadline catches stuck jobs. Completion resets the worker, releases
temporary reservations and consumes held buttons until released. Error or
cancellation restores the old brush and display, leaving history intact.

Host diagnostics: `worker_error` 1 timeout, 2 unavailable worker, 3 allocation
failure, 4 cancelled, 5 worker-reported failure, 6 invalid result/ownership.
The UI displays BUSY or JOB ERR; oversized brushes retain the TOO BIG message.

## Math and loading

Unsigned MUL is `$d033=0`, DIV `$d033=1`; operands are big-endian at
`$d02f/$d030` and `$d031/$d032`. The result's low word is read from
`$d031/$d032`; DIV returns its remainder in the upper word. A fixed settling
interval covers hardware divider latency, and zero divisors are rejected
before issuing a command. Half preserves every-second-pixel sampling, double
uses divide-by-two maps, and resize uses `floor(coordinate*oldSize/newSize)`.
Simple flips and 90-degree rotation use coordinate subtraction/swapping.

The 0.10.0 compact PRG is 28,673 bytes. Relocated code/data includes the
worker driver at `$c100–$c7ff` and the palette requester at `$e800–$efff`.
The CPU custom-brush cache is packed with a fixed 32-byte row stride at
`$e000–$e7ff`. Worker VRAM source/destination images retain their unpacked
64-byte row stride; the host packs/unpacks at the boundary. The existing
1,536-byte packed VRAM capacity and native KWP files are unchanged.
A 64-byte RGB working palette occupies the free driver tail, separate from
worker code and mailbox, for cores without programmable RGB registers.

## Validation

`tools/test_worker.py` checks allocation properties, both layouts, all six
transforms, bounded writes, MUL/DIV, missing hardware, rejection of concurrent
requests and rollback/recovery for malformed, cancelled and stalled jobs.
It runs a separate 6502 instance over shared VRAM, rather than calculating
the transform in Python.

`tools/vice_worker.py` executes the real VICE auxiliary CPU on PAL/NTSC with
and without REU. It checks maximum-size rotation, sequence wrap, native loader
relocation, arithmetic vectors, stale completions, invalid pixels, timeout,
cancellation, malformed worker bounds/opcode, recovery and retained history.
The graphics and disk runners cover all REU sizes, D64 boot, actual frames,
and native save/load immediately after a worker transform.

TC64 cache/arbitration behavior and physical cancellation remain milestone
hardware checks. Emulator/model success is recorded separately from hardware
validation; the existing TC64 session must be backed up before any update.


In v0.9.0, a missing auxiliary-CPU interface uses a main-CPU fallback for
validated 90-degree rotations. The preferred auxiliary path remains unchanged.
The fallback stages packed output in the same bounded workspace and commits
only after the complete source has been read.
