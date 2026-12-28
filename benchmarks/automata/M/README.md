# Load strip

A logger scans 16 equally spaced load sensors from left to right. Each byte
is an offset-binary reading with baseline 128. A repair tool reports the
next sensor index and the cumulative signed first moment of the current
capture. A positive moment indicates a net bias toward the right. The unit
is a digitizer count times half a sensor spacing. Opposing loads can cancel,
and the score alone cannot locate the center of pressure.

At byte offset `i` the source state is `j = i % 16`. Reading `b` contributes
`(2*j - 15) * (b - 128)` and advances to `(j + 1) % 16`. All 256 values are
readings, including the endpoints. An unfinished sweep counts every byte
received. There are no sync markers. Losing one byte reassigns every later
sample until the gap is repaired. The empty capture gives `(0, 0)`.

## Example

Run with Python 3.10 or newer in this directory. Only the standard library
is needed.

```python
from workload import cases, special

initial, transitions, costs, edits = cases(1)["load-strip"]
strip = special(b"\x81\x7f", transitions, costs)
assert strip.value() == (2, -2)
assert strip.replace(1, 1, b"\x80") == (3, -4)
```

The baseline byte contributes zero itself. Its insertion moves the second
reading from lever arm −13 to −11. Each edit replaces the half-open byte
interval `[start, stop)` in the current capture and returns the new pair.

## Synthetic stream

The capture contains a moving contact, occasional overlapping passes,
channel bias, noise and clipping. It starts with a missing front fragment
and 33 disjoint faults. Eleven sizes from 1 to 512 bytes each occur as a
gap, a duplicate and a zero-filled outage. Repairs arrive out of order
among newly received packets. Only outstanding faults farther left affect
the current location of a repair. A final rewind and transfer restore all
5,120 sweeps. Of 71 edits, 36 append at the end. This favors appends while
also exercising large jumps between repair sites.

## Specialist

`special` assumes exactly these tables. It uses their algebra directly and
does not inspect the table arguments. Split the document at the cursor into
two stacks of blocks of at most 4,096 bytes. The top on each side touches
the cursor. Each entry holds its block and both local and cumulative
summaries in forward document order. Each packed summary needs up to
768 bits of payload plus Python object overhead.

For a string `X`, let `u[j]` be the sum of its **unsigned** bytes in local
lane `j`. Pack the 16 sums as `P(X) = Σ u[j] B^j` with `B = 2^48`. Pack up
to 16 bytes directly. Longer blocks use 16 disjoint strided sums.
Prepending `X` rotates the lanes of `Y`
forward by `len(X) % 16`, so addition after that rotation gives `P(X + Y)`.
At a split we sum only the shorter side, subtract its aligned contribution
and undo any rotation needed for the other side. Subtraction cannot borrow
across fields because the subtracted bytes are a subset in every lane.

For the full document, multiply the packed sums by each of two constants
whose digits at index `15 - j` are `j` and `15 - j` respectively. Digit 15
of each product gives the corresponding dot product. Their difference
applies the signed lever arms. Every product coefficient fits in one field
because at most `2^28` bytes occupy one lane in a `2^32` byte document,
and `120 * 255 * 2^28 < 2^43`. Complete sweeps cancel the baseline. The
first `r` lever arms sum to `r*(r - 16)`, so add `128*r*(16 - r)` for the
tail, where `r` is the length modulo 16.

An edit needs `start` bytes on the left and `old_length - stop` on the
right. At most one side is short. Move surviving blocks to fill it, trim
both sides, then append the insertion on the left. Adjacent blocks on the
same stack coalesce if they fit, bounding the block count even after many
tiny edits. Byte slices at cuts can still copy a whole block.

Construction and storage are linear in the current length. Reading the
cached pair takes constant time. For block capacity `C`, `m` inserted bytes,
`d` deleted bytes and cursor distance `h` to the replaced interval, an edit
takes amortized `O(C + m + (d + h)/C)` work under the fixed integer bounds.
Long jumps can move nearly every block. A short edit near the cursor may
still pay for boundary scans and packed arithmetic.

## Check

```sh
python3 -B check.py
```

The check walks the tables byte by byte for both generated streams and for
interleaved edits on arbitrary binary data. It checks every tail length,
extreme scores, restoration of the original readings, saved answers and
deletion back to empty.
