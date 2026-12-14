# Kawari Paint - native C64 prototype 0.16.0

A Deluxe Paint-inspired native 6510 application for VIC-II Kawari **1.20**,
a **1351 mouse in port 1**, **joystick in port 2**, and a required **512 KB–16 MB REU**.
The supplied DPaint C source and reference image guide the interaction and icon
layout; the application uses original pixel assets and native Kawari routines.
See [feature coverage](docs/DPAINT-PARITY.md) and [the broader brief](docs/FEATURE-BRIEF.md).

Changes from the v0.8.0 review: [Prefs, controls, brush limits, rendering and drawing fixes](docs/REVIEW-FIXES.md).

## REU overlays and brush files (0.16.0)

Boot the supplied **D64** with at least **512 KB REU**. The program disk now
contains `KPM7.KPM` (palette editor) and `KPM8.KPM` (brush operations).
They load on first use from **device 8** and stay cached in REU.
Use **Prefs > Cache Disk Tools** before switching to an artwork disk.
A standalone PRG needs these matching sidecars on the program disk.

**Brush > Save Brush / Load Brush** uses native `.KBR` files. They contain
pixels, transparency key, handle and brush-local RGB palette. Loading keeps
the picture's palette, layers and undo. **Store Spare / Restore Spare** keeps
an independent REU brush; a successful pickup/load also retains the previous
custom brush. **Brush > Handle** selects center or any corner with keys 0-4.
Handles work with normal-view and FatBits stamping and clean previews.

See [the brush and disk-module guide](docs/BRUSHES.md),
[formats and memory layout](docs/DISK-MODULES.md), and
[the v0.16.0 changelog](docs/CHANGELOG-0.16.0.md).
The TC64 is intentionally untouched for this milestone.

## Palette ranges and gradients (0.15.0)

Open **P / Color > Palette**. Choose **R1-R4**, select swatches and click
**LO / HI**, then **SPREAD** for a six-bit RGB ramp with YUV conversion.
Choose **HORIZ / VERT** for range-based filled rectangles, circles and ellipses
in normal view or FatBits. **SHADE / F5** raises or lowers covered indices
through the range using the brush silhouette. **CY ON/OFF**, rate and direction
configure non-destructive cycling; **Control** or **Color > Cycle** toggles it.

KWP2 preserves ranges, fill/Shade choice and cycling settings with all four
layers and the RGB/YUV palette. Cancel restores the palette/settings transaction.
The editor and math use REU modules. In v0.16.0 the editor loads from the
program disk; the PRG requires its matching `.KPM` sidecars. Minimum REU
remains **512 KB**. See [controls](docs/PALETTE-RANGES.md).

![Palette ranges after Spread in Kawari VICE](docs/images/ranges-v0150-vice-preview.png)

The generated demonstration starts from the shipped palette and applies Spread.
TC64 remains untouched; physical timing validation is deferred.
The v0.15.0 baseline evidence is retained in `validation/0.15.0`. Current
release validation is recorded separately in `validation/0.16.0`.

## FatBits brushes and shapes (0.14.0)

FatBits now supports layer-aware **custom brush stamping**, straight lines,
and outline/filled rectangles, circles and ellipses at **4x/8x**. Press **M**,
then **B** for the custom brush or **D** for the pixel pen. Use **V/R/C/E** for
line/rectangle/circle/ellipse; hold Shift for filled shapes. The matching toolbox
icons and diagonal filled selections work. **M** exits.

Brushes support Matte/Color/Replace, foreground/background paint and explicit
coverage erasing. An idle brush footprint helps placement. Drag shapes with
clean pixel previews, then release to commit one undo step. Editing changes
only the active visible, unlocked layer, including artwork beyond the zoom pane.
**O** toggles active visibility, **I** toggles coverage erase, and **L** locks.
See [all controls and limits](docs/FATBITS.md) and [release changes](docs/CHANGELOG-0.14.0.md).

Sparse dirty-cell refresh and packed reference-row transfers keep edits bounded
without treating feedback or grid pixels as artwork. The minimum remains
**512 KB REU**; project format and undo capacities are unchanged. TC64 is not
accessed during this milestone; validation uses the Kawari VICE host.

![Custom-brush circle in 4x FatBits on Kawari VICE](docs/images/fatbits-tools-v0140-vice-preview.png)

