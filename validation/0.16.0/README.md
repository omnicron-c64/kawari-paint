# v0.16.0 validation

The shipped PRG is `382aceb15f1d9dbe11f37462884e6c93030311bf18444e989cd4079fa3f8727b` (SHA-256).
All **27 reports / 147 top-level checks and profiles** match this binary:
**56 native checks** and **91 actual Kawari VICE profiles**.
The 512 KB minimum, four layers and 1–249 undo slots are retained.
TC64 was explicitly left untouched.

New coverage includes real KERNAL disk loading/cache retry; wrong ABI, target,
length, checksum and damaged-file rejection; KBR round trips with RGB provenance;
spare restore; preservation of all layers/palettes/undo; all five handles;
30 exact clipped stamp rasters and 20 exact menu-edge feedback restores.
PAL 512 KB, NTSC 16 MB, stock disk access and true-1541 JiffyDOS are covered.
The broader suite also tests all REU sizes, pointer/input, drawing, FatBits,
color ranges, compaction and 161,510-byte dense projects.

The old UI fixture was updated to warm disk-module caches via executed REU DMA,
and the legacy geometry wall-clock allowance was increased for the shared host.
Those groups were rerun without changing the frozen PRG. Final aggregate
verification passed all 18 VICE reports. Incremental checks use a process lock
to coordinate parallel runners and reuse only exact hash-matched reports.

A clean source/generator copy reproduced the PRG, D64, both KPM sidecars,
symbols and ABI byte-for-byte. ROM paths/hashes are recorded for provenance;
ROM payloads and private physical-machine state are not distributed.

| Report | Checks / profiles |
|---|---:|
| layers-test-results.json | 10 |
| project-format-test-results.json | 7 |
| palette-test-results.json | 4 |
| zoom-worker-test-results.json | 6 |
| fatbits-input-test-results.json | 8 |
| fatbits-tools-test-results.json | 6 |
| ranges-test-results.json | 7 |
| brush-storage-test-results.json | 4 |
| brush-format-test-results.json | 4 |
| reu-kernel-vice-results.json | 20 |
| worker-vice-results.json | 4 |
| layers-vice-results.json | 2 |
| layers-jiffy-vice-results.json | 2 |
| layer-workflow-vice-results.json | 6 |
| palette-vice-results.json | 4 |
| geometry-vice-results.json | 4 |
| path-vice-results.json | 6 |
| ui-vice-results.json | 4 |
| creative-vice-results.json | 6 |
| increment-vice-results.json | 4 |
| project-compat-vice-results.json | 4 |
| layer-ui-vice-results.json | 3 |
| ui-modules-vice-results.json | 2 |
| fatbits-vice-results.json | 7 |
| fatbits-tools-vice-results.json | 2 |
| ranges-vice-results.json | 5 |
| brush-storage-vice-results.json | 6 |

See `summary.json`, the individual reports and `docs/BRUSHES.md`.
