# Deluxe Paint feature reference



The user's reference is `Dev/dpaint/DeluxePaint-master/src`, accompanied by

the Deluxe Paint I manual and reference card in its parent directory. This

source is the feature and interaction reference for Kawari Paint. The C code

uses Amiga bitplanes, Intuition, RastPort and Amiga blitter operations; the

C64 implementation needs native 6510/Kawari equivalents.



## Program flow from main



Start at `PRISM.C:267`: `main()` calls `DPInit()`, selects `IM_draw` through

`NewIMode()`, initializes the airbrush radius, optionally loads a picture,

shows its notice, then enters `PListen()`. The event loop is in `PANE.C:261`;

`DoMessage()` routes keyboard, mouse-button, menu and refresh events to panes.

`DPINIT.C` installs the main drawing pane with `mainCproc`, `mainMproc` and

its refresh callback.



`PAINTW.C:237` contains the master `imodes[]` table, `NewIMode()` installs the

mode, `IModeProcs()` binds button-up/down show/move/clear actions, and

`mainMproc()` dispatches the interaction. `MODES.C` supplies the actual

drawing behaviors; `BMOB.C` manages movable bitmap feedback and covered areas.

This is the behavioral model for our input/tool state machine: show feedback

while up, remove it before a change, commit on the correct button event,

save undo per gesture, and restore feedback afterward. Feature coverage must

be checked against this dispatch table as well as the menu definitions.

`CHPROC.C` is the keyboard reference: it maps tool selection, brush transforms,

grid, cycling, foreground/background selection and spare-page shortcuts. C64

shortcut changes must be deliberate; existing prototype bindings are not

automatically equivalent to the reference keys.



## Feature map



| Reference behavior and source | Kawari Paint status / next implementation |

|---|---|

| Movable brush feedback, restore covered pixels: `BMOB.C`, `MODES.C` (`obmv`, `obclr`, `PaintWith`) | 0.3.3 adds full-color floating brushes, clipped feedback and clean removal; preview is excluded from artwork/history/files |

| Built-in round, square, dot and airbrush pens: `CURBRUSH.C`, `AIRBRUSH.C` | 0.6.0 adds round/square presets, dot/checker/diagonal/cross patterns and dotted/continuous freehand; 0.7.0 adds circular spray at four sizes and four sample rates |

| Transparent object/Mask, Color, Replace: `PRISM.H`, `MENU.C`, `BMOB.C` | MATTE, COLOR and opaque Replace exist, with standard Mode menu/F1-F3 selection in 0.6.0 |

| Smear, Shade, Blend, Cycle paint: `PRISM.H`, `MENU.C`, `SHADE.C`, `BLEND.C` | 0.15.0 implements range-clamped Shade; Smear, Blend and brush Cycle remain pending |

| Lines, curves, outlined/filled circles, ellipses, rectangles, area fill: `MODES.C`, `CONIC.C`, `FILL.C`, `GEOM.C` | Pen, line, outlined and block-filled rectangles, outlined/filled circles and ellipses, plus connected flood fill exist (0.5.1); 0.7.0 adds two-stage quadratic curves using hardware MUL and the current custom brush; 0.8.0 adds outline/filled polygons and filled freehand; 0.15.0 adds horizontal/vertical range gradients to filled rectangles/circles/ellipses in normal and FatBits views; contoured gradients remain pending |

| Brush load/save, half/double, per-axis stretch, flips, arbitrary rotation, shear, bend, recolor/remap: `MENU.C`, `BRXFORM.C`, `STRETCH.C`, `ROTATE.C`, `SHEAR.C`, `BEND.C`, `REMAP.C` | Rectangular pickup, transparency, flips, 90-degree rotation, half/double and per-axis doubling exist. 0.16.0 adds native KBR brush save/load, independent spare restore and center/four-corner handles; arbitrary rotation, shear, bend and recoloring remain pending |

| Palette editing, brush/default/restored palettes, ranges, cycling: `PALETTE.C`, `DOPALETT.C`, `HSV.C`, `CCYCLE.C`, `MENU.C` | 0.10.0 adds live six-bit RGB sliders for all 16 slots, reversible RGB/YUV preview, and RGB-to-YUV conversion on supported cores; native files preserve RGB and reconstruct YUV. 0.15.0 adds four ranges, RGB Spread, RGB/YUV display cycling and gradient/Shade controls; HSV and presets remain pending |

| Magnified painting: `MAINMAG.C`, `MAGWIN.C`, `MAGOPS.C`, `MAGBITS.C` | 0.13.0 adds 4x/8x FatBits with a cropped 1:1 reference pane, grid, panning, layer-aware pixel pen/eraser/picker and shared undo. 0.14.0 adds custom-brush freehand, line, outline/filled rectangle/circle/ellipse, clean drag previews and a brush footprint; curves, flood fill, polygons and spray remain normal-view tools |

| Symmetry and movable center: `PSYM.C`, `SYMREQ.C`, `DOSYMREQ.C`, `MODES.C` | Pending; start with X/Y reflection, then radial symmetry |

| Adjustable grid origin/spacing: `MODES.C` (`IMGridSpec`) | Pending; add snapping and visible grid, then C64 tile/sprite guides |

| Spare page swap/copy/front/back merges: `SPARE.C`, `MENU.C` | 0.12.0 adds four independent paint layers, visibility/locks/names/order, active-layer editing, coverage erasing and undoable visible/all compaction; dedicated spare-page shortcuts remain pending |

| Text and font selection: `TEXT.C`, `FONTINIT.C`, `MENU.C` | Pending; begin with bitmap fonts and editable positioning before commit |

