# Kawari Paint 0.16.0-beta.1

First public beta of a Deluxe Paint-inspired native C64 pixel-art editor for
VIC-II Kawari. Requires Kawari 1.20-compatible firmware/core and **512 KB–16 MB REU**.
Supports a 1351 mouse in port 1 and joystick in port 2.

## Download

- **D64:** recommended; includes the program and matching disk modules.
- **ZIP:** playable D64/PRG/modules, GPL-3.0 license, quick start and source.
- **PRG:** requires matching KPM7.KPM/KPM8.KPM on program drive 8.
- **SHA256SUMS:** checksums for the uploaded files.

Load `KAWARI-PAINT`,8,1 and RUN. Choose **Prefs > Cache Disk Tools** before
swapping to an artwork disk. Space toggles the normal interface; M enters/exits FatBits.

## Highlights

- Drawing tools, custom brushes, keyed transparency and hardware-assisted transforms.
- Four layers, visibility/locks, compaction and REU undo.
- 18-bit RGB palette editor, RGB/YUV support, ranges, Spread, cycling and gradients.
- 4×/8× layer-aware FatBits editing.
- Native layered KWP projects and KBR brush save/load.
- REU/disk overlays, spare brush restore and center/four-corner brush handles.

## Validation and limits

**91 Kawari VICE profiles and 56 native checks passed**, with a byte-identical
clean rebuild. PAL/NTSC, 512 KB–16 MB REU, stock/JiffyDOS disk access and failure
recovery are covered. **Physical validation of v0.16.0 is pending.**

Brush limit: 64 pixels per axis / 1536 packed bytes (64×48 or 48×64, not 64×64).
Several roadmap features are unfinished; see README and the beta testing guide.
Use copies of artwork and report hardware/core details with reproduction steps.

This prerelease packages the validated v0.16.0 binary unchanged; About reports
0.16.0. PRG SHA-256:
`382aceb15f1d9dbe11f37462884e6c93030311bf18444e989cd4079fa3f8727b`.

Licensed under **GNU GPL version 3 (GPL-3.0-only)**. ROMs are not included.
