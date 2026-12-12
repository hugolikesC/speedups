# Exact rectangular minimum and maximum filters

[Do filter speedups hold for changing frames and window shapes?](TRANSFER_SUMMARY.md) · [Measurements and reproduction](TRANSFER.md)

Find the darkest and brightest sample under each rectangular window
in one pass over a stream, or operate on a flat byte buffer. Both
results use the original sample values. The same operations are often
called rectangular erosion and dilation. They also give a local range
or envelope for a grid of measurements.

## Quick start

Python 3.9 or newer is enough. The Python methods have no third-party
dependencies. From this directory run

```sh
python3 check.py --native off
python3 bench.py --quick --native off
```

The row interface accepts integers of arbitrary precision and ordinary
ordered numeric samples, including floats. It rejects NaN. Supply a
nonempty rectangle, with each row an iterable, and positive window
dimensions in **height, width** order.

```python
from windows import extrema

grid = [[7, 2, 1], [4, 6, 8], [9, 3, 5]]
low, high = extrema(grid, 2, 2)
assert low == [[2, 1], [3, 3]]
assert high == [[7, 8], [9, 8]]
```

The output is an `Extrema` pair with `minimum` and `maximum` fields.
`iter_extrema` accepts the same arguments and yields such a pair of
rows each time an output row is available. It accepts a one-pass
iterable. Malformed input may raise an error partway through iteration.

| Border | Shape and coordinates |
|---|---|
| `valid`, the default | For an `R × C` input and an `h × w` window, the result is `(R-h+1) × (C-w+1)`. Each output coordinate identifies the upper left corner. Both dimensions must fit. |
| `edge` | The result is `R × C`. Every missing sample takes the nearest edge value. A footprint may exceed the input. |
| `constant` | The result is `R × C`. Every missing sample equals `fill`, which defaults to zero. |

For `edge` and `constant`, `anchor=(ay, ax)` specifies the zero-based
sample inside the window aligned to the current input location.
The default is `(h//2, w//2)`, including for even sizes. For example,
a 2×2 window at `(y, x)` covers rows `y-1,y` and columns `x-1,x`.
`anchor=(0, 0)` instead places the top left there. Edge replication
needs no materialized padding because duplicating an edge value does
not affect either extremum.

## Faster byte buffers

For unsigned 8-bit data in tightly packed row-major order, try
`packed_u8` first. It takes `bytes` or `bytearray` and returns a
`Planes` tuple with `rows`, `cols`, `minimum` and `maximum`. Each
plane is a flat `bytes` object. This interface supports `valid` windows.

```python
from windows import packed_u8

data = bytes([7, 2, 1, 4, 6, 8, 9, 3, 5])
planes = packed_u8(data, rows=3, cols=3, height=2, width=2)
assert planes.minimum == bytes([2, 1, 3, 3])
assert planes.maximum == bytes([7, 8, 9, 8])
assert planes.as_rows().minimum == [[2, 1], [3, 3]]
```

The optional [C99 backend](windows_u8.c) uses the same layout and
returns the same `Planes` object. It needs a C compiler for the
first build on macOS or Linux. This example compiles and loads a
temporary library, then removes it when the context closes.

```python
from native import temporary_backend

data = bytes([7, 2, 1, 4, 6, 8, 9, 3, 5])
with temporary_backend() as backend:
    planes = backend.apply(data, 3, 3, 2, 2)
    assert planes.maximum == bytes([7, 8, 9, 8])
```

For repeated use, build once with `python3 native.py windows_u8.so`
and load that local library with `NativeU8("windows_u8.so")` from
[native.py](native.py). Retain the instance across calls. The default
`method="blocks"` uses prefix and suffix scans. For large byte buffers, also try `method="doubling"`. It uses a
horizontal scan with independent comparisons before the same vertical
block scan. The two reference implementations are `method="direct"` and `method="separable"`.
All methods include both output planes. There is no dependency on
an image codec or an external test image.

## Algorithms and limits

**Row streams.** Sliding a rectangle is equivalent to finding a
horizontal minimum per row, then the vertical minimum of those row
minima. The maximum follows the same rule. Each queue in
[windows.py](windows.py) stores only candidates in monotone order.
When a smaller value arrives, a larger value at an earlier position
can never be the minimum again. Removing expired positions at the
front leaves the extremum there. Every candidate enters and leaves at
most once. Work is linear in the number of input and output pixels.
With output width `W`, the streaming version stores at most
`O(C + W min(h, R))` values, plus Python container overhead. A small
window may be cheaper with direct slice reductions.

**Packed Python.** Encode each sample `x` as two 16-bit lanes containing
`x` and `255-x`. A minimum in the second lane gives the complement of the
maximum. To compare two lanes `a` and `b` in parallel, the expression
`256 + a - b` lies in 1 through 511 and has bit 8 set exactly when
`a >= b`. This prevents borrows across lanes. The code turns each
comparison into a low-byte selection mask and takes the smaller value.
If the current span is `k` and the target is `L`, merge with a copy
shifted by `min(k, L-k)`. The spans overlap or touch. Their union
grows to `min(2*k, L)` and overlapping values leave extrema unchanged.
Horizontal merges precede vertical merges. Discarding incomplete
horizontal positions prevents wrapping into the next row from
affecting any returned pixel.