| Picture/brush IFF/ILBM I/O, file requesters: `DPIO.C`, `DPIFF.C`, `ILBMR.C`, `ILBMW.C`, `FNREQ.C` | 0.12.0 adds compressed four-layer KWP2 projects, transactional load staging, KWP1 import and flattened KWP1 export; 0.16.0 adds KBR1 brush files with key/handle/RGB provenance. Browser, stock-C64 export and ILBM interchange remain pending |

| Brush handle, coordinates and fast-feedback preferences: `MENU.C` | 0.16.0 supports center and all four corner handles with normal/FatBits feedback and edge clipping; arbitrary placed handles and coordinate display remain pending |



`PRISM.H` also defines an internal XOR paint mode. The user menu in `MENU.C`

exposes seven modes; internal enum entries are not all user-facing features.

Animation and later Deluxe Paint features are separate from this particular

source reference and must not be counted as already present in it.



## Delivery order



All milestones follow the [hardware acceleration plan](ACCELERATION.md):

blitter/block operations for data movement, controlled auxiliary-6502 jobs,

MUL/DIV for useful arithmetic, and REU-backed storage. Worker integration needs

an explicit shared-VRAM allocator before it can safely run beside the painter.



1. **Placement and responsiveness:** visible floating brush, clean erase of

   feedback, efficient hardware stamping, no repeated stationary stamps,

   shared VRAM ownership and hardware worker transforms (implemented in 0.4.0),

   then brush handles and lower undo latency.

2. **Complete drawing toolbox:** fill, circles/ellipses, filled shapes,

   polygons/curves, round and spray pens, patterned painting and constraints.

3. **Precision and color:** FatBits, grid/snapping, coordinates, palette

   editor, ranges/Spread, cycling, Shade and indexed-color effects.

4. **Brush and page workflow:** brush files, opaque Replace, recoloring,

   scaling/rotation/shear, symmetry, spare pages, text, browsing/interchange.

5. **Kawari/C64 extensions:** additional graphics modes, legacy conversion,

   sprite/tile export and raster-palette tools from the original feature brief.



The objective is broad feature and workflow parity, with each feature marked

implemented only after it works in the native program. A 1,536-byte packed

brush budget remains. Version 0.12.0 requires 512 KB REU and reserves a

protected 448 KiB arena, leaving 1–249 layer-aware undo slots by capacity.

Four-layer editing, compaction and project files work in 0.12.0. Larger brushes,

spare-page shortcuts remain pending. FatBits pixel editing is implemented in

0.13.0; 0.14.0 adds zoomed custom brushes, lines and shapes, 0.15.0 adds gradients/Shade, and 0.16.0 adds brush handles. Capacities and speed

must be reported honestly. Amiga screen sizes, memory limits, shortcuts and

frame rates are not automatic C64 guarantees.



## Interface milestone (0.6.0)



The supplied reference now guides a two-column icon toolbox, top brush bank,

diagonal hollow/filled selection and right-side 4x4 palette. Picture, Brush,

Mode, Anim, Color, Effect and Prefs use stable standard positions. Native tools

and mode shortcuts are wired; future entries are visibly gray and preserve the

current tool. Built-ins resize without painting, and current custom brushes

remain selected on vector/outline tools. Unsupported animation, effects,

requesters and keyboard families are not counted as implemented. See README

for the exact C64 key and function-key adaptations.



## Curves, spray and pointer milestone (0.7.0)



- `q`: endpoint drag/release, bend with the pointer, left-click commit;

  right-click/Run-Stop/outside-canvas cancellation. Preview is display-only;

  current built-in/custom brush and original painting button survive commit.

- `a`: circular spray of the current built-in/custom brush, including stationary

  accumulation and foreground/background painting. +/- changes an independent

  2/4/8/16-pixel nozzle; right-click the icon cycles four sample rates.

- Workbench 1.3-inspired three-color arrow, enhanced sprite when the capability

  and VRAM space exist; three full-resolution layered sprites otherwise.

  All brush and undo capacity is retained. Text file dialogs restore its masks.

- Curve arithmetic uses hardware MUL and existing line/blitter brush paths;

  sparse spray reuses the same pen/custom-brush renderer.



VICE coverage and controls are recorded in [CREATIVE-TOOLS.md](CREATIVE-TOOLS.md).

The physical TC64 now runs v0.7.0 with its live artwork, palette, custom brush

and undo preserved; curve, spray, fullscreen and enhanced-pointer checks passed.



## Paths milestone (0.8.0)



W/Shift-W selects outline/filled polygon, and Shift-D or the lower-right

continuous-freehand icon selects filled freehand. Click vertices and close with

right-click/first vertex; freehand commits on release. Reversible previews,

FG/BG, current-brush outlines, solid concave/even-odd fills, Run/Stop and undo

are implemented with a 255-point bound. See [PATHS.md](PATHS.md).



The TC64 stays on v0.7.0 with 16MB REU undo enabled and its prior undo migrated.

The new v0.8.0 milestone is tested on VICE before a separate hardware upload.





## v0.9.0 review milestone



See [the review fixes](REVIEW-FIXES.md) for REU rescan/history migration,

shortcut help, joystick speed, full-document clipping, menu/brush feedback,

explicit brush limits and corner-driven quarter-turn rotation. Free-angle

rotation remains pending.



## v0.16.0 brush workflow milestone

Native brush save/load, spare restore and center/corner handles are implemented.
Palette and brush disk modules now occupy bounded REU cache slots; four layers
and the 512 KB minimum are retained. See [brush controls](BRUSHES.md) and
[disk formats and system-bank allocations](DISK-MODULES.md). KWP2/PCR1 remain
compatible. TC64 was not contacted for this milestone.