The generated demonstration uses the shipped palette. v0.14.0 passes
**22 reports / 121 top-level checks and profiles**, including **168 exact
FatBits pane projections**, native keyboard/toolbox checks, maximum-size brush
bounds, every supported REU size, module-fault recovery, and stock/JiffyDOS
layered-project round trips. Evidence is in `validation/0.14.0`. Rebuilding the
source reproduces the tested PRG. No physical TC64 test was performed.

## FatBits and REU modules (0.13.0)

Press **M** or click **Magnify** for a 1:1 reference pane and a **4x/8x pixel
editing pane**. Paint on the active layer, pick colors beneath grid lines,
pan, switch layers and undo gestures. Click the reference to recenter; use
**4X / 8X / GRID / arrows / 1-4** beneath the panes. **M** returns to the normal
view. [Full controls, scope and rendering](docs/FATBITS.md).

The original 0.13.0 milestone introduced the pixel pen; 0.14.0 extends that
view with custom brushes and geometry. The prior normal-view tool returns on exit. The auxiliary 6502 expands the magnified rows, the
blitter copies the pane, and REU holds modules and canonical layer records.
A slower CPU fallback is provided. The UI renderer is now a separate guarded
REU module, freeing resident code without raising the **512 KB minimum**.
KWP2 files and the existing undo capacities are unchanged.

![FatBits 4x view on Kawari VICE](docs/images/fatbits-v0130-vice-preview.png)

The screenshot uses generated validation artwork and a deliberately altered
18-bit palette. The release PRG passes **20 reports / 112 top-level checks and
profiles**, including **52 exact FatBits pane projections**, all supported REU
sizes, PRG/D64 boot, native worker/input tests, module fault recovery and
stock/JiffyDOS project round trips. Evidence is in `validation/0.13.0`.
TC64 testing remains the completed-milestone step.

## Interface update (0.12.1)

**Picture → Layers** now accepts the existing mouse or joystick pointer:
click a layer name, its visibility/lock box, or **Close**. Keyboard controls
remain available. [Controls and workflow](docs/LAYERS.md).

Space caches and transfers only the toolbar edges instead of recompositing
all four layers. Dropdowns save and restore only their own rectangle, without
rebuilding the whole toolbox. Modal switches keep the display hidden until
its content is ready. Enhanced/fallback pointer masks live outside the text
screen. [Changes and validation scope](docs/CHANGELOG-0.12.1.md).

## Four layers and project files (0.12.0)

Choose **Picture → Layers** for four independent paint layers, active selection,
visibility, locks, names and stacking order. Paint changes only the active
layer. All sixteen palette indices remain available because transparency has
its own coverage mask. Compact visible/all layers into the active layer, then
Undo to restore the merged sources. Hidden layers survive visible compaction.

**Picture → Save/Load** now uses compressed **KWP2 projects**, preserving all
four pixel/mask records and the shared RGB/YUV palette. Previous KWP1 images
import as an opaque base with three empty layers. **Export KWP1** writes a
flattened visible copy. Bad or incomplete loads leave the open project and
undo intact. Existing filenames remain protected; choose a new name to save.
![Mouse-operated Layers requester in Kawari VICE](docs/images/layers-v0121-vice-preview.png)

See [layer controls and workflow](docs/LAYERS.md) and
[the KWP2 format](docs/KWP2-FORMAT.md).

The upper **448 KiB REU** holds live layers, complete load staging, modules,
brush and composite resources. Undo has **1 / 9 / 25 / 57 / 121 / 249** slots
for 512 KiB / 1 / 2 / 4 / 8 / 16 MiB respectively. The minimum remains 512 KiB;
2 MiB or more provides a more useful history. Smaller/missing REUs stop before
clearing artwork. Prefs → REU Information shows physical capacity and undo.

The PRG includes bootstrap modules 1-6 and initializes REU itself. Modules 7-8
load from matching program-disk sidecars. Palette conversion, brush services,
UI and compositor code share a guarded 1 KiB window; project I/O and the Layers
requester borrow the active canvas only after saving it to REU. Exact module
lengths, checksums and context ownership are checked. See
[the REU/kernel layout](docs/REU-KERNEL.md).

Project media should be separate from the program disk. A worst-case project
needs about 161 KB; use D81 or host-directory storage for larger collections.
KERNAL file calls support stock ROMs and JiffyDOS. Private test ROMs are never
included in the release. TC64 testing remains a major-milestone step.

## 18-bit palette editor (0.10.0)

