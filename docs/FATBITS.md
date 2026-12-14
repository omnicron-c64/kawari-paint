# FatBits drawing - 0.14.0

Press **M** or click the **Magnify** icon to enter FatBits. The left pane is a
cropped **1:1 reference view** (128 x 152 pixels). The right pane magnifies a
32 x 38 region at **4x**, or a 16 x 19 region at **8x**. The white rectangle in
the reference pane marks the magnified region. The document remains 320 x 200.

## Mouse and joystick controls

- Paint in the right pane: left button/fire uses foreground; right mouse
  button uses background. Motion between samples joins pixel or custom-brush stamps.
- Click the reference pane to center the editing pane on that source pixel.
- Click **4X**, **8X**, **GRID**, the four pan arrows, or **1 / 2 / 3 / 4**
  beneath the panes. Selected zoom, grid and layer controls are highlighted.
- The right-side palette selects foreground/background with left/right click.
- The toolbox Grid icon toggles the zoom grid. Magnify exits; Zoom switches
  4x/8x. The Undo icon undoes the last painting gesture.
- Click a top menu to leave zoom and return to the normal menu interface.

The existing 1351 or joystick input setting and joystick speed apply. Select
mouse/joystick in Prefs before entering. FatBits supports pixel/custom-brush
freehand, straight lines, and outline/filled rectangles, circles and ellipses.
The matching toolbox icons work, including diagonal filled regions. Click the
last built-in-brush cell to restore the custom brush. The previous
tool, custom brush selection, pen preset and hidden/shown UI preference return
when leaving zoom. Ink and intentional layer-control changes persist.

## Keyboard controls

| Key | Action |
|---|---|
| M, Run/Stop, Return, Space | Return to the normal view |
| + or = / - | Select 8x / 4x |
| G | Toggle grid |
| Cursor right/down | Pan right/down; hold Shift for left/up |
| Back-arrow / up-arrow | Pan left / up |
| N | Center the view on the page |
| 1-4 | Select active layer |
| O / L | Toggle active visibility / lock |
| I | Toggle coverage eraser |
| D / B | Pixel pen / restore custom brush |
| V | Straight line |
| R / Shift-R | Outline / filled rectangle |
| C / Shift-C | Outline / filled circle |
| E / Shift-E | Outline / filled ellipse |
| F1 / Shift-F1 / F3 | Matte / Color / Replace brush mode |
| U | Undo one painting gesture |
| , | Pick the visible artwork color beneath the pointer |

Comma with right mouse held picks the background ink. Grid lines and locator
feedback never affect picking. To avoid the shared C64 keyboard/mouse wiring
reading a paint press as M or a digit, release painting buttons before using
other shortcuts. Entry/exit consume their activating keys until release, so
a held M does not immediately close or reopen the mode. Space returns to normal view; another Space hides/shows its UI.

## Layers, transparency and undo

Painting changes only the active layer's packed pixels and coverage mask.
Hidden or locked active layers reject painting without consuming undo. Ordinary
background-color paint stays opaque; I removes coverage and reveals lower
visible layers. All 16 color indices, including zero, remain real paint colors.

Both panes show the same visible composite. Undo is per gesture, including
interpolated pixels, and uses the existing REU history. View changes, grid and
panning do not consume undo. The 512 KB profile still has one undo slot; larger
REUs retain the existing 9-249 slots. KWP2 project files are unchanged: save
preserves layer artwork and palette, while zoom/grid/origin are session views.

## Rendering and storage

- Module 5 executes at $8000 in the large overlay window. Active pixels and
  masks are flushed to REU before that window borrows canvas RAM. During zoom,
  REU layer records remain authoritative; exit restores the CPU shadow.
- A 1,216-byte maximum source stage leases VRAM $2600-$2bff (owner 11).
  The packed 128 x 152 output leases $2c00-$51ff (owner 12, 9,728 bytes).
  Claims are atomic; cancellation/failure frees only successfully owned spans.
- The auxiliary 6502 expands packed rows in shared VRAM. Each source row is
  expanded once and its packed output reused vertically. It has a bounded
  mailbox contract with dimensions, sequence, progress and completion checks.
- The blitter copies a completed pane to the display. Pixel commits refresh
  only changed zoom cells using a bounded 152-byte dirty bitmap; reference
  changes use packed row transfers rather than individual pixel reads. MUL is
  used for cell and fallback row addressing.
- Missing/failed auxiliary jobs use a slower 6510 renderer. Worker replies and
  deadlines are checked before display, and the worker is held reset before
  releasing its leases or reinstalling the normal brush-transform program.
- The existing 448 KiB REU arena contains all new images. Minimum REU remains
  512 KB. No source records, load staging, brush cache or history banks are
  borrowed for view storage.

This first FatBits milestone does not promise 60 fps. Initial entry and panning
prepare a fresh pane; painting is disabled while that view is pending so edits
cannot use a stale mapping. The pointer and view controls remain polled during
auxiliary jobs. The synchronous fallback is slower. TC64 timing/input testing
is reserved for the completed hardware milestone.

## Brushes and shape gestures

Select a custom brush in the normal view before entering, or press B/click the
custom-brush cell in FatBits. Its top-left handle maps to the source pixel
under the pointer. A white footprint rectangle follows the idle pointer in the
zoom pane; the normal pointer is still visible. The footprint is clipped to the
page and zoom pane. It is feedback only, never stored in the project or undo.

Matte skips the pickup background key, Color paints that silhouette in the
foreground, and Replace includes every brush pixel, including the key color.
Right-button painting uses background ink. I removes coverage through the same
silhouette (or the whole rectangle in Replace). Brush pixels outside the zoom
pane still paint the document, clipped at 320 x 200. The existing 64-per-axis /
1,536-packed-byte limit applies (for example 64 x 48 or 48 x 64).

Drag line, rectangle, circle or ellipse tools in the zoom pane. White pixel
feedback follows the drag without changing any layer. Release commits one undo
step with the press-time foreground/background ink. Circles use a center and
radius; ellipses/rectangles use two bounding-box corners. Outlines can use the
selected custom brush; filled shapes use solid ink. A view/layer/tool change or
exit cancels an unfinished shape. Moving outside the editing pane retains its
last valid endpoint; releasing there commits that endpoint.

O (visibility) and I (coverage erase) replace the earlier zoom-only V/E bindings
so DPaint's V line and E ellipse shortcuts are available. The normal-view
shortcuts are unchanged. Brush transforms/pickup, curves, flood fill, polygons,
airbrush and filled freehand remain in the normal view. Other built-in pen
sizes/patterns are also normal-view tools; D selects the zoom pixel pen.

## Palette effects (0.15.0)

Choose ranges and HORIZ/VERT/SHADE before entering zoom. Filled rectangles,
circles and ellipses use the selected gradient. F5 toggles covered-pixel Shade;
right painting lowers indices. Control toggles palette cycling. Palette/range
configuration remains independent of painting undo. See PALETTE-RANGES.md.
