# Expanding byte codes with transposed lookup tables

A packed byte stream selects one output record per code. If every record
has width W, one 256-byte translation table per output position suffices.
The implementation translates whole columns using `bytes.translate` and
writes them back into the correct positions of one interleaved buffer.
It requires no repeated pages or prior state.

## Interface

`direct`, `strong` and `optimized` take `(kind, settings, data)` and return
one immutable byte string in input order. `data` is any `bytes` value,
including empty. The settings must define the conversion for all 256 codes.

| Kind | Settings | Output for code x |
|---|---|---|
| `rgb` | Tuple of 256 RGB integers from 0 to 0xffffff | Palette entry x as three big-endian bytes |
| `octal` | None | Backslash and three ASCII octal digits |
| `sensor` | Integer pair (zero, gain), 0 ≤ zero ≤ 255 and 1 ≤ gain ≤ 128 | (x − zero) × gain as signed 16-bit little-endian |
| `varint` | None | Unsigned LEB128, one or two bytes |

```python
from trial import optimized

data = bytes((127, 128, 130))
assert optimized(("sensor", (128, 2), data * 100)) == b"\xfe\xff\x00\x00\x04\x00" * 100
```

In the example, the low-byte column starts with FE 00 04 and the high-byte
column starts with FF 00 00. Interleaving them preserves sample order.

## Compared methods and costs

- Direct converts every code and joins the records.
- Strong computes all 256 records once per call, gathers references with
  a list comprehension and joins them. Both table methods use Direct for
  streams shorter than 256 bytes.
- Optimized checks record lengths. If any differ, it uses the same gather
  as Strong. The variable-length counter stream exercises this fallback.
  Otherwise it concatenates the table rows. Column j consists of bytes
  j, j + W, j + 2W and so on. Translating input i with that column selects
  record byte j, which the strided assignment places at i × W + j.

For N codes of fixed output width W, both table methods evaluate 256
records and use O(256W + NW) work for the supplied conversions. Strong
gathers N references and copies NW record bytes. Optimized inspects up
to 256 lengths, packs 256W bytes and extracts W columns. For W > 1 it
reads the input W times, creates W temporary translations of N bytes
one at a time, zero-initializes an NW-byte destination, writes NW bytes
by stride and copies NW bytes into the immutable answer. Peak space
including output is O(256W + NW). A single-byte table needs one translation.

This trades per-code Python work for extra buffer traffic. Large records,
short inputs and mixed lengths can erase the benefit. Discovery and setup
are included on every call.

## Replay

Use CPython 3.10 or newer. Run `python3 -B check.py` in this directory.
The checks compare all methods with independent encodings on both seeds,
all byte values, threshold lengths, calibration extremes and mixed widths.
`cases(seed)` provides four jobs in the order described by `label()`.