Press **P** or choose **Color → Palette**. Click one of the 16 swatches,
then click/drag the **R, G, B** sliders. Each channel spans **0–63**; the
readout uses hexadecimal **00–3F**. Changes preview immediately across the
artwork and custom brush. **S 0–F** identifies the selected palette slot.
Choose **OK** / **Return** to keep the changes, or **Cancel** / **Run/Stop**
to restore the complete RGB and YUV palettes from before the requester.
The editor works with the mouse and joystick and in full-canvas view.

RGB changes also update **luma, phase and chroma amplitude** on Kawari cores
with writable YUV palette registers. The conversion uses hardware MUL/DIV,
Rec.601-style coefficients and the board's black level. It is an approximation
within the output's quantization and gamut; analog RGB/composite matching
requires a physical display check. Unsupported YUV registers are detected by a
reversible readback probe, with the register address reset before each read.
YUV-only builds use an RGB working palette when the RGB register bank is
absent. Its starting values approximate classic C64 colors; existing raw YUV
settings cannot be recovered as unique RGB values. Native files store this
working RGB palette for subsequent edits and conversion. No palette settings
are written to EEPROM.

Native KWP2 projects store all 48 six-bit RGB components and optional raw YUV.
Loading restores raw YUV where supported, otherwise reconstructing it from RGB.
Saving, a failed load, or a cancelled editor restores the session's original
YUV values exactly. Opening
the editor preserves artwork, custom brush and painting undo. Palette changes
are accepted as one requester operation and are not part of painting undo.
Ranges, Spread, HSV sliders, cycling and presets remain future work.

The CPU custom-brush cache uses 2,048 bytes of packed pixels; the RGB/YUV
services remain resident and the requester now uses the REU overlay window without reducing the existing 1,536-byte packed-VRAM
brush limit. Worker job buffers still use their original unpacked stride.
Physical TC64 testing is reserved for the next requested milestone upload.

## DPaint-style interface

The menu bar follows **Picture · Brush · Mode · Anim · Color · Effect · Prefs**.
The right panel has built-in brush presets, two columns of familiar tool icons,
foreground/background samples, and a 4×4 palette. The bottom info bar names the
current tool/mode or an unavailable action. Implemented tools stay selected.
Future tools and menu commands are gray and do not silently select another tool.

- Click the upper-left or lower-right half of **Rectangle, Circle, Ellipse or Polygon**
  for an outline or filled shape. Their reversible previews stay outside the
  artwork; release commits one undoable gesture.
- The first tool row selects **dotted** or **continuous** freehand. Dotted mode
  splats at sampled positions; continuous mode interpolates between them.
  Text, symmetry and a full-page snap grid remain pending. Grid and Magnify
  open the FatBits pixel-editing view.
- **Polygon (w / Shift+w):** left-click vertices, then right-click to close
  through the placed points, or click the first vertex to close. Start with
  the right button to choose background ink; subsequent left clicks place
  more vertices. Outlines use the current brush; filled polygons use solid
  scan conversion with an even-odd rule, including concave/self-crossing paths.
- **Filled freehand (Shift+d):** drag a closed-area outline and release to fill
  it. A changed release position is included. Either first button selects
  foreground/background. Filled tools retain but ignore pen/custom-brush size.
  All paths preview outside the document and create one undo at commit.
  Run/Stop or a UI click cancels the preview; Run/Stop during a fill leaves
  an undoable partial result. Paths are limited to **255 vertices**; overflow
  cancels the pending gesture with a notice and preserves previous undo.
- **Curve (q):** drag the start/end line and release. Move the pointer to bend
  the quadratic curve, then left-click to commit. Right-click or Run/Stop
  cancels; clicking outside the canvas cancels before routing UI input.
  The original painting button determines FG/BG, including custom brushes.
- **Airbrush (a):** hold either painting button to build up circular random
  spray, even without moving. `-` / `=` / `+` adjust nozzle radius through
  2, 4, 8 and 16 pixels. Right-click its icon to cycle 1/4/8/16 sample attempts
  per frame; the info bar shows the rate. Brush presets select the splat shape and size.
  Spray stamps the current built-in or transparent custom brush; nozzle size
  is independent of the brush footprint.
