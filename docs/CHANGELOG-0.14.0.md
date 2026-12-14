# Kawari Paint 0.14.0

- Layer-aware custom brushes in 4x/8x FatBits: Matte, Color, Replace,
  foreground/background ink, coverage erasing, source-document clipping,
  continuous stroke interpolation and an idle footprint outline.
- Native straight lines, outline/filled rectangles, circles and ellipses in
  FatBits, with temporary drag feedback and one undo step on release.
  Outline tools can use the current custom brush; filled shapes use solid ink.
- Clickable tool icons, diagonal filled regions, custom-brush cell, D/B/V/R/C/E
  tool keys and shifted filled shapes. FatBits visibility/coverage eraser move
  to O/I so V/E retain their DPaint tool meanings. Normal-view keys are unchanged.
- A bounded dirty bitmap replaces the pixel feedback list. Reference updates
  use packed row transfers and zoom updates skip unchanged cells.
- REU minimum stays 512 KB; arena, VRAM leases, KWP2 format and history depths
  are unchanged. No TC64 access or hardware validation is performed here.

Brush pickup/transforms, other built-in pen sizes, curves, flood fill, polygons,
filled freehand and airbrush remain normal-view operations. The prior tool and
brush selection return on exiting FatBits. See FATBITS.md for full controls.

Validation: 22 reports with 121 top-level checks/profiles, including 80 actual
Kawari VICE profiles and 41 native checks. The FatBits suites compare 168 pane
projections pixel by pixel. PAL/512 KB and NTSC/16 MB exercise the new tools;
existing regressions cover all supported capacities, enhanced/legacy pointers,
worker fault recovery, palette conversion and stock/JiffyDOS project I/O.
The tested PRG SHA-256 is
`bca80fe00df7bb3a93b9b1369b026f374110182c6bc8afcc43249e08f9b12e09`.
A fresh build reproduces that binary. TC64 was not contacted.
