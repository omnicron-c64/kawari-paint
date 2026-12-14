# Kawari Paint 0.15.0

- Expanded REU palette editor with four selectable ranges, low/high endpoint
  controls and rounded six-bit RGB Spread with RGB/YUV conversion.
- Horizontal/vertical range gradients for filled rectangles, circles and
  ellipses in normal view and 4x/8x FatBits, including degenerate shapes.
- F5/Mode Shade raises or lowers existing covered indices through the active
  range using brush silhouettes; range endpoints clamp and other indices stay
  unchanged. Separate coverage erasing and layer visibility/locks still apply.
- Display-only RGB/YUV cycling with per-range rate/direction, Color Cycle and
  Control toggle. Canonical palette and pixel indices stay unchanged.
- CRC-covered PCR1 KWP2 extension saves ranges, active range, fill/Shade choice
  and cycling settings with four layers and RGB/YUV. Old KWP1/KWP2 files get
  defaults; KWP1 export remains flattened. Rejected loads preserve the project.
- Palette UI moves to large module 7. Small module 2 handles conversion/math;
  packed bootstrap images and delayed relocation preserve the loading buffer.
  UI preset rendering joins module 6 with module-error recursion protection.
- Minimum REU stays 512 KB, arena 448 KiB, existing history capacities unchanged.
  Program images are self contained in the PRG/D64. TC64 is not contacted.

The controls guide is PALETTE-RANGES.md. Gradient rendering and large brush
edits remain synchronous. HSV, palette presets, contoured/flood gradients,
Smear/Blend and brush Cycle paint mode remain future work.

Validation passed: 24 reports, 133 top-level checks/profiles (85 VICE and
48 native), including 180 exact FatBits pane projections. Tests cover PAL/NTSC,
512 KB through 16 MB startup, enhanced/legacy pointers, module corruption and
recovery, gradient/Shade/cycling oracles, stock/JiffyDOS range projects, dense
161,510-byte four-layer files, failure transactions and existing drawing tools.
The tested PRG SHA-256 is
`522ec942d132b421b930196b9e830fd424192d6486c68509b39e12914f2a4838`.
A fresh source build reproduces it. TC64 was not contacted.
