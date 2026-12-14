# KWP2 project format

All integers are little-endian. A file consists of a 256-byte header, eight
RLE streams in layer order (pixels then coverage for layers 0–3), and a
two-byte CRC16-CCITT. CRC polynomial is `$1021`, initial state `$ffff`, no
reflection and no final XOR. It covers the header and encoded stream bytes.
The stored CRC is low byte first. No data may follow it.

| Header offset | Length | Meaning |
|---|---:|---|
| 0 | 4 | ASCII `KWP2` |
| 4 | 1 | Version 2 |
| 5 | 1 | Kawari packed 4-bit mode identifier 2 |
| 6 | 2 | Width 320 |
| 8 | 2 | Height 200 |
| 10 | 1 | Layer count 4 |
| 11 | 1 | Active layer, 0–3 |
| 12 | 1 | Visibility mask, low four bits |
| 13 | 1 | Artwork-lock mask, low four bits |
| 14–15 | 2 | Foreground/background indices, each 0–15 |
| 16 | 1 | Transparent-composite backdrop index, 0–15 |
| 17 | 1 | Raw YUV data present, 0 or 1 |
| 18 | 4 | Layer permutation, bottom to top |
| 22 | 2 | Reserved, zero |
| 24 | 32 | Four names, eight printable ASCII bytes each, values 32–95 |
| 56 | 8 | Reserved, zero |
| 64 | 48 | RGB triplets for slots 0–15, each component 0–63 |
| 112 | 48 | Raw Kawari YUV registers `$a0–$cf`, when supported |
| 160 | 24 | Optional PCR1 palette settings, or all zero |
| 184 | 72 | Reserved, zero |

Each pixel stream decodes to exactly 32,000 bytes. Rows have a 160-byte stride;
the high nibble is the left pixel. Each coverage stream decodes to exactly
8,000 bytes: stride 40, high bit is the leftmost of eight pixels. A set bit
means opaque. There is no reserved transparent color index.

For each RLE packet, `n=(control & 127)+1`:

- Control 0–127: copy the next n literal bytes.
- Control 128–255: repeat the next byte n times.

The stream ends when its fixed decoded length is reached. A packet exceeding
the remaining decoded length is invalid. Decoders must reject truncation,
invalid/reserved header values, duplicate order entries, out-of-range RGB,
checksum failures and trailing data before changing an open project. Every
stream is bounded; no decoder can consume an unbounded packet sequence.

The native encoder groups packets within 256-byte DMA chunks. Equivalent
encoders may choose different packets. Compare decoded projects rather than
requiring identical compressed bytes. The independent Python implementation
is `tools/project_format.py`; it also imports/exports KWP1.

A minimum blank four-layer project is roughly 2.8 KB. Incompressible data from
the native encoder requires approximately 161 KB including the header and CRC.
The format includes neither undo nor executable modules. Unsupported optional
YUV output is reconstructed from RGB; raw YUV is restored when the output core
exposes the registers.

## PCR1 palette settings (0.15.0)

Bytes 160-183 are either all zero (the original defaults), or:

| Offset | Length | Meaning |
|---|---:|---|
| 160 | 4 | ASCII PCR1 |
| 164 | 1 | Active range 0-3 |
| 165 | 1 | Fill: 0 solid, 1 horizontal, 2 vertical |
| 166 | 1 | Shade flag 0/1 |
| 167 | 1 | Cycling enabled 0/1 |
| 168 | 16 | Four records: low, high, frame interval, direction |

Each range satisfies 0 <= low <= high <= 15, interval 1-60, direction 0
(higher indices) or 1 (lower). The active range supplies gradients, Shade and
the single cycling channel. Gradients take precedence over Shade if both are
set externally. Defaults: active range zero, solid, Shade/cycling off, and four
records (0,15,6,0). Default saves omit the tag. Unknown tags, invalid fields or
nonzero reserved bytes are rejected before publication. The existing CRC covers
the extension. Pixel/mask streams and file-size bounds stay unchanged. A rejected
load preserves the current layers, palette and settings. KWP1 import uses
defaults; KWP1 export omits the extension. Earlier app versions reject PCR1.
