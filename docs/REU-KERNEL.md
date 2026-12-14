# Required REU kernel, layers and modules — 0.13.0

The application requires 512 KiB–16 MiB REU at startup. Smaller or absent
hardware stops before allocating or clearing artwork. Capacity probing restores
its probe bytes. Refresh Info preserves allocations and history.

## Address spaces

The upper **448 KiB**, or 56 pages of 8 KiB, forms the application arena. Its
base bank is physical capacity / 64 KiB minus 7. The prefix is a ring of
64 KiB painting-undo frames. Slot counts are 1 / 9 / 25 / 57 / 121 / 249 for
512 KiB / 1 / 2 / 4 / 8 / 16 MiB. `reu_total_slots` retains the original
physical count in 32 KiB units for capacity display; it is not undo depth.

| Owner | Relative pages | Reservation |
|---|---|---|
| 1 | 0–7 | System/module/context, 64 KiB |
| 2–5 | 8–12, 13–17, 18–22, 23–27 | Four live layer records |
| 6 | 28–31 | Brush reservation / UI backing scratch, 32 KiB |
| 7 | 32–35 | Clean visible composite, 32 KiB |
| 8–11 | 36–40, 41–45, 46–50, 51–55 | Four load-staging records |

Owners 1–11 are pinned. The allocator retains checked owner descriptors and
all-or-nothing span checks. Handles 12–15 are general-purpose IDs, but this
layout reserves every arena page, so an additional allocation fails cleanly.
Future features must explicitly rebudget the arena rather than borrowing undo.

Each layer allocation is 40 KiB, with 32,000 packed pixel bytes at offset zero,
8,000 MSB-first coverage bytes at `$7d00`, and 960 padding bytes at `$9c40`.
The object I/O API denies padding for both live and staged layer records.
Layer zero starts opaque; the other three start transparent. The CPU shadow
`$4000–$bcff` contains the active layer's pixels. Its coverage is cached in
VRAM `$0600–$253f` within a pinned `$0600–$25ff` reservation (owner 10).
Inactive layers remain in REU. The clean composite is separate from UI and
floating feedback. See [the workflow](LAYERS.md).

`reu_object_dma` takes A=handle and X=`$90` stash or `$91` fetch, with words
`rk_object_offset`, `rk_cpu`, `rk_length`. It validates ownership, complete
span, nonzero length, object bounds, addition overflow and CPU destinations
before DMA. System owner 1 is private. Legal buffers are `$4000–$bcff`,
`$c800–$ceff` and `$e000–$e7ff`. While a module is active, workspace DMA stops
at `$caff`. Internal module/context and history transfers use private paths.
All REU APIs run with `$01=$35` and interrupts disabled.

## Undo and compaction

A frame stores the active/destination pixels, all four masks, and an eight-byte
selection/visibility/lock/backdrop/order header at `$fa00`. The active mask
starts at `$7d00`; the other three masks start at `$9c40` and are stored in
layer-number order with the active layer omitted. Data ends at `$fa00`.

Compaction leaves the source pixel indices behind zero masks. Restoring the
destination pixels plus all masks therefore undoes a four-layer merge without
copying 160 KB per history entry. REU-to-REU copies use 1000-byte chunks through
saved workspace. The CPU buffer and modal state are restored afterward. Ring
metadata and slot bounds are checked before transfers can reach the arena.
Painting undo does not replace independent palette edits or rename layers.

## Modules and context

| ID | Image | System offset | CPU window |
|---|---|---|---|
| 1 | Compressed chrome | `$0000` | `$c800`, at most `$0700` bytes |
| 2 | RGB/YUV conversion and gradient setup | `$0800` | `$cb00–$ceff`, `$0400` bytes |
| 3 | Project I/O and Layers requester | `$4000` | `$8000–$b3ff`, bounded image |
| 4 | Dirty rectangle compositor | `$0c00` | `$cb00–$ceff`, `$0400` bytes |
| 5 | FatBits editor/renderer/worker image | `$8000` | `$8000–$b3ff`, bounded image |
| 6 | UI renderer and backing operations | `$b400` | `$cb00–$ceff`, `$0400` bytes |
| 7 | RGB/range editor and Spread, disk-loaded | `$c000` | `$8000–$b3ff`, at most 8 KiB cached |
| 8 | Brush pickup/setup/spare services, disk-loaded | `$7400` | `$cb00–$ceff`, `$0400` bytes |

The PRG carries bootstrap images 1-6. Startup caches them before clearing the
CPU document. Modules 7-8 load lazily from the matching program disk. Image 3 follows the first two images at `$8400`; image 4 follows
it on the next page boundary. Exact addresses and lengths are generated in the
build manifest. The bootstrap never overlaps relocation destinations.

Each load validates its ID, loader lock, size and rolling two-byte checksum.
No corrupt image is dispatched. Code runs from CPU RAM, not directly in REU.
Palette register access, cycling, painting, input, loaders and host callbacks
stay resident; conversion and gradient setup use module 2. Geometry remains banked under I/O.

All seven shared workspace pages have independent backing slots:

| User | System offset |
|---|---|
| Chrome | `$1000` |
| Palette | `$1800` |
| Large modal requester | `$2000` |
| Compositor | `$2800` |
| UI executable | `$3800` |
| History-copy workspace | `$3000` |
| Brush executable | `$7800` |

The large requester borrows part of the active CPU canvas after flushing it to
REU. It stages serial data in `$4000`, not in the executing window. Exit jumps
to resident code before restoring the canvas. The painter's zero-page and low
RAM are restored on success, failure and cancellation. Modal helpers bracket
bank switches with interrupt guards: KERNAL I/O can enable IRQs, and RAM-mode
IRQ vectors must never be exposed while interrupts remain enabled.

