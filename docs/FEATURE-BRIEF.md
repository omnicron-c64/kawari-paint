# Product direction and hardware budget

The user's December 10, 2026 brief is the product direction. The selected next
milestone is **drawing tools, custom brushes, and full-canvas view**. Features
below are requirements or planned work, not claims that every feature ships.

## Hardware facts that constrain the design

- The blitter, auxiliary 6502, hardware MUL/DIV and REU are primary resources
  for the DPaint parity work. Use the [acceleration plan](ACCELERATION.md) for
  task allocation, worker lifetime and shared-memory budgets.
- In the inspected TC64 integration the auxiliary 6502's 64 KB address space
  maps to the same VRAM, with a 4 KB cache. Budget worker code/stack/scratch
  inside that pool; do not count it as a second independent 64 KB RAM bank.
- Kawari 1.20 provides packed-pixel 320×200×16, 640×200×4 and 160×200×16 modes.
  These are attribute-free; a planar rendering backend is not required.
- The first two modes use 32,000 bytes per image. 160×200×16 uses 16,000.
  Two 32 KB allocations consume almost all 64 KB VRAM. They provide two pages
  or one spare/undo page, not a multi-level full-screen undo stack.
- The blitter copies rectangular regions with transparency and OR/AND/XOR.
  It has no built-in clipping, rotation, scaling, circle or flood-fill commands.
  Those features need software algorithms, possibly using blits and arithmetic.
- RGB palette entries have three 6-bit components. HSV controls are an editor
  representation converted to RGB; composite output has separate luma/phase/
  amplitude controls. Palette edits must not enable EEPROM persistence.
- PAL and NTSC need separate timing budgets. 60 fps brush manipulation, raster
  palette changes, and split-screen zoom are performance targets to measure.
- The C64 has no F10. Use Space for the UI toggle and supported C64 function
  keys for extra commands. M/J input shortcuts must migrate deliberately before
  M means magnify and J means jump-to-spare-page.

Reference: the locally retained 1.20 register specification in the test bench,
and [upstream Kawari](https://github.com/randyrossi/vicii-kawari).

## Milestones

| Milestone | Planned acceptance |
|---|---|
| Drawing foundation / v0.2 | Implemented: separate document/UI, Space full canvas, Bresenham, FG/BG symmetry, eyedropper, pen sizes, lines/rectangles, up-to-32×32 brush pickup, matte/color stamping, flips/rotation/scale, blitter fast paths, clipped fallback, REU and single-level VRAM undo |
| Reliable documents / v0.3 | Implemented: named SEQ `.KWP` save/load, RGB and inks, CRC16, transactional validation, drive selection, disk errors and VICE round trips. Future extensions: palette ranges, raster tables and additional modes |
| Brush feedback / v0.3.3 | Implemented: full-color floating brush, clipped clean removal, packed readback after hardware stamps, idle/stationary-stamp suppression; supplied DPaint source drives the [parity plan](DPAINT-PARITY.md) |
| Shared VRAM / v0.4.0 | Implemented: page ownership, REU/no-REU layouts, asynchronous auxiliary-6502 brush transforms, MUL/DIV maps, validated atomic commit, cancellation/deadline and rollback; [protocol](WORKER-PROTOCOL.md) |
| Drawing increment / v0.4.1 | Implemented: FPGA block-filled rectangles, reversible preview and undo, Shift+R shortcut, opaque Replace brush painting and feedback |
| Geometry / v0.5.0 | Implemented: midpoint circles, bounding-box ellipses, reversible previews, connected scanline flood fill, bounded VRAM scratch with overflow recovery, cancellation and undo |
| Filled geometry and feedback / v0.5.1 | Implemented: block-filled circles/ellipses, clipped edge blits, visible no-REU fill using undo-image visitation and CPU seeds |
| DPaint-style UI / v0.6.0 | Implemented: standard seven-menu bar, two-column icons, split hollow/filled selectors, presets/patterns, drag resize, dotted/continuous freehand, persistent custom brush and right palette |
| Curve, spray, pointer / v0.7.0 | Implemented: two-stage quadratic curves with current brush and undo, circular spray with size/density controls, capability-gated enhanced three-color pointer and layered full-resolution fallback |
| Paths / v0.8.0 | Implemented: polygon outlines/fills, filled freehand, concave/even-odd conversion, previews/cancellation/undo, current-brush outlines and bounded path storage |
| REU kernel / v0.11.0 | Implemented: 512 KB minimum, protected allocator/undo regions, four initialized pixel/mask reservations, bounded data DMA, REU-loaded palette code and chrome, context/size/checksum guards; actual layer editing and compositor remain pending |
| Graphics backends and menus | 320×200×16, 640×200×4, 160×200×16; crisp 80×25 modal menus/browser; later raster-split UI with measured PAL/NTSC schedules |
| Palette editor / v0.10.0 | Implemented: live six-bit RGB for all 16 slots, reversible RGB/YUV preview, YUV-only RGB working palette, black-level-aware conversion using MUL/DIV, and native disk round trips |
| Color studio | HSV editing, Pepto/Colodore presets with provenance, palette spread, cycling ranges, shade/tint and stencil; optional raster palette timeline |
| Brush studio | Lasso/masks, larger brushes, matte/color/smear/shade, rotation/scale, tiled stamps; accelerated paths benchmarked with fallbacks |
| Pixel studio | Airbrush, brush sizes, dither patterns, gradient fills, symmetry, Shift constraints, 8× FatBits and pan |
| Game assets and compatibility | 8×8 / 16×16 / 24×21 grids, tile/sprite slicing; legal stock hires/multicolor editing and conversion; KOA/ART/raw exports with documented format variants |
| REU studio and hardware release | Redo, spare page, animation and onion skin; Koala/paddle calibration and acceleration; real input/REU/disk hardware validation |

## Storage policy

The CPU owns a 32,000-byte document shadow. Interface pixels never enter the
document or undo snapshots. The visible VRAM page is a composition of document
and optional UI; hiding the UI restores the obscured pixels from the shadow.
REU history remains the primary multi-level store (4–512 32 KB slots).

In v0.3.2, brushes use VRAM `$fa00–$ffff` with dynamic packed stride and a
1,536-byte budget, up to 64 pixels per axis. The no-REU backup occupies
`$7d00–$f9ff`. Oversized selections are rejected without cropping. A future allocator
must handle larger brushes, alternate resolutions, FatBits scratch, font/matrix
storage and spare pages explicitly, with no silent overlap. Brush transparency
is recorded when picked up; the current background remains the right-button
paint color. Native files must retain both values.

## Input direction

Prefer D (dot/freehand), V (line), R (rectangle), B (pick up brush), comma
(eyedropper), Space (UI), X/Y/Z (brush transforms) and +/- (brush scale/size).
Circle, fill, magnify and spare-page shortcuts join their features when ready.
Keep a visible input-device selector so tool shortcuts do not strand a user
without pointer control. Provide left/right color selection in the palette and
matching foreground/background painting with the active brush footprint.
