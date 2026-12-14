# Palette ranges, gradients and cycling - 0.15.0

Open **Color > Palette** (P) or **Color > Ranges**. The RGB sliders retain
six-bit values 00-3F and live RGB/YUV preview. The new rows below OK/Cancel
are operated with the mouse or joystick.

## Define a range and Spread

1. Click R1-R4 to choose one of four stored ranges.
2. Select a palette swatch, then click LO to set its low endpoint.
3. Select another swatch, then click HI to set its high endpoint.
4. Click SPREAD to interpolate endpoint RGB values across that range.

Endpoints are inclusive, ascending indices 0-F. Moving one past the other
moves the other endpoint to keep the range valid. A single-slot Spread does
nothing. Interpolation uses rounded integer six-bit RGB and updates supported
YUV registers. Outside slots remain unchanged. OK/Return keeps all changes;
Cancel/Run-Stop restores the palette and every range/fill/cycle setting from
before the requester.

## Gradient fills and Shade

Select **SOLID**, **HORIZ**, **VERT**, or **SHADE**. The underline marks the
selection. HORIZ/VERT map the active range across the clipped bounds of a
filled rectangle, circle or ellipse. Choose a filled shape, drag, and release.
This works in normal view and 4x/8x FatBits. Circles use a center/radius;
ellipses use bounding corners. Zero-width/height ellipses become gradient
lines; a zero-extent gradient uses the low slot. Gradients are palette-index
bands using the colors currently in those slots.

**F5** or **Mode > Shade** toggles Shade. Left painting raises existing indices
one step through the range; right painting lowers them. Values clamp at the
endpoints. Out-of-range values and uncovered active-layer pixels stay unchanged.
The custom brush supplies a silhouette, including its transparency key. The
separate layer coverage eraser still removes coverage. Mode Matte/Color/Replace
turns Shade off. Shift-F5 remains reserved for a future Blend mode.

Shade and gradient buttons select one effect at a time. If an external project
sets both flags, gradients take precedence. Locked/hidden layers stay protected;
all sixteen indices, including zero, remain valid. Global palette/range edits
are independent of painting undo. FatBits keeps per-gesture history.

## Color cycling

Click **CY OFF/ON**, choose **Color > Cycle**, or press **Control** in normal
view or FatBits. The active range rotates; selecting another range changes
which range rotates. Each range stores its own rate and direction. Minus/plus
changes the rate from 1 to 60 raster frames per step, displayed in hexadecimal.
DIR > rotates toward higher indices; DIR < reverses it. PAL and NTSC have
different steps per second for the same frame interval.

Cycling rotates displayed RGB and raw YUV slots. Canonical palette values,
layer pixels, coverage and brush indices remain unchanged. Requesters pause it
and restore the base palette for editing/saving. An enabled cycle restarts at
its base phase after closing. Settings are saved; phase/frame counters are not.
This differs from DPaint's brush Cycle paint mode, which remains pending.

## Projects and memory

KWP2 saves all four pixel/mask layers, RGB/YUV palette, four ranges, active
range, gradient/Shade choice and cycling enable/rate/direction. KWP1 and older
KWP2 files load default range settings. All-default saves retain zeroed reserved
header bytes. Non-default settings use the CRC-covered PCR1 extension described
in KWP2-FORMAT.md. Older app versions reject that extension. KWP1 flattened
export omits these settings because KWP1 has no fields for them.

The minimum stays **512 KB REU**, with the same 448 KiB arena and history
capacities. The palette requester is large module 7; conversion and gradient
setup share small module 2. Packed boot images keep the PRG self contained.
Large painting operations remain synchronous. This release makes no physical
TC64 frame-rate claim; TC64 is not used for this milestone.
