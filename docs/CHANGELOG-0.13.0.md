# 0.13.0 - REU UI modules and FatBits

Press M or click Magnify. FatBits provides a cropped 1:1 reference view with a
locator and a 4x/8x pixel-editing pane. Zoom/grid/pan/layer controls are clickable;
reference clicks recenter the view. Foreground/background pen, coverage erasing,
composite picking and shared per-gesture undo operate on the active layer.
Other tools return in the normal view, with the prior brush/tool/preset intact.
Held entry/exit keys are consumed until release, including M and Space.

The former resident UI decoder/backing code is a guarded REU executable module.
Chrome streams through a small input buffer after checksum/length validation.
A separate large FatBits module shares the borrowed canvas window with project
I/O. Code/data/context regions are disjoint and the minimum stays 512 KB REU.
The resident main area has 472 bytes free, compared with 42 in 0.12.1.

Magnification uses the extra 6502 with allocator-owned source/output stages.
Expanded rows are reused vertically; the blitter copies completed panes.
Missing, expired or stale jobs fall back to a bounded host renderer, re-reading
canonical source pixels before recovery. Worker reset precedes lease release.
Normal brush transforms reinstall their own worker and remain available afterward.

KWP2 layer/palette files, compressed staging and undo capacities are unchanged.
Zoom/grid/origin are session view settings. No grid/locator bytes enter files,
layer masks or undo. A failed lease claim preserves foreign allocations.

Validation covers exact pane pixels, page-edge/opaque-zero edits, reference
mapping, clickable controls, one undo per gesture, C64 mouse/keyboard wiring,
held-key entry/exit, auxiliary bounds and failure recovery, module corruption,
all supported REU sizes, PRG/D64 startup, standard drawing/palette/layer workflows,
and stock/JiffyDOS project round trips. Reports identify the exact release PRG.
TC64 testing and physical timing remain the next hardware milestone.
