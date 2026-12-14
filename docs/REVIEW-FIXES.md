# v0.9.0 interface and drawing review

This milestone addresses the user's review of v0.8.0. The TC64's live session
is separate from the VICE validation and release artifacts.

| Report | Behavior in v0.9.0 |
|---|---|
| REU information and attachment after startup | Prefs → REU Info / Rescan shows detection, capacity in KB, available undo slots and used slots. Rescan detects a newly attached REU and migrates the existing VRAM undo while preserving the document, palette and brush. An already active REU history is not reinitialized. |
| Input and keyboard help | Prefs → Keyboard Shortcuts opens two pages of implemented C64 bindings. Mouse is 1351 on port 1; joystick is port 2. Select either under Prefs, or press Shift-M for mouse and Shift-J for joystick. Plain M/J remain reserved for future DPaint tools. |
| Joystick too slow for travelling to controls | Prefs → Joystick Speed selects 1, 2 or 4 pixels per frame. F4 switches between slow and fast; the status caption reads JOY 1PX, JOY 2PX or JOY 4PX. Release controls before pressing keyboard commands. |
| Whole canvas redraws when opening a menu | Opening draws the popup directly. Closing restores its rectangle and the chrome it covered, without uploading the full document. |
| Missing first round brush and duplicate one-pixel square | The first round icon and brush are one pixel. The first square is 2×2, four pixels. Larger presets retain their existing footprints. |
| Curve acceptance is slow | The exact 32 sampled segments are cached while bending. Erasing and accepting an unchanged curve reuse the samples without multiplying them again. |
| Oversized pickups appear successful | An invalid selection suppresses its marquee and displays LIMIT: 64 PX / 1536 BYTES before release. Rejection retains the previous brush. Pickup packs canonical CPU artwork, including pixels beneath UI, rather than copying menu colors from display VRAM. |
| Background B overlaps its sample | B moves left of the background swatch. |
| Large fills take too long | Uniform pages use a byte scan, one snapshot and a direct full-page fill. Nonuniform regions retain connected scanline fill, with a shorter canonical-pixel test. Run/Stop is checked before the uniform fast path and between connected-fill spans. |
| Tools stop at menus | Document clipping uses the full 320×200 page. Display feedback separately clips around UI. Flood fills, stamps, filled/outlined geometry and brush pickup update covered artwork without overwriting chrome. Held ordinary drawing gestures and filled freehand can continue beneath it. Start clicks on controls remain UI actions; hide UI with Space to place points directly on covered artwork. |
| A held custom brush corrupts a menu | Opening a menu removes the floating stamp and suppresses feedback while the menu is open. Menu clicks also cancel pinned rotation feedback. |
| About is invisible | Picture → About opens a visible information window. |
| Double brush size has a limit | The existing finite brush budget remains explicit: at most 64 pixels on either axis and ceil(width/2)×height ≤ 1536 bytes. 64×48 and 48×64 fit; 64×64 does not. Doubling both axes quadruples area. An oversized transform reports the limit and leaves its source intact. |
| Rotation does not have a bounding box | Z rotates clockwise 90°. With a custom brush selected and the pointer on the canvas, Shift-Z pins it inside an outer bounding box. Grab the lower-right corner, drag and release for a clockwise quarter turn. Right-click or Run/Stop cancels. A main-CPU fallback supports quarter turns on cores without the optional auxiliary CPU. |

The pinned rotation interaction currently commits quarter turns. Arbitrary-angle
rotation, movable brush handles, shear and bend remain DPaint parity work.
Painting pixels hidden by chrome can require CPU composition; the floating
preview still uses clipped blits. Timing reports distinguish these operations.

## Resident memory and disk safety

Additional requester code/data use $0200–$02df, $0334–$06bf, $cf00–$cfff and
$ff00–$fff9. The REU probe scratch at $02f0 and native vectors at $fffa–$ffff
remain separate. The PRG carries their source image at $6900–$6fff; startup
relocates it before clearing the document. The tail of the $ff00 payload also contains the uniform-fill wrapper. $cf00 and $ff00 are no longer free
hardware-test hook pages.

KERNAL disk operations borrow low RAM. Entry initializes a clean system-variable
page, standard memory bounds and the text-screen page before calling CINT. The disk handoff temporarily backs
$0200–$06ff at VRAM $fa00–$feff, outside the load staging image and existing
VRAM undo. Disk exit restores low RAM and rebuilds brush, display and pointer
data from their authoritative CPU copies. Disk tests must verify successful
loads, cancellations and failures, including the native 1541 path.

## Validation

`test_review.py` covers the reports with independent pixel/gesture contracts,
late REU activation with existing undo and brush/palette preservation, and the
low-RAM handoff. `vice_review.py` checks PAL/NTSC, no REU and 16 MB, actual
emulator hot-attachment, exact framebuffer screenshots, migrated undo and
corner-drag rotation. The complete existing suites also run against this build.

`vice_kernal_context.py` replaces every page-$02 byte with a permutation of all
256 values before real save/load calls. The bitmap/palette file and resident
page must both return exactly, with and without an REU.

## TC64 milestone

On December 12, 2026, the user explicitly confirmed that v0.9.0 was tested on
the TC64 Kawari and works well. This records general user-reported hardware
success, separately from automated VICE checks and prior agent-run TC64 tests.
Individual feature coverage and the installed binary hash were not independently
verified.
