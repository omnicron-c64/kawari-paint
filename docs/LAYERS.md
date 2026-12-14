# Layers and layered projects — 0.12.1

Choose **Picture → Layers**. Use the 1351 mouse (or joystick pointer) to click:

- A layer number/name to select the active layer.
- Its **[V] / [-]** visibility box to show/hide it.
- Its **[L] / [-]** lock box to lock/unlock it.
- **[ CLOSE ]** to return to painting.

Visibility/lock clicks affect that row without changing the active selection.
One press produces one action; release before clicking again. The blank gaps
between rows do not select a layer. Keyboard controls remain available:

| Key | Action |
|---|---|
| 1–4 | Select the active layer |
| V | Toggle its visibility |
| L | Lock/unlock its artwork |
| N | Rename it, up to eight characters |
| U / D | Raise/lower it in the stacking order |
| E | Toggle the coverage eraser |
| P | Brush pickup: active layer (0) or visible composite (1) |
| C | Compact visible layers into the active layer |
| A | Compact all four layers into the active layer |
| Return / Run-Stop | Close the requester |

The list marks the active layer with `*`, visibility with `V`, and locks with
`L`. The order line runs bottom to top. The paint status bar shows `L1 V--`
for layer 1, visible, unlocked, ordinary painting. `K` marks a lock and `E`
marks the coverage eraser. Hidden or locked active layers do not accept paint.

Each layer has independent 320×200 packed pixels and a separate one-bit
coverage mask. All sixteen indices, including zero, remain real paint colors.
The palette is shared. Left paints foreground; right paints background. The
coverage eraser removes coverage, revealing lower visible layers. CLR clears
coverage on the active layer. Transparent pixels ultimately reveal project
backdrop index zero, independent of the currently selected background ink.

Tools write only the active layer. Flood fill considers both coverage and
index: an opaque zero-color outline differs from a transparent region. The
color picker samples the visible composite. Active-layer brush pickup maps
uncovered pixels to the current brush key; visible pickup samples the clean
composite. Menus and floating feedback are excluded from both sources.

Compaction unions the coverage of the merged layers and writes their visible
composite into the active layer. The other merged layers become empty. Hidden
layers remain intact when using C; use A to include them explicitly. C requires
a visible destination. Any locked merged source or destination prevents the
operation. Compaction is undoable, including restoration of the source masks.
Internally, cleared source pixel bytes remain available behind zero coverage
so a 64 KiB undo record can restore a four-layer compaction.

## Save, load and export

**Picture → Save** writes a compressed KWP2 `.KWP` project containing all four
pixel/mask records, shared RGB palette, supported raw YUV palette, names,
stacking order, visibility, locks, active selection and ink colors. Hidden
layers are saved. Undo history and the current custom brush are session state,
not serialized in a project. Loading leaves the current custom brush intact;
a successful load clears painting undo.

**Picture → Load** accepts KWP2 and the previous KWP1 format. KWP1 imports as
one opaque base layer and three empty layers. **Picture → Export KWP1** writes
a flattened copy of the visible composite and RGB palette, preserving the
editable project. Use a new filename: existing files are protected with DOS 63.
Devices 8–11 remain supported, with F7 changing the device in the filename
requester.

An incoming project is decoded into separate REU staging records. Header,
metadata, decoded lengths, CRC16, EOF and DOS status must all succeed before
publishing it. Bad/truncated files leave the previous layers, palette, custom
brush and undo intact. The CPU canvas is restored after every modal exit.

A project with incompressible data needs approximately 161 KB. Keep project
media separate from the program disk; a D64 cannot hold the application plus
a worst-case four-layer project. D81 or host-directory storage is preferable
for larger collections. Compression is lossless; disk-full errors are reported.
The application uses KERNAL file calls, allowing JiffyDOS C64/1541 ROM pairs
without a private serial loader. Test ROMs remain private and are not bundled.

## Memory and performance

At least 512 KiB REU is required. The upper 448 KiB contains live layers,
staging, modules and reserved brush/composite buffers. Undo uses 64 KiB slots:

| REU | Undo slots |
|---|---:|
| 512 KiB | 1 |
| 1 MiB | 9 |
| 2 MiB | 25 |
| 4 MiB | 57 |
| 8 MiB | 121 |
| 16 MiB | 249 |

Two MiB or more provides more useful drawing history. The 512 KiB minimum is
retained, with transactional loading taking priority over a deeper undo ring.

Dirty rectangles limit recomposition. The blitter still handles floating
brush feedback and contained matte/replace stamps when the active layer is
the only visible layer. Coverage is then built eight pixels at a time. With
multiple visible layers, stamping updates active pixels and coverage on the
6510 before compositing; it cannot read a flattened display back into a layer.
Larger brushes and mixed-coverage fills can therefore take longer than small
strokes or uniform fills. This release does not claim 60 fps for every tool.

See [the REU layout](REU-KERNEL.md) and [the KWP2 wire format](KWP2-FORMAT.md).


## Interface refresh in 0.12.1

Space reuses the clean REU composite when hiding the interface; showing it
restores cached UI edges and updates the current status. Dropdowns capture their exact underlying rectangle in
the reserved REU scratch buffer and restore it on close, including any toolbox
pixels beneath it. Neither operation recomposites an unchanged four-layer
canvas. Modal entry blanks the display before loading the overlay, preclears
the text page before KERNAL initialization, and enables it once Layers is ready.
Modal exit keeps it hidden until the graphics and pointer have been restored.
The requester uses saved low RAM for sprite masks outside the text screen.

While Layers is open, enhanced pointer planes temporarily use VRAM $0600.
The active coverage mask is already flushed to REU and is reloaded on exit;
the normal pointer plane address overlaps the modal low-RAM backup.