The compositor normally reads active pixels from CPU RAM. Inside the large
modal module it reads all layers from REU, so compaction cannot sample overlay
instructions as artwork. Workspace contexts preserve curve/polygon arrays and
palette/filename state during nested composition and history operations.

## Interface backing store (0.12.1)

Owner 6 currently holds cached UI edge strips and popup backing at their
packed screen offsets. It is scratch: custom brush pixels remain in the
existing CPU/VRAM brush cache. Closing a popup restores its captured rectangle;
hiding the UI captures current chrome edges and restores those edges from the
clean owner-7 composite. Showing it restores owner-6 edges and current status.
Any future brush resource using owner 6 must explicitly coordinate this lease.

The Layers modal borrows saved CPU $0340-$03ff for its pointer masks. Enhanced
planes temporarily use VRAM $0600-$067f after the active coverage has been
flushed to REU. This avoids the normal $fd00 pointer planes, which overlap the
modal's $fa00-$feff low-RAM backup. Exit restores low RAM, active coverage,
graphics and normal pointer storage before enabling the display.

## Executable UI and FatBits modules (0.13.0)

Resident UI entry points are small dispatchers. Module 6 streams compressed
chrome through a 256-byte C800 input buffer and verifies its full checksum
before decoding. Nested status/menu calls reuse the executing UI image; the
outer call saves/restores all seven workspace pages. Busy/uninitialized calls
are rejected before DMA, and error notices avoid recursively loading bad code.
Small executable modules 2, 4 and 6 require exactly 1 KiB; large images 3 and 5
remain bounded by $3400 bytes. Module IDs 1-6 and both rolling sums are checked.

FatBits shares the large CPU window with project I/O and layer requesters.
Nested large overlays are rejected. Its source image $8000-$b3ff is disjoint
from module 3's $4000-$73ff reservation and module 6 at $b400-$b7ff in system
REU. Bootstrap addresses are generated by image sizes, and the complete PRG is
checked against the safe C800 bootstrap bound after delayed relocations.

While FatBits executes, canonical pixels/masks stay in REU, and the compositor
updates clean owner 7 without writing the normal screen projection. Both
viewport panes are derived displays; grid/locator bytes never enter art or undo.
See [FatBits controls and leases](FATBITS.md).

## FatBits drawing callbacks (0.14.0)

Resident `dot` and `filled_x_ready` dispatch through two vectors only while
`fb_active` is set. Module 5 supplies document-coordinate brush/pixel and solid
span callbacks; the existing resident/banked line and conic engines remain the
raster definitions in either view. Preview/restore phases touch zoom feedback
only. Commit updates canonical active-layer pixels and coverage through checked
REU object DMA; a first changed pixel captures one gesture snapshot. The module
never calls the normal CPU-shadow plotting path while borrowing that shadow.

Scratch `$4400-$4497` is a 152-byte bitmap for the maximum 32 x 38 zoom region.
It replaces the old bounded point list, so large brushes and filled geometry
cannot overflow a feedback queue. Compositing occurs once per edit batch, sparse
zoom cells are refreshed, and reference rows use clipped packed transfers.
Neither the REU arena nor VRAM leases grow. The current bootstrap ends at
`$bc00` exclusive, below the `$c100` relocation destination.

## Palette modules and boot packing (0.15.0)

Module 7 shares the checked large window with project I/O and FatBits. Its
requester flushes the active canvas to REU before borrowing it, and returns
through resident code before restoring that canvas. RGB/YUV Cancel and its
20-byte settings backup are independent of painting undo. Configuration stays
in resident main RAM, outside KERNAL's low-RAM text workspace. File code keeps
its own default-settings constant so CINT cannot turn settings into text.

Modules 5 and 7 carry LZ bootstrap images. Their cached/executable images remain
raw and checksummed. Literal packets use count-1 (0-127); match packets use
0x80|(count-3) and a little-endian backward distance. Matches can overlap. The
decoder checks input/output budgets and distances; the builder checks separation.
The bootstrap ends at $c100 exclusive here. Worker-extension and BD00 toolbox
relocation now occur after caching all sources, allowing future packed payloads
below $c800 without being overwritten during startup.

Gradient thresholds are computed once per shape using module-2 MUL/DIV. Pixel
painting uses bounded comparisons. Conic extrema survive the swap through the
$1800 palette workspace context; composition uses its separate $2800 context.
Preset rendering moved into module 6. Its status wrapper skips another load
while reporting a module error, preserving the error and preventing recursion.

Cycling keeps canonical RGB and raw YUV bases and writes rotated display slots.
No additional VRAM leases, REU arena pages or history frames are reserved.

The current resident boundaries are main $3ff8 (8 bytes before the canvas),
services $efe0 (32 bytes), low requesters $06a1 (31 bytes), geometry host
$f3f1 (15 bytes), and toolbox events $bff3 (13 bytes). Further persistent
features need another budget/module pass; the large palette overlay still has
room for requester operations without adding resident code.


## v0.16.0 disk and brush overlays

Native brush save/load, spare restore and center/corner handles are implemented.
Palette and brush disk modules now occupy bounded REU cache slots; four layers
and the 512 KB minimum are retained. See [brush controls](BRUSHES.md) and
[disk formats and system-bank allocations](DISK-MODULES.md). KWP2/PCR1 remain
compatible. TC64 was not contacted for this milestone.
