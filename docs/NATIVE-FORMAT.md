# KWP1 legacy artwork format (v0.3)

Version 0.12.0 uses [KWP2](KWP2-FORMAT.md) for editable projects. KWP1 remains
supported for importing flat artwork and exporting the visible composite.
The implementation notes below describe the original single-image edition.

A closed Commodore **SEQ** file named `NAME.KWP`. It contains exactly **32,066
bytes**, without a PRG load-address prefix. All multibyte fields are little
endian. The first format version supports the current 320×200×16 backend.

| Offset | Bytes | Meaning |
|---|---:|---|
| 0 | 4 | ASCII/PETSCII `KWP1` |
| 4 | 1 | Format version, 1 |
| 5 | 1 | Packed graphics mode, 2 (320×200×16) |
| 6 | 2 | Width, 320 |
| 8 | 2 | Height, 200 |
| 10 | 2 | Bitmap byte count, 32,000 |
| 12 | 1 | Foreground palette index, 0–15 |
| 13 | 1 | Background palette index, 0–15 |
| 14 | 2 | Reserved, zero |
| 16 | 48 | 16 palette entries, each R/G/B, three unsigned 6-bit values |
| 64 | 32,000 | Linear packed artwork, 160 bytes per row; left pixel in high nibble |
| 32,064 | 2 | CRC16-CCITT-FALSE of bytes 0–32,063, stored low byte first |

CRC parameters: polynomial `$1021`, initial `$ffff`, no reflection, no final
XOR. Check vector `123456789` gives `$29b1`. The trailer's byte order is little
endian even though the CRC's internal bit processing is most significant bit
first. EOF must occur on the second CRC byte. Trailing data is rejected.

Files preserve every artwork pixel, including pixels obscured by the UI, all
48 RGB components, and foreground/background ink indices. The UI, cursor,
brush cache, undo history, and current view/tool are not serialized. Palette
values are the live Kawari RGB registers, not a fixed preset. Their unused
fourth register per slot is not part of the RGB palette. Composite-output
luma/phase/amplitude calibration is not stored in this RGB format.

## Native disk behavior

**F3** saves, **F5** loads, **F7** cycles device numbers 8–11. The modal dialog
shows the selected device and accepts a 1–12 character base name; `.KWP` is
added automatically. Allowed characters are A–Z, 0–9, hyphen and underscore.
Typing the first character replaces the displayed default name; Delete edits
it, Return accepts, and Run/Stop cancels. F7 also works inside the dialog.

Saving creates a new SEQ file using the KERNAL jump-table file API. Existing
names return DOS 63 (`FILE EXISTS`) and remain unchanged; choose another name
for a new revision. Save completion is checked after CLOSE through the drive
error channel, so a failed flush is not reported as success. A failed save
can leave an incomplete new file; it will fail the native loader's validation.

Loading is transactional with respect to artwork, palette, inks and history:

1. The dialog uses the stock VIC text screen in main RAM. The inactive Kawari
   graphics page at `$0000–$7cff` becomes the staging buffer.
2. Read/validate the header, stage 32,000 bitmap bytes, check CRC and exact EOF,
   close the data channel and check the drive's final status.
3. Only then copy the staged artwork to the authoritative CPU document, apply
   the RGB palette and ink indices, and start a new empty undo history.
4. On failure, recompose the original document from CPU RAM and restore its
   RGB palette. The spare-page undo backup and brush at the tail of VRAM remain
   intact. No failed load is added to history or partly committed.

The modal screen temporarily gives RGB slots 0/1 black/white contrast, then
restores the saved live palette on save, error or cancellation. A successful
load uses the incoming palette instead. Palette writes never request EEPROM
persistence. The painter's zero page is saved separately from the KERNAL
editor's zero-page context; I/O runs with BASIC ROM disabled and KERNAL visible.
Channels 2 and 15 are closed in that order before returning to graphics mode.

## Diagnostics

`disk_result` in `build/symbols.json` is the native result byte:

| Value | Meaning |
|---:|---|
| 0 | Completed |
| 1 | Cancelled |
| 2 | Device/KERNAL serial error |
| 3 | Drive DOS error (`disk_dos_code` and `dos_text` contain details) |
| 4 | Invalid or unsupported header |
| 5 | Truncated file |
| 6 | CRC mismatch |
| 7 | Unexpected trailing data |
| 8 | Invalid filename |

The dialog prints the actual DOS message. Missing file is DOS 62, existing
file is 63. A full disk can report 67 when no data sector can be allocated, or
72 when the directory has no slot; both are preserved as drive errors.

## Verification and host tools

`tools/native_format.py` independently encodes and strictly decodes KWP1 using
Python's CRC implementation. `tools/disk_image.py` creates and extracts D64
fixtures. These are build/test helpers; the C64 performs its own file I/O,
checksum and validation without a host dependency.

`tools/vice_disk.py` runs real native routines in the authorized Kawari VICE
fork against D64 media. It tests:

- save → mutate artwork/RGB/inks → load → save, then compare both native files
  byte for byte with the independent encoder;
- PAL with virtual IEC and NTSC with hardware-level 1541 emulation, with virtual
  device traps explicitly disabled for the latter;
- damaged checksum, truncation, unsupported headers, out-of-range RGB, extra
  bytes, missing files, unsafe names, missing devices and recovery;
- unchanged artwork, live RGB and working undo after rejected loads;
- existing-file protection, exhausted data sectors and a full directory;
- real filename-dialog input, default-name load, drive cycling and cancellation.

Results, program/emulator/runner hashes, D64s, monitor scripts and memory dumps
are retained under `build/disk-results.json` and `build/disk-*`. Physical drive,
cartridge fastloader and alternate KERNAL compatibility remain hardware work.

![Tested native save dialog](../build/disk-dialog/save-dialog.png)

## REU and layers (0.11.0)

KWP1 remains the single-canvas format above. REU module images, allocator
metadata, reserved layer records and undo are not serialized into it. Actual
layer editing and a versioned multi-layer project format are a later milestone.
Loading KWP1 does not reset the application arena or invalidate cached code.
