# Polygon and filled freehand milestone (v0.8.0)

## Drawing

- `w` selects polygon outline; `Shift+w` selects solid filled polygon.
  Click vertices and right-click to close through the placed vertices, or
  click the first vertex. A polygon needs at least three placed vertices.
  The initial painting button chooses foreground/background; starting with
  the right button then placing remaining points with left-click produces
  a background-colored polygon.
- `Shift+d`, or the lower-right half of Continuous Freehand, selects filled
  freehand. Hold either painting button, trace the boundary, and release.
  The release coordinate is included and the boundary closes automatically.
- Polygon's diagonal halves select outline/filled just like the existing
  rectangle, circle and ellipse icons. Filled Freehand's existing icon half
  is now enabled; no extra toolbar buttons were added.
- Previews are VRAM-only. Run/Stop cancels them, and clicking the interface
  cancels before the requested UI action. Open menus and brush resizing have
  priority. Finishing a shape makes one snapshot. Back-to-back strokes do not
  require an idle frame between release and the next press.
- Outlined polygons use the current built-in/pattern/custom brush. Filled
  polygons and filled freehand use single-pixel boundaries and solid spans,
  retaining the selected brush and its size for future strokes.
- **255 vertices** are available per path. Stationary freehand samples are
  ignored. Exceeding the limit cancels the pending shape, displays a notice,
  and retains artwork and the previous undo. Run/Stop during rasterization
  leaves completed spans and the boundary with one full pre-shape undo.

## Rasterization and acceleration

`paths.inc` owns bounded vertex capture, mouse/button state, reversible
feedback, cancellation, one-shot history and scan conversion. `path-math.inc`
computes intersections using the FPGA's unsigned 16-bit MUL/DIV operations.
Endpoints lie in the current canvas, so `abs(dx) * deltaY <= 319 * 199 = 63481`
fits a 16-bit dividend. Horizontal edges are skipped; other edges use a
half-open Y interval. Each intersection stores floor X plus a nonzero
remainder flag. A stable sort and pairs of ceil-left/floor-right endpoints
implement the even-odd rule for concave and self-crossing polygons.

Closed Bresenham boundaries are rendered separately so horizontal/bottom
edges and integer vertices remain included. Filled spans update the packed
CPU artwork and use Kawari block fills, preserving partial boundary bytes.
The display stays enabled while rows are drawn; the existing geometry poll
updates input/cursor and permits Run/Stop cancellation. The auxiliary CPU's
worker protocol is unchanged, and paths never borrow its allocations.

## Memory

Six mutually exclusive workspace pages hold 255 entries each:

| CPU RAM | Active-path use |
|---|---|
| `$c800`, `$c900`, `$ca00` | Vertex X low/high and Y |
| `$cb00`, `$cc00`, `$cd00` | Sorted intersection X low/high and fractional flag |
| `$fe00-$feff` | Permanent intersection routine |
| `$ff00-$fff9` | Temporary test hooks; native vectors remain at `$fffa` |

The C8-CD pages otherwise serve disk/flood/worker staging. Those operations
cannot run concurrently with a pending path; disk entry regenerates its
header. The full `$e000-$e7ff` packed brush cache (0.10.0), 1536-byte packed brush budget,
32000-byte document and no-REU undo image are retained.

To fit the tools, static chrome now uses `chrome_codec.py`: an LZ stream over
9320 UI bytes, excluding canonical canvas bytes. Both VRAM cursors skip the
canvas; short source distances use hardware DIV by 160 to recover row/column.
All backreferences point to already emitted UI bytes, including across skipped
canvas rows. The independent decoder rejects canvas sources and checks the
entire template against arbitrary artwork. Native emitters never write the
CPU document. The build is still under 25KB and loads through `$68ff`.

## Validation and hardware state

`test_paths.py` uses exact Fraction intersections and an independent boundary
oracle for 36 randomized/concave/self-crossing/boundary cases. It covers
FG/BG, close/cancel/release coordinates, brush retention, workspace limits,
partial-fill cancellation and consecutive strokes.

`vice_paths.py` checks every display/document pixel on PAL and NTSC with no
REU, 128KB and 16MB. It captures a native fill in progress to detect blanking;
checks custom-brush outlines and filled tools; and starts 16MB history at
slot 511 to verify the upper bank and ring wrap. Full existing graphics,
worker, geometry, brush-edge, UI and disk suites are also required by
`package.py`. Test hooks now use FF00 so FE00 resident code is preserved,
including before/after native file operations.

The TC64 remains on v0.7.0 with **16MB REU / 512 undo slots enabled**. Its
current drawing, palette, brush and existing undo were preserved during the
live migration, and a two-level snapshot/undo test across a bank boundary
passed. v0.8.0 is tested on `<VICE_HOST>` under
`/root/kawari-paint-v080-final`; it awaits a separately requested TC64 milestone.
