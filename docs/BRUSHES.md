# Brush files, spare brush and handles — v0.16.0

## Program disk and REU

Use the release D64 on device 8 with **512 KB–16 MB REU** enabled. Keep the
program disk available for the first palette/brush operation. These tools
load from matching `KPM7.KPM` and `KPM8.KPM` files and then remain cached.
**Prefs > Cache Disk Tools** explicitly loads both before you swap media.
Artwork/brush requesters independently select drives 8–11 using F7.

If `PROGRAM DISK: RETRY` appears, insert this release's program disk in drive 8
and repeat the operation. Missing, truncated, mismatched or damaged disk
modules are not published into the cache or executed. Modules from another
build are rejected, even if their filename is correct. REU cache checksums
are checked whenever executable overlays are loaded.

## Brush menu

| Item | Action |
|---|---|
| Store Spare | Keep a copy of the current custom brush in REU |
| Pick Up / B | Drag an inclusive rectangle; a successful replacement keeps the previous custom brush as spare |
| Half / Double | Existing auxiliary-6502 scaling, subject to the brush-size limit |
| Flip X / Flip Y / Rotate | Existing transforms; geometric handle choice follows the new dimensions |
| Restore Spare | Restore the stored brush without consuming it |
| Load Brush | Read a native `.KBR` file, retaining the previous brush as spare on success |
| Save Brush | Write a new `.KBR` file; use a new name to avoid DOS file-exists errors |
| Handle | Open the keyboard handle requester |
| Built-in | Return to a built-in brush |

Shift-B continues to reselect the current custom brush after using a built-in
brush. It does not exchange the spare. Store/Restore Spare operate independently
of painting undo. Neither command consumes an undo slot.

A brush contains palette **indices**. Left mouse uses its colors in Matte mode;
right mouse paints its silhouette with background. The transparency key is
captured from background at pickup and preserved in the file/spare.

## Center and corner handles

Choose **Brush > Handle**, then:

| Key | Pointer attachment |
|---|---|
| 0 | Top left (default, preserves the earlier placement convention) |
| 1 | Center: floor((width−1)/2), floor((height−1)/2) |
| 2 | Top right |
| 3 | Bottom left |
| 4 | Bottom right |

Return/Run-Stop cancels. This requester currently uses the keyboard.
The same attachment controls brush strokes, shape-outline brush samples and
FatBits. Negative origins clip at the document edge without wrapping. Normal
floating feedback restores only visible artwork, keeping menus clean. FatBits
shows a document-clipped footprint; stationary centered/corner feedback is
reused rather than continually redrawn.

## Files and palette behavior

Names are 1–12 valid characters; `.KBR` is added automatically. Files save the
brush pixels, dimensions, key, handle and 16-slot six-bit RGB palette. Loading
**keeps the picture's RGB/YUV palette and range/cycling settings**. Imported
palette values remain attached to the brush for later saves and spare restore;
a separate “use brush palette” command is future work. Pickup attaches the
current RGB palette. Transforms retain that palette provenance.

A failed load leaves the previous brush, spare, drawing, palette and undo
intact. Packed-file staging is separate from REU layer records. Palette-only
metadata is never applied to the canvas implicitly.

Brush limits remain **64 pixels per axis and 1536 packed bytes**. A 64×48 or
48×64 brush fits; 64×64 does not. Sparse CPU brush rows use 32 bytes each;
files use tightly packed rows. The spare stores the full 2048-byte CPU cache
plus metadata in the existing system REU allocation.

KWP2 continues to save four layers, RGB/YUV palette and PCR1 range settings.
Custom/spare brushes are separate `.KBR` files and are not added to KWP2 by
this milestone. The spare is session memory and is lost on restart.

## Validation

Real Kawari VICE tests cover PAL 512 KB, NTSC 16 MB, JiffyDOS 1541 I/O,
missing/bad program modules, KBR round trips, brush-local palette provenance,
spare restore, rejected brush files, layer/palette/undo preservation, all five
handles and exact menu-edge feedback restoration. Native execution additionally
checks FatBits handles and malformed headers. See `validation/0.16.0`.
TC64 testing was deliberately deferred at the user's request.
