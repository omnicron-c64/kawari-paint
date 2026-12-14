# Geometry and connected fill (0.5.1)



C selects Circle: the first point is its center, and distance to the released

point determines the integer radius. O selects Ellipse: drag opposite corners

of its bounding rectangle. Zero-size shapes produce a pixel; a zero-width or

zero-height ellipse becomes a line. Reversed drags work. The existing pen sizes

apply to committed outlines; feedback remains a one-pixel reversible outline.

Samples clip against the full document or the exposed UI aperture. Centered

circles can extend beyond either; their Y coordinates remain signed until

clipping, preventing top/bottom wraparound.



Shift+C and Shift+O select filled circles/ellipses. Their feedback remains an

outline, then clipped horizontal spans fill the discrete interior on release.

The fill derives row extrema from the same midpoint boundary, so small/reversed

and clipped outlines remain consistent. Filled shapes ignore pen size while

retaining it for future strokes. Temporary extrema tables occupy RAM at

$c800-$ccc7 (since v0.7.0, shared with inactive disk workspace) and are reset on every operation.



F selects Flood Fill. Press either paint button on the target region. This is

four-connected replacement of an exact palette index, without fuzzy RGB matching.

The visible aperture limits filling while UI is shown; Space reveals the full

320x200 document. Existing pixels of the destination index do not join regions.

A same-color fill is a no-op and consumes no history. Holding fire does not

repeat a fill. Run/Stop cancels between spans, leaving the partial result with

one complete pre-fill undo snapshot. Delete replaces the former C clear shortcut;

E remains Erase, so this prototype uses O for ellipse.



## Native implementation



Circle radius preparation uses Kawari MUL to build the squared distance and

an integer square-root search; midpoint stepping then plots eight symmetric

samples. Ellipses use an integer bounding-box midpoint algorithm with signed

32-bit error terms and hardware MUL for the initial products. No floating-point

runtime or host-generated geometry is used. Hardware has no native circle or

flood-fill command. The auxiliary 6502 remains responsible for the existing

brush jobs; synchronous geometry serializes access to shared VRAM and math.



Flood fill expands horizontal runs in the canonical packed document. With REU,

Kawari block fills also paint those spans in the visible VRAM page. Two allocator

reservations hold an 8192-byte visited bitmap (owner 7) and 8192-byte ring of

2048 four-byte seed slots (owner 8). Neighboring target runs enqueue one seed.

If the ring fills, an incremental scan discovers unpainted target pixels next

to this operation's visited pixels. This completes complex regions without an

unbounded stack or treating pre-existing destination colors as visited. Tests

force capacities of one and zero to exercise dropped-seed recovery.



Without REU, v0.5.1 keeps the display active and uses the pre-fill VRAM undo

image as the immutable original-color oracle. A pixel is visited only if its

current color is the destination and its original color was the target. This

excludes pre-existing destination-colored regions without an extra bitmap.

A 256-slot, 1024-byte seed ring at $c800–$cbff shares inactive disk/worker staging.

Overflow recovery remains bounded and reads original pixels only when needed.

Spans update CPU artwork and the visible VRAM page; no display blank or lease

occurs. The old one-level undo remains complete. REU profiles still use owned

VRAM bitmap/seed buffers, keeping their history and canvas separate. Input is

polled between spans, and held fire must be released before another operation.



## Banked code and verification



The compact PRG carries worker driver, geometry module and host callback payloads

at $4000, $4700 and $5700. Entry relocates them to $c100, RAM beneath I/O at

$d000, and RAM beneath KERNAL at $f000 before clearing the document. Interrupts

are masked and native vectors installed before banking out I/O. Geometry runs

with $01=$34. Hardware callbacks reside outside the hidden-I/O bank, temporarily

select $35, and restore $34 before returning. Disk code exposes KERNAL with $36;

it must preserve all resident modules for drawing after disk use.



`test_geometry.py` executes the actual assembled bytes against independent

circle, ellipse and connected-component oracles, including degenerate/reversed

shapes, signed clipping, thick pens, moving previews, both inks, undo, allocation

failure, Run/Stop and forced queue overflow. `vice_geometry.py` checks actual

Kawari VICE PAL/NTSC, with and without 128KB REU, comparing every document and

every displayed pixel in 54 frames per profile. The separate base, worker and

disk suites remain mandatory. Physical TC64 testing is reserved for milestones;

this build does not replace the user's existing physical session automatically.



## Brush-edge regression



Previously a brush crossing the menu boundary fell back to a per-pixel CPU loop,

including iteration over invisible pixels. MATTE/REPLACE now clip DMA dimensions

to the aperture while retaining the original source stride. CPU readback uses

the same clipped packed rectangle; odd boundary nibbles remain intact. Temporary

brush dimensions are restored on every exit. COLOR/eraser fallbacks also avoid

walking the invisible remainder. Full-color feedback remains VRAM-only.



`test_increment.py` verifies filled-span pixels, Shift shortcuts, brushes at

byte/page/canvas boundaries, preserved dimensions, history and display-control

writes. `vice_increment.py` compares 28 exact frames in each of four PAL/NTSC

profiles, including a first-span capture before the fill finishes. Stopwatch

logs record real emulated preview/stamp cycles; `vice_brush_baseline.py` runs

the retained v0.5.0 PRG for a directly comparable baseline. The TC64 remains on

its verified v0.5.0 session until a separately requested milestone upload.