- The top bank selects round brushes in 1, 3, 5 and 7 pixels, square brushes
  in 2, 3, 5 and 7 pixels, plus
  checker, diagonal and cross patterns. Its final slot restores the last custom
  brush (or selects pickup if none exists). Choosing a preset keeps the active
  painting tool. Right-click a built-in preset, release, then drag on the canvas
  to resize it within these supported sizes; this does not paint or use undo.
- A picked-up custom brush stays current across tool changes and works on
  freehand, vector lines and outlined shapes. Filled shapes ignore brush size.
  The original top-left brush handle and floating feedback remain supported.
- Left palette clicks choose foreground; right clicks choose background.
  Left painting uses foreground and right painting uses background. Custom
  MATTE keeps its transparency key; COLOR uses its silhouette; REPLACE includes
  all pixels. Erase paint is an explicit Prefs toggle and is shown in the info
  bar; choosing a paint mode or another tool resumes normal painting.
- **Picture** holds Load/Save and page actions; **Brush** holds pickup/restore
  and transforms; **Mode** holds Matte/Color/Replace. Anim and most Color/Effect
  entries are reserved for later features. **Prefs** selects mouse/joystick.
  Right-click a shape or Fill for the Fill Type menu; Solid works and the
  future Pattern/Gradient entries are gray. Right-click Line reports that
  spacing settings are not yet available.

![REU-loaded palette requester in Kawari VICE](docs/images/interface-v0110-vice-preview.png)

## Normal-view keyboard

Bindings follow the supplied DPaint families where the feature exists. Both
Shift keys work. A C64 has four physical function keys: Shift+F1/F3/F5/F7
produce F2/F4/F6/F8. There are no native F9/F10 or Alt/Tab equivalents here;
Space and the menus provide the implemented full-canvas and preference actions.

| Key | Action |
|---|---|
| s / d / Shift+d | Dotted / continuous / filled freehand |
| w / Shift+w | Outline / filled polygon |
| v | Straight line |
| q | Two-stage Bezier curve |
| a | Airbrush; right-click its icon for density |
| r / Shift+r | Outline / filled rectangle |
| c / Shift+c | Outline / filled circle, center-to-radius drag |
| e / Shift+e | Outline / filled bounding-box ellipse |
| f | Connected flood fill |
| b / Shift+b | Brush pickup / restore last custom brush |
| u / Shift+k | Undo / clear with background color |
| , | Pick foreground from the document |
| - / = / + | Smaller / larger brush; nozzle size in Airbrush |
| h / Shift+h | Half / double current brush, within its size budget |
| x / y / z | Flip horizontal / vertical / rotate a current custom brush |
| Shift+x / Shift+y | Double custom-brush width / height |
| F1 / Shift+F1 / F3 | Matte / Color / Replace |
| p | Open the live 18-bit RGB palette editor |
| m | Enter FatBits; M returns from FatBits |
| Shift+s / Space | Show full page / toggle the whole interface |
| Run/Stop | Close a menu or cancel an active fill/worker operation |

Text, full-page grid/symmetry, spare pages and remaining brush effects are
still pending. Plain **M** toggles FatBits; **Shift+M / Shift+J** select mouse /
joystick in the normal view. Save/load remain under Picture. Keyboard scanning
retains the C64 input-interference guards: release paint buttons before other
shortcuts and finish/cancel a shape gesture before switching tools.

## Artwork and acceleration

Each layer remains a full **320×200×16** packed image, independent of the UI.
With UI shown the aperture is x=4..273, y=14..181; Space exposes every pixel
without moving or resizing artwork. UI, menus and brush feedback are VRAM-only
and never enter files or history. Native `.KWP` files include all 48 six-bit RGB
components, foreground/background indices and CRC16 validation. Named save/load
uses disk devices 8–11; F7 still cycles devices inside the modal filename dialog.
See [the project format](docs/KWP2-FORMAT.md) and [legacy interchange](docs/NATIVE-FORMAT.md).

Custom brushes support up to **64 pixels per axis** and
`ceil(width/2) * height <= 1536` packed bytes. Oversized operations preserve the
last brush and show TOO BIG. The CPU cache uses packed 32-byte rows; worker staging expands to 64-byte rows.
MATTE/REPLACE floating feedback uses hardware blits. Contained stamps also use
them when the active layer is the only visible layer; layered stamping updates
active pixels and coverage before composing.
Stamps crossing chrome update the full document with CPU composition while
keeping UI pixels intact. Brush transforms use asynchronous auxiliary-6502 jobs
and hardware MUL/DIV maps; quarter turns also have a main-CPU fallback.
See [the worker protocol](docs/WORKER-PROTOCOL.md).

