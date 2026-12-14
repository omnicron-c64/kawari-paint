# Kawari Paint

**A Deluxe Paint-inspired pixel-art editor for the Commodore 64 with VIC-II Kawari and REU.**

[Download 0.16.0-beta.1](https://github.com/omnicron-c64/kawari-paint/releases/tag/0.16.0-beta.1) · [Quick start](docs/BETA-TESTING.md) · [Report a bug](https://github.com/omnicron-c64/kawari-paint/issues/new/choose) · [GPL-3.0](LICENSE)

Kawari Paint brings custom brushes, four independent layers, palette tools and
FatBits editing to a native 6510 application. Kawari blitter/MUL/DIV acceleration,
auxiliary-6502 jobs and REU-backed storage support the drawing workflow.

## Beta status

**0.16.0-beta.1** packages the validated v0.16.0 binaries; the in-program About
window reports **0.16.0**. This is an early beta for hardware and usability testing.
The feature roadmap remains in progress.

The build passed **91 Kawari VICE profiles and 56 native checks**, including
PAL/NTSC, required/supported REU sizes, stock/JiffyDOS disk access, layer/project
round trips, brush files, module failures and clean drawing feedback.
A clean rebuild reproduced the PRG, D64 and modules byte-for-byte.
**Physical validation of v0.16.0 is pending.** See [validation](validation/0.16.0/README.md).

## Requirements

- Commodore 64 with **VIC-II Kawari 1.20-compatible firmware/core**.
- **512 KB–16 MB REU**, enabled before starting. At 512 KB, four layers and one
  undo slot are available; larger REUs provide more undo history.
- **1351 proportional mouse in port 1** or **joystick in port 2**.
- Program disk on **device 8**. Stock KERNAL/1541 and JiffyDOS are supported.

## Start painting

1. Download and mount `kawari-paint-0.16.0-beta.1.d64` from Releases.
2. Load the first program and run it:
   ```basic
   LOAD"KAWARI-PAINT",8,1
   RUN
   ```
3. Select **Prefs > Cache Disk Tools** before swapping to an artwork disk.
   The palette and brush modules load once and remain cached in REU.
4. Paint with left mouse for foreground and right mouse for background.
   **Space** toggles the normal-view interface; **M** enters/exits FatBits.
5. Use **Picture > Save** for layered `.KWP` projects, and **Brush > Save Brush**
   for `.KBR` custom brushes. Use copies of artwork during beta testing.

Keep the matching **KPM7.KPM** and **KPM8.KPM** files on the program disk.
The standalone PRG needs these files; the supplied D64 includes them.

## Implemented features

- 320×200, 16-color canvas with DPaint-style menus and icon toolbox.
- Dotted/continuous freehand, lines, quadratic curves, spray, flood fill,
  outline/filled rectangles, circles, ellipses, polygons and filled freehand.
- Built-in/custom brushes, keyed transparency, Matte/Color/Replace and Shade;
  flips, quarter-turn rotation, scaling, native save/load, spare restore,
  center and four corner handles.
- Four layers with visibility, locks, order, names, compaction and REU undo.
- 18-bit RGB palette editing, RGB/YUV conversion on supported cores, ranges,
  Spread, display color cycling and horizontal/vertical shape gradients.
- 4×/8× FatBits with grid, panning and layer-aware pen/brush/line/shape editing.
- Native KWP2 layered projects with RGB/YUV and palette-range settings;
  KWP1 import/flattened export; separate KBR1 brush files.

## Current limits

- Custom brushes: **64 pixels per axis and 1536 packed bytes**, for example
  64×48 or 48×64. A 64×64 brush does not fit.
- Brush handles use a keyboard requester. Arbitrary-angle transforms, symmetry,
  normal-view snap grids, text, animation, a file browser, stock-C64 exports and
  additional Kawari graphics modes are future work.
- FatBits supports the documented pen/brush/line/rectangle/circle/ellipse tools;
  curves, spray, flood fill and polygons currently use normal view.
- Imported brush RGB is retained for brush save/spare operations; loading a brush
  keeps the picture palette. A separate “use brush palette” command is pending.
- Spare/custom brushes are separate from KWP2 projects; save them as `.KBR`.

## Documentation

- [Beta testing and bug reports](docs/BETA-TESTING.md)
- [Brush files, spare brush and handles](docs/BRUSHES.md)
- [Layers](docs/LAYERS.md) · [FatBits](docs/FATBITS.md) · [Palette ranges](docs/PALETTE-RANGES.md)
- [Feature roadmap](docs/DPAINT-PARITY.md) · [v0.16.0 changes](docs/CHANGELOG-0.16.0.md)
- [Disk modules / KBR1](docs/DISK-MODULES.md) · [KWP2 format](docs/KWP2-FORMAT.md)
- [Implementation and development history](docs/DEVELOPMENT-HISTORY.md)

## Build

Python 3.10+ is required. Install the build/test dependencies, then run:

```sh
python -m pip install -r requirements.txt
python tools/build.py
python tools/run_native_milestone.py
python tools/test_brush_format.py
python tools/test_brush_storage.py
```

Generated outputs are in `build/`. VICE integration runners require the enhanced
Kawari VICE build and its data directory; configure their paths for your test host.
The source tree includes validation summaries; ROMs are supplied separately.

## License

Copyright (C) 2026 Kawari Paint contributors.

Kawari Paint is free software licensed under the **GNU General Public License,
version 3 (GPL-3.0-only)**. See [LICENSE](LICENSE) for the full terms, including
the warranty disclaimer. External build dependencies retain their own licenses.
No ROM payloads or commercial Deluxe Paint reference source/assets are included.
