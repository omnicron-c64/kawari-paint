# Disk modules and brush format — v0.16.0

All offsets below are relative to the **owner-1 system REU bank**, not C64 RAM
or Kawari VRAM. The arena remains 448 KiB, leaving one 64 KiB undo slot at the
512 KiB minimum. Four live and four transactional staging layer records remain.

| Purpose | System REU range | CPU execution/data window |
|---|---|---|
| Palette editor, disk module 7 | C000–DFFF reservation | 8000–B3FF modal window |
| Brush setup/spare service, disk module 8 | 7400–77FF | CB00–CEFF (1 KiB) |
| Brush-overlay saved workspace | 7800–7EFF | Saves/restores C800–CEFF |
| Spare pixels | E000–E7FF | E000–E7FF packed CPU cache |
| Spare metadata/RGB | E800–E8FF | CA00 temporary workspace |
| Current brush RGB | E900–E92F | C810 file header / 4800 transfer staging |

Palette module 7 is capped at 8 KiB so it cannot reach spare storage. Other
modules retain their previous slots. Modules 1–6 remain boot-resident and are
cached at startup; FatBits retains its compressed bootstrap. Modules 7–8 are
cold and load from device 8 when needed. The loader resides in the embedded
project overlay, avoiding a second disk loader in scarce resident C64 RAM.

A cold load runs outside another large overlay. It saves CPU canvas/workspace,
opens a known sequential filename using KERNAL, reads and validates into
4000 staging, checks expected metadata/build identity, rolling payload checksum,
CRC16 and exact EOF, then publishes bytes and the ready flag into REU. Only
then may `module_load` copy and checksum code before execution. A failure
restores the graphics context without publishing an executable cache.

KERNAL serial routines can return with IRQ enabled. Every transition to $01=$35
uses SEI with status restoration after returning to the KERNAL bank. File/RGB
results that must survive overlay return use staging outside C800–CEFF; that
workspace is restored byte-for-byte by the small-overlay dispatcher.

## KPM1 sequential module

| Offset | Size | Meaning |
|---|---|---|
| 0 | 4 | `KPM1` |
| 4 | 1 | Format version 1 |
| 5 | 1 | Module ID 7 or 8 |
| 6 | 2 | Little-endian CPU target (8000 / CB00) |
| 8 | 2 | Unpacked payload byte length |
| 10 | 2 | Two-byte rolling checksum: a+=byte, b+=a, each modulo 256 |
| 12 | 8 | Build ABI fingerprint, SHA-256 prefix of runtime sources/generators |
| 20 | 4 | Zero reserved bytes |
| 24 | length | Raw executable payload |
| end | 2 | Little-endian CRC16-CCITT-FALSE over header + payload |

Expected target, length, checksum and ABI come from the running application.
The fingerprint prevents mixing build layouts; it is not a cryptographic
signature or a general-purpose plug-in trust mechanism. Only these two known
module IDs/files are supported. Disk modules and palette/spare addresses are
verified by build-time bounds. Loaded code is checked again on every dispatch.

## KBR1 sequential brush

| Offset | Size | Meaning |
|---|---|---|
| 0 | 4 | `KBR1` |
| 4 | 1 | Version 1 |
| 5 | 1 | Width 1–64 |
| 6 | 1 | Height 1–64 |
| 7 | 1 | Transparency key 0–15 |
| 8 | 1 | Handle: 0 TL, 1 center, 2 TR, 3 BL, 4 BR |
| 9 | 2 | Payload length ceil(width/2)×height, at most 1536 |
| 11 | 5 | Zero reserved bytes |
| 16 | 48 | RGB triplets, 16 colors, each component 0–63 |
| 64 | length | Packed rows, high nibble first; unused odd-row low nibble ignored |
| end | 2 | Little-endian CRC16-CCITT-FALSE over header + pixels |

Loads validate the header and complete stream in staging before replacing the
current brush or its spare. Brush-local RGB is preserved in REU and is not
applied to the artwork. The host oracle is `tools/brush_format.py`. KBR1 is
independent of KWP2/PCR1 and contains no executable code.