Circles and ellipses use integer midpoint geometry with hardware MUL setup;
filled versions turn boundary extrema into packed spans and coverage. Flood
fill remains visible, using owned VRAM visitation and seed buffers with
bounded overflow recovery. Run/Stop leaves a partial fill with a complete
pre-fill undo. The layer-aware build provides 1–249 64 KiB undo slots;
the older optional-REU fallback is described in [geometry](docs/GEOMETRY.md).

## Run, build and verify

Mount `build/kawari-paint.d64`, then:

```basic
LOAD"KAWARI-PAINT",8,1
RUN
```

Python 3.10+ with `py65` and `Pillow` builds deterministic assets and PRG/D64:

```powershell
python -m pip install -r requirements.txt
python tools/build.py
python tools/run_native_milestone.py
python tools/test_brush_format.py
python tools/test_brush_storage.py
```

The authorized Kawari VICE host is `<VICE_HOST>`; the current build is
isolated in `/root/kawari-paint-v0160-release`. On that host,
`python tools/validate_fatbits_milestone.py` runs the current VICE suite:
minimum-memory rejection and all supported sizes, PRG/D64 boot, allocator and
module fault checks, exact drawing/UI workflows, worker transforms, palette
round trips, and four-layer disk tests including true-1541 JiffyDOS I/O. The 16 MB path
suite exercises wrap at the last available undo slot, **248**, below the
reserved application arena. Source images, output captures and report hashes
are kept together for release verification.

The MMIO model is not a timing emulator; VICE cycle measurements are not
physical FPGA frame-rate promises. No ROMs, commercial reference assets or
private TC64 artwork/brush backups are included in releases.

**Previous agent-run TC64 validation: v0.8.0**, uploaded from fresh BASIC after the user's
reboot with the new .31 firmware. Physical outline polygon, filled polygon and
filled freehand gestures match independent reference pixels; all three undo
exactly. Full code relocation, composed framebuffer, graphics registers and
pointer CPU masks passed checks. The enhanced three-color pointer is enabled.
The test drawing/history were cleared and the native loop resumed with a blank
canvas and **1351 mouse input** selected. The user reports that PS/2 to 1351
emulation works well; the upload tests did not inject physical mouse motion.
After the user enabled the REU, a live migration detected **16 MB / 512 undo
slots** and verified two-level snapshot/undo across a bank boundary. The current
drawing, palette and brush state were retained exactly; test REU slots were
restored and the native mouse loop resumed. This captured session had no
custom brush or prior undo entry, so its retained history count is zero.
REU variants, physical worker transforms and other boards/devices still require
their own hardware checks.

The v0.9.0 release passed 22 matching regression reports, including 80 new
PAL/NTSC interface frames, live emulator REU attachment and undo migration,
and KERNAL-context fault injection. On December 12, 2026, the user confirmed
that v0.9.0 works well on the TC64 Kawari. This is a general user-reported
hardware milestone; individual feature coverage and the installed binary hash
were not independently verified.

The v0.10.0 release passed **24 reports matching the released PRG**:
PAL/NTSC with and without a 16 MB REU for palette editing and native disk
round trips; all existing drawing, worker, geometry, UI and disk regressions;
96 independent RGB-to-YUV vectors; and modeled RGB-only/YUV-only register
banks with hardware-style cached reads. Four palette profiles produced 16
requester screenshots; the actual VICE requester was visually inspected.
The user subsequently reported that v0.10.0 worked well. This is a general
user hardware report; the installed binary and analog color matching were not
independently verified. The user subsequently confirmed that v0.11.0 worked on the TC64. This is a
user report; individual features and the installed binary were not independently verified.

The v0.11.0 release passed **15 matching validation reports**, including
20 PAL/NTSC startup configurations (six undersized/missing-REU rejections,
12 supported-capacity PRG runs, and two D64 runs), allocator/module fault
injection, four-layer storage boundaries, independent drawing/RGB/YUV
oracles, and the existing worker, graphics, pointer and disk workflows.
The minimum-memory message, REU information panel and loaded requester were
visually inspected after full video frames. No v0.11.0 TC64 upload was made by the agent; the user later loaded and tested it.

