# Curves, airbrush and three-color pointer (v0.7.0)

## Artist interaction

`q` or the Curve icon selects a quadratic curve. Drag the start/end chord,
release, move the pointer to set its bend, then left-click to commit. The
preview never edits the canonical artwork. Right-click or Run/Stop cancels;
leaving the canvas cancels before the UI processes a click. Open menus and armed brush-resize gestures take priority over curve input.
The first painting
button supplies the ink and custom-brush foreground/background behavior.
The selected brush stamps along the finished curve, including transparent
custom brushes. There is one snapshot at commit, none during feedback/cancel.

`a` or the Airbrush icon sprays the current brush continuously while a painting
button is held, including stationary accumulation. Left uses foreground,
right uses background. Four nozzle radii (2/4/8/16) use an independent nozzle index; +/- adjusts them without resizing
the current brush. Right-click
the icon cycles 1/4/8/16 sample attempts per display frame. The status bar shows
the rate. Out-of-circle attempts are rejected, so the number of actual dots
is lower; random hits can also overlap. Painting is clipped to the canvas and
one undo snapshot covers each continuous in-canvas gesture.

## Implementation

`creative-tools.inc` owns curve input stages, preview erasure, ink/button
retention, cancellation and spray. `curve-engine.inc` executes under I/O in
RAM bank `$34`; callbacks expose I/O only around hardware math and drawing.

The curve evaluates nonnegative integer Bezier weights at 1/32 intervals:
`((32-t)^2 P0 + 2t(32-t) P1 + t^2 P2 + 512) >> 10`.
The weights sum to 1024. Each coordinate accumulates hardware 16x16 MUL
results in 24 bits, which bounds all 320x200 intermediates safely. Existing
Bresenham connects each rounded point to the next. Preview uses canonical
pixels for reversible feedback; commit uses the existing pen/custom-brush
path and hardware blitter when applicable. The auxiliary CPU's worker
protocol and allocation rules are unchanged.

Spray uses a nonzero 16-bit Galois LFSR, bounded square samples and a tiny
square table for circular rejection. Samples use the existing pen/pattern or custom-brush stamp path. Sparse
single-pixel samples use direct packed writes; custom brushes use the blitter
where its matte/replace path applies. No rendering mode is disabled while spraying.

Filled-conic extrema now reuse `$c800-$ccc7`, mutually exclusive with file
and flood operations. Menu strings/spray tables moved to `$f800-$fcff`, with
permanent sprite masks in `$fd00-$fdff`. The compact PRG extends to `$67ff`;
startup copies the extra payload before clearing the artwork.

## Enhanced pointer and VRAM ownership

`pointer_assets.py` draws an original 16x16 Workbench 1.3-inspired arrow,
padded to native 24x21 sprite masks. It uses palette slots 0/1/2 for outline,
highlight and body. The document palette is not changed by pointer setup.

The inspected enhanced VICE source declares capability `CAP_HI` bit 1 at
overlay `$88`, sprite enable `$e0`, base-MSB `$e1`, and per-sprite base `$e8`.
Extra-plane addressing is `((base + legacyPointer) & 511) * 128`; plane 1
occupies its first 64 bytes and plane 2 the second 64. The active legacy
pointer is `$1b`, selecting `$06c0` as plane 0 in CPU RAM. Extra palette
entries 1/2/3 map to artwork slots 0/1/2 via overlay `$d0/$d1`.

With REU, owner 9 reserves VRAM page `$fd`; the extra planes occupy
`$fd00-$fd7f` (base `$1df`). With no REU, the existing brush reservation's
unused last 128 bytes at `$ff80-$ffff` (base `$1e4`) are lent only when its
packed payload is at most 1408 bytes. These are byte-range suballocations
inside owner 2; its six-page reservation and 1536-byte maximum remain intact.
A larger brush disables enhanced sprite 0 and enables three aligned,
disjoint hires masks at CPU `$0700/$0740/$0780`. Shrinking the brush restores
enhanced rendering. No history, brush pixels, worker allocation or canvas
storage is sacrificed. Capability-absent cores use the same layered fallback.

Coordinates/hotspot are identical for all three sprites, including the
9-bit X transition. The outer top-left pixel is the hotspot. Cursor setup
is cached by stride/height/validity/REU tuple and is deferred during worker
jobs. The masks are copied at startup and after every disk dialog, because the
KERNAL text screen overlaps their CPU sprite locations. `$fd00-$fdff` is
permanent source data; monitor hooks use `$fe00` and stay below vectors.

## Validation

`test_creative.py` executes the shipped 6502 bytes against independent Python
Bezier/Bresenham, LFSR/circular-nozzle and sprite-bitplane oracles. It checks
48 randomized curves, foreground/background custom brushes, two-stage
feedback/cancel/undo, 20 spray size/edge cases, background erasure, controls,
capability/address/palette setup, maximum-brush fallback and sprite X MSBs.

`vice_creative.py` compares every logical pixel in screenshots and the full
canonical document after previews, commit/cancel, stationary/edge/background and current-brush
spray, undo, pointer movement and maximum-brush fallback. Four enhanced
PAL/NTSC + 0/128KB REU profiles and two original-1.20 fallback profiles are
kept separate in the report, each with its actual emulator SHA256.
`vice_pointer_disk.py` additionally checks native save/load/save, failed saves,
CPU masks, enhanced VRAM bitplanes and sprite enable with and without REU. The
isolated host directory is `/root/kawari-paint-v070-final` on `<VICE_HOST>`.

This milestone passed VICE and the requested TC64 upload checks. The current
live v0.6.0 drawing, palette, custom brush and undo were migrated to v0.7.0
exactly; physical curve/spray/fullscreen checks passed, enhanced pointer
planes/registers were verified, and the native loop resumed.
