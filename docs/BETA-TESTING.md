# Testing 0.16.0-beta.1

This prerelease packages the tested v0.16.0 binary unchanged. Its About window
shows 0.16.0. The binary, module ABI and checksums match the validation reports.

## Install

Use the release D64 on drive 8, with Kawari 1.20-compatible firmware/core and
512 KB or larger REU enabled. Load KAWARI-PAINT with `,8,1`, then RUN.
Choose Prefs > Cache Disk Tools before inserting an artwork disk. Keep matching
KPM7.KPM/KPM8.KPM files available for first use. Artwork requesters select drives
8–11 with F7. Use new filenames when saving; existing files are not overwritten.

## Useful controls

- 1351 mouse: port 1; joystick: port 2. Shift-M / Shift-J select input mode.
- Prefs > Keyboard Shortcuts lists controls. F4 toggles slow/fast joystick speed.
- Space hides/shows the normal UI. M enters/exits 4×/8× FatBits.
- D freehand, V line, Q curve, F fill, A spray, R/C/E shapes, W polygon,
  B pickup; Shift selects filled shape variants where supported.
- U undo. Run-Stop cancels supported gestures/requesters.
- Picture > Layers selects active/visible/locked layers.
- Brush > Store Spare / Restore Spare and Brush > Handle control brush placement.
  Handle requester: 0 top-left, 1 center, 2 top-right, 3 bottom-left, 4 bottom-right.

## Suggested checks

1. Draw using mouse/joystick, switch tools and hide/show UI.
2. Grab a multicolor brush, stamp near page/menu edges, try the five handles,
   store/restore spare, and save/load a KBR brush.
3. Paint on different layers, toggle visibility/locks and test undo/compaction.
4. Adjust RGB, create a range/Spread and try color cycling and gradients.
5. Edit in FatBits, pan at both zoom levels, undo, and return to normal view.
6. Save a layered project under a new name, reload it, and compare layers/colors.
7. Confirm cached tools work after swapping to an artwork disk.

Use test artwork or copies. VICE and independent native validation passed;
physical v0.16.0 hardware testing is still pending.

## Report a bug

Open a GitHub issue and include:

- Beta version and asset used (D64/PRG plus matching modules).
- Computer/FPGA board or emulator, Kawari/core firmware version, PAL/NTSC.
- REU size; input device, port and any mouse emulation.
- Drive/emulation type, device number, stock ROM or JiffyDOS.
- Exact steps, expected result and actual result.
- Screenshot/photo and a small example project/brush if useful.

Report crashes, lost/corrupted artwork, incorrect brush placement, palette
changes, input problems and confusing UI behavior. Feature requests are welcome;
the current roadmap documents unfinished tools and modes.