The v0.12.0 release passed **15 matching reports**, covering 87 top-level
checks/profiles and **802 exact emulator frames**. These include four-layer
painting/composition, opaque-zero transparency, compaction/undo, preserved
brush/history on file failure, KWP1 import/export, stock/JiffyDOS PAL/NTSC disk
round trips and a **161,510-byte incompressible project on a dedicated D64**.
The 38,145-byte PRG rebuilds identically. TC64 validation is pending for this
release. Machine-readable results are in `validation/0.12.0`.

## Memory map

| Resource | Allocation |
|---|---|
| `$0801` / `$0810` | BASIC SYS stub / native entry |
| `$0200-$02df`, `$0334-$06bf` | Requester strings/code, saved across KERNAL disk I/O |
| `$06c0-$07bf` | Enhanced plane 0 and three disjoint fallback sprite masks |
| `$0801-$3fff` | Resident code, state and tables |
| `$4000–$bcff` | 32,000-byte active-layer pixel shadow; large modal code temporarily borrows `$8000–$b3ff` |
| `$bd00–$bfff` | Resident toolbox events and adapters |
| `$c000–$c0ff` | Shared VRAM ownership map |
| `$c100–$c6ff` | Relocated worker host driver |
| `$c700–$c7ff` | Read-only menu action table |
| `$c800-$ceff` | Shared workspace; `$cb00-$ceff` temporarily holds palette/brush/compositor/UI module code |
| `$ce00–$ceff` | Saved painter zero-page context for disk I/O |
| `$cf00-$cfff` | Resident requester strings |
| `$d000–$dfff` | Geometry/fill code and state beneath I/O |
| `$e000–$e7ff` | Packed custom-brush cache, fixed 32-byte rows |
| `$e800–$efff` | Resident brush/palette services, REU allocator and ownership data |
| `$f000–$f3ff` | Geometry host callbacks and helpers |
| `$f400–$f7ff` | Resident UI drawing primitives, fonts and label tables |
| `$f800-$fcff` | Resident menu/tool strings and spray tables |
| `$fd00-$fdff` | Permanent sprite masks, restored after KERNAL text dialogs |
| `$fe00-$feff` | Resident hardware-MUL/DIV path intersection routine |
| `$ff00-$fff9` | Requester strings and uniform-fill wrapper; vectors at `$fffa-$ffff` |

The compact **47,361-byte PRG** loads through `$c0ff`. Requester relocation sources
occupy `$6900-$6fff`, resident services `$7000-$77ff`, and the first two boot
module images `$7800-$83ff`. The project image starts at `$8400`, followed by
the page-aligned compositor at `$a200`, UI module at `$a600`, and packed FatBits
image at `$aa00`; exact lengths are in the manifest. Palette editor and brush
service code load from KPM7.KPM / KPM8.KPM on disk. Startup relocates its extension, geometry,
UI-renderer, toolbox and creative-data payloads, then initializes REU and caches the module images before clearing artwork. `$01=$35` exposes RAM
and I/O; geometry uses `$34` with controlled callbacks; disk operations expose
KERNAL with `$36`. Compressed chrome uses a UI-only LZ stream. Destination and source cursors
skip canonical canvas bytes; short backreferences use hardware DIV to recover
source row/column, then copy through the second VRAM port. No UI backreference
reads or overwrites artwork. Budgets are asserted at build time.

## Three-color Workbench-style pointer

The new arrow uses dark outline, light highlight and red-body **palette indices
0/1/2**. It follows the supplied Workbench 1.3 reference at full horizontal
resolution, with the top-left outer pixel as its hotspot. As with other indexed
C64 graphics, changing these document palette slots changes pointer colors.

The program checks `CAP_HI & 2` (overlay `$88`) rather than assuming all 1.20
cores include enhanced sprites. Supported cores use sprite 0 with legacy plane
0 and two extra VRAM planes. Plain 1.20 falls back to three aligned hires
sprites with disjoint masks and the same three colors. No multicolor pixel
width is imposed.

REU profiles reserve VRAM page `$fd` as owner 9, using `$fd00–$fd7f` for extra
planes. No-REU profiles lend `$ff80–$ffff`, inside the unused tail of owner 2,
only while the active packed brush is at most 1,408 bytes (or no brush exists).
Larger brushes automatically use the layered pointer. Shrinking the brush
restores enhanced rendering. All 1,536 brush bytes and 32,000 undo bytes remain
available; there is no collision with canvas, worker allocations or history.
See [implementation and validation](docs/CREATIVE-TOOLS.md).
