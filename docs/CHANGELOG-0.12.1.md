# 0.12.1 - Layer mouse controls and interface refresh

- Click layer names, visibility and lock boxes in Picture / Layers. The
  existing mouse/joystick input setting applies; keyboard controls remain.
- Click Close to resume painting. Visibility and lock edits leave selection
  unchanged, and pressed buttons are debounced.
- Space uses the existing REU composite instead of recomputing every layer.
- Dropdowns capture and restore their own underlying rectangle, avoiding a
  full toolbox redraw on every menu selection.
- Keep graphics/text transitions hidden until ready; clear the borrowed text
  screen before ROM initialization and keep sprite masks outside that screen.

Requires at least 512 KB REU. TC64 testing remains a separate milestone.

Measured PAL/512 KB CPU-cycle reductions versus v0.12.0: hide 82.6%, show
93.2%, dropdown close 91.1%. Capturing a new popup adds work on initial open;
combined close/open is approximately 73.5% faster. These are emulator-cycle
measurements rather than physical TC64 timings.

Validation covers exact UI frames, enhanced/fallback pointer pixels, click
edges and hit targets, active layer selection, drawing and coverage masks,
compaction/undo, palette editing, compressed project round trips and failed
load preservation. See validation/0.12.1 for reports tied to the release hash.
