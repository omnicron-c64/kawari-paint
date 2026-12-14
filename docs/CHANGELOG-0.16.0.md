# v0.16.0

- Added cold disk-loaded palette-editor and brush-service overlays, with known
  module metadata, build ABI, rolling checksum, CRC16/EOF validation and REU
  caching. Prefs > Cache Disk Tools loads both before swapping artwork media.
- Kept the 512 KB REU minimum, four live/staging layers, and existing undo depth.
  Spare brush storage fits inside the existing system reservation.
- Added native KBR1 brush save/load with pixels, key, geometric handle and RGB
  provenance. Failed loads leave current/spare brushes and artwork intact.
- Added Store Spare / Restore Spare; successful pickup/load retains the previous
  custom brush. Spare restore is independent of canvas undo.
- Added center and all four corner handles, normal/FatBits signed clipping, clean
  menu-edge previews and stable stationary FatBits handle feedback.
- Fixed RAM/ROM banking and IRQ protection in disk-module/brush file paths, and
  moved palette output outside restored small-overlay workspace.
- Added native format/handle tests and real PAL/NTSC/JiffyDOS VICE transaction,
  module-fault, exact stamp and preview restoration tests. TC64 left untouched.

Distribution changes: use the D64, or keep matching KPM7.KPM and KPM8.KPM on
program drive 8 with the PRG. The PRG alone no longer contains every tool.
See [the guide](BRUSHES.md) and [format details](DISK-MODULES.md).