This uses `O(R C (1 + log h + log w))` bit operations on fixed-size
lanes in Python's integer implementation. Rows are tiled with
`h-1` overlapping input rows. The default `tile_pixels=65536` is
a soft size target. Each full tile produces at least `h` rows,
so tall windows or very wide inputs may require larger tiles.
Several packed temporaries coexist. For severe memory constraints
prefer the streaming interface or native code.

**C blocks.** Split each line into blocks the length of the window.
A window consists of a suffix and possibly a prefix of the next block.
Compute the suffixes backwards, then combine with growing prefixes
of the next block. Across rows, the code stores just one block of
horizontal results. It overwrites suffix row `j` only after its last
use. A window crossing the boundary needs suffix row `j+1` and the
current prefix. The next complete block becomes the new set of suffixes.
The operation count is `O(R C)`. For `h > 1` the C workspace is
exactly `2(h+1)(C-w+1)` bytes in addition to the input, outputs and
Python wrapper allocations. For window height 1 that method
allocates no workspace.

**C horizontal doubling.** For widths above three, scan successively
larger intervals by combining two adjacent or overlapping partial
results. Each pass reads only from the preceding pass and writes to
separate storage. Adjacent output pixels can be compared in parallel
by a vectorizing compiler. This uses four additional scratch rows
(`4C` bytes) and `O(R C (1 + log w))` work. For widths up to three
both native accelerators use identical specialized horizontal loops.
Any small timing difference there is noise.

## Reproduction and comparisons

```sh
python3 check.py --native required
python3 bench.py --native required --repeats 3 > my-timings.json
```

Without `--native` the tools enable C automatically on macOS/Linux
when a compiler is found. Pass `--native off` for a pure Python run.
`--quick` reduces the benchmark sizes. The inputs are synthetic
unsigned bytes from a fixed seed, with no image files involved.

[check.py](check.py) uses a separate implementation that explicitly
enumerates all requested pixels. It covers 1,738 valid rectangles
and 386 padded cases, all 1–8 row by 1–9 column shapes and every
fitting window on them, larger random rectangles, repeated values,
extreme bytes, signed and floating-point samples, boundaries, anchors,
forced tile overlap, input failures and one-pass row consumption.
The two huge padded examples use closed-form expected values.
The native run additionally checked all four C implementations.

[bench.py](bench.py) checks exact equality of both output planes
outside each timed batch. It rotates method order and keeps individual
first calls separate. Direct methods read all samples for every
window. Python slices and the separable C reference each reduce rows
and columns separately. In particular the separable C comparison uses
contiguous loops that permit vectorization. Every method starts with
the same tightly packed bytes and returns both packed output planes.
Python row splitting and output packing, native output allocation,
foreign function calls and copying the result are included.

### Sample wall times in milliseconds

The [sample run](timings.json) used CPython 3.15.3 on arm64, Apple
Clang 21 with `-O3`, and three warm batches. Input and window dimensions
are height × width. Dashes indicate methods omitted on the larger
input. Native figures exclude compilation and loading.

| Input | Window | Python direct | Python slices | Deques | Packed | C direct | C separable | C blocks | C doubling |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 120×192 | 1×1 | 7.237 | 0.010 | 0.416 | 0.00073 | 0.034 | 0.00927 | 0.00576 | 0.00542 |
| 120×192 | 3×3 | 18.664 | 20.866 | 21.126 | 1.454 | 0.297 | 0.02520 | 0.01459 | 0.01402 |
| 120×192 | 15×15 | 120.729 | 22.009 | 19.105 | 1.683 | 3.176 | 0.04416 | 0.05596 | 0.01447 |
| 120×192 | 9×49 | 140.716 | 24.200 | 15.575 | 1.858 | 0.768 | 0.04699 | 0.04328 | 0.01644 |
| 120×192 | 63×63 | 510.149 | 29.181 | 12.637 | 1.781 | 7.003 | 0.08192 | 0.03642 | 0.01229 |
| 384×640 | 3×3 | — | — | — | 10.490 | 1.588 | 0.09979 | 0.06540 | 0.06452 |
| 384×640 | 63×63 | — | — | — | 37.573 | 180.707 | 1.24544 | 0.53476 | 0.10890 |

For 63×63 windows on the larger buffer, doubling was **11.44×**
faster than the separable C reference and **4.91×** faster than
native blocks in this run. On the smaller buffer at that window
size, packed Python was **16.38×** faster than separable Python
slices and **7.09×** faster than streaming deques.

Small cases matter. For 3×3 on the smaller buffer, deques were slower
than direct Python. For 15×15 there, C blocks lost to the separable C
reference. At 1×1 packed Python reuses the input bytes without copying,
so that row measures the special case alone.

### One-off costs

The measured compiler invocation took 258.9 ms and loading the fresh
library took 223.3 ms. For the larger 63×63 case the first call after
setup took 0.110 ms with doubling and 37.043 ms with packed Python.
Building and loading a fresh library for this one call took much longer
than using Python directly. Under those setup and warm timing assumptions,
the saving over packed Python would cover both costs after about 13
calls in a single process. A prebuilt library only needs loading.
Timings and break-even points depend on hardware, system load, compiler
and input layout. The JSON includes raw CPU and wall samples.
