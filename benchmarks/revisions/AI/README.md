# Signed row totals

`cases(seed)["signed-row-totals"]` returns `(scan, merge, documents)`. Each of
64 snapshots is a row-major raster with 256 signed 8-bit samples per row.
Edits include single samples, rectangular strokes, band redraws and rotations,
row insertions and deletions, repeated snapshots and a fresh raster halfway
through. A local `Random(seed)` supplies all draws through `random()`.

## Meaning

Decode byte `b` as `b` below 128 and `b - 256` otherwise. For **any** byte
string, `scan` returns its length, signed sum and first moment. Positions
start at one and continue across row boundaries. Empty input gives
`(0, 0, 0)`. Concatenating `(n, s, w)` and `(m, t, v)` gives
`(n + m, s + t, w + v + n*t)` because each right-hand position shifts by
`n`. For example, inserting `b"\x02"` before `b"\xff\x80"` changes the
summary from `(2, -129, -257)` to `(3, -127, -384)`.

## Specialist

`special(scan, merge).apply(data)` implements this algebra directly.
It slices at 256-byte boundaries, including any partial last row. Exact
byte keys in the current and previous dictionaries identify reusable
local sums and moments. Each occurrence contributes its local moment plus
its new byte offset times its signed sum. Only the current dictionary
survives the call.

For an unseen row of length `k`, add 128 to each signed sample to get
digits `d[i]`. Place each digit in a three-byte little-endian slot. With
`M = 2**24 - 1`, the resulting integer equals `sum(d[i] * (1 + M)**i)`
for zero-based `i`. Modulo `M**2`, only the constant and linear terms
remain. Both coefficients fit below `M` since even
`255 * 256 * 257 / 2 < M`. Dividing the residue by `M` gives the
zero-based moment as quotient and digit sum as remainder. Add the
remainder to obtain the one-based moment, then subtract the biases
`128*k` from the sum and `64*k*(k+1)` from the moment.

The scan takes linear time and constant auxiliary space. Merge uses a
constant number of integer operations. With fixed row width and ordinary
dictionary costs, the specialist takes expected linear time per snapshot
including slicing and hashing, and space proportional to the distinct
rows in two adjacent snapshots. A shift by part of a row can invalidate
all subsequent hits. The packing bound depends on the row width. These
totals need not distinguish different inputs.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The check compares both seeds (1 and 2) with an independent scan, tests
splits and merge order, interleaves two engines and rechecks saved answers
after deleting the engines.
