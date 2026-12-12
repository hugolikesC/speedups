# A low-memory arithmetic–geometric mean

Given two nonnegative integers \(a,b\), compute an interval enclosing
\(\lfloor 2^p\operatorname{AGM}(a,b)\rfloor\). Each iteration replaces
the two values by their arithmetic and geometric means. For example,
\(\operatorname{AGM}(1,2)\) is about 1.45679. The two endpoints returned
here are equal or adjacent integers. Agreement certifies the exact floor.
The proof and the conditions for this guarantee are in [PROOF.md](PROOF.md).

Large products and square roots usually dominate the computation. The
low-memory path keeps the upper part of a product, uses one small square
root with two corrections and keeps enough guard bits to check the
returned floor. The nine-product formula and its temporary storage
schedule come from Team J. They replace ten smaller multiplications by
nine while leaving the integer states bit-identical. The direct GMP
method is also available and can run faster when memory permits.

## Run

Use a 64-bit POSIX system with Python 3.9+, a C11 compiler, and GMP 6.2+
development headers and library with 64-bit limbs and no nails. Compile
with assertions enabled. The Python scripts build in a temporary directory
by default. Set standard `CC`, `CPPFLAGS`, `CFLAGS`, `LDFLAGS`, and `LDLIBS`
to customize the build. The default linker flag is `-lgmp`.

```sh
python3 check.py --quick
python3 check.py
python3 bench.py --quick
python3 bench.py --json > local-results.json
python3 bench.py --report local-results.json
```

All tests and timings use deterministic, generated inputs. To avoid
compiling on repeated calls, build once and pass `--engine ./mean-engine`
to any script, or use the Python API.

```python
from tempfile import TemporaryDirectory
from mean import build, integer_interval

with TemporaryDirectory() as tmp:
    engine = build(tmp)
    lo, hi = integer_interval(1, 2, fractional_bits=32, engine=engine)
    if lo == hi:
        print(lo, lo / 2**32)
    else:
        print("Possible floors", lo, hi)
```

The API normalizes both integer inputs exactly before iteration. It
handles zero and equal inputs directly. It uses Python integers for the
input and output, so its memory consumption also depends on their size.
The file interface below streams operand generation, hashing and result
extraction in bounded chunks.

## Resume a large computation

```sh
python3 mean.py demo --bits 24576 --shift 65539 --seed 3 --through 8
python3 mean.py demo --bits 24576 --shift 65539 --seed 3 --resume --mode 10
```

The first command creates a fresh directory and advances at most eight
rounds. The second resumes with the equivalent ten-product formula.
`--through` is an absolute round number and `--every` sets the number of
rounds per checkpoint, default eight. Repeating a completed request with
`--resume` regenerates the exported estimate without more arithmetic.
Each segment launches a native process. Increase the interval to reduce
launches, hashing and file writes.

Use `--input pair.bin` in place of `--seed` to supply two consecutive
unsigned little-endian integers, each exactly \(N/8\) bytes wide with
its top bit set. Let these be \(u,v\) and let \(e\) be `--shift`.
The real inputs are \(u/2^N\) and \(v/2^{N+e}\). Width \(N\) is
`--bits`, a multiple of 256 from 2,048 through \(2^{30}\). The exponent
can be any integer from zero through \(2^{30}\), including values much
larger than the array width. The exponent halves on every update.
When its new value is one, the second mantissa is halved and the saved
exponent becomes zero in the same transaction.

On convergence, `estimate.bin` is a little-endian unsigned integer
\(E\) on the \(N-256\) fractional-bit grid. The JSON
`result.floor_deltas` gives offsets \([l,h]\). The true floor at that
precision belongs to \([E+l,E+h]\). Read `floor_certified` before using
a single value. A floor boundary closer than the proved error can
produce two choices. Extra precision is an option when this happens,
provided the input can also be supplied on the larger grid.

| Method | Product and root | Resume family |
| --- | --- | --- |
| `9` | Nine quarter-width products, split root | Split |
| `10` | Ten quarter-width products, split root | Split |
| `verify` | Compares both products and checks every update against exact GMP arithmetic | Split |
| `full` | Full product and integer square root with GMP | Full |

The full and split paths can differ in their low bits. Resume within
one family. The original input must stay unchanged and available.
The controller compares its SHA-256 and verifies the width, initial
exponent, arithmetic family, saved state digest and the exponent
implied by the completed round count.

The job directory should be on a local filesystem supporting advisory
locks, atomic replacement and directory sync. Each transaction writes
and syncs a separate file, replaces the inactive slot, and then atomically
replaces a checksummed manifest. An interruption after a committed
checkpoint can leave an unused slot or a `.pending-*` file. They are
ignored on recovery. A broken active checkpoint fails validation.
Supply a fresh work directory to restart from the input in that case.
Use only trusted inputs and local job directories. The digests detect
accidental changes and provide no authentication.

`--limit` caps live bytes requested by the numeric arrays and GMP heap
hooks in one native process, including overlapping reallocations. It
defaults to 100,663,296. The operating system, stack, C runtime and Python
controller need additional space. The child reports its own peak resident
bytes separately on Linux and macOS. A budget failure leaves the last
committed state available, including the initial state. Increase the
limit and use `--resume`. The supported bit-width range is an arithmetic
contract. Available memory, GMP build limits, file size limits and disk
space may constrain large jobs.

## Checks and timings

`check.py` compares the split kernels against each other, checks direct
integer iterates against Python's `isqrt`, and encloses the true mean by
a separate pair of directed iterations with 64 extra bits. It exercises
the convergence threshold, odd shifts, exponents crossing limb and
width boundaries, a maximum shift of \(2^{30}\), SHA-256 validation,
truncated writes, failed allocations and mixed-kernel restarts. The
integer interface is also checked using high-precision decimal arithmetic.
The full validation grids reach 393,216 bits.

`bench.py` cycles through all six method orders. Each trial uses the same
pair for all three methods and verifies the two split hashes and overlap
with the full interval. The CPU timer covers native iterations, including
allocation and the convergence test. Product CPU covers the multiplication
block and any odd-bit shift. Separate wall time includes subprocess startup,
file I/O and metadata validation. Input generation, digest comparisons,
checkpoint commits and compilation are outside these timers. Build wall
time is reported separately. The JSON includes individual samples, medians
and paired ratios. A ratio greater than one favors method 9. Allocation
figures in the table are tracked bytes, with resident memory in the JSON.

### One measured run

These are medians from [benchmark.json](benchmark.json), measured on an
arm64 Mac with GMP 6.3.0, 18 synthetic pairs per width and shift 1,048,579.
The machine was shared. Timing noise is particularly visible at small
sizes. Ratios are the medians of paired ratios, so dividing the displayed
medians can give a different value.

Bits | CPU 9 (ms) | CPU 10 (ms) | CPU full (ms) | Product 10/9 | CPU 10/9 | CPU full/9 | Peak bytes 9 | Peak bytes full
---:|---:|---:|---:|---:|---:|---:|---:|---:
12,288 | 0.886 | 0.929 | 0.872 | 1.072× | 1.033× | 0.958× | 5,800 | 9,224
49,152 | 7.904 | 8.085 | 6.956 | 1.110× | 1.043× | 0.858× | 23,080 | 36,872
196,608 | 78.373 | 77.718 | 64.381 | 1.044× | 0.992× | 0.851× | 92,200 | 242,384
786,432 | 441.665 | 467.675 | 311.800 | 1.095× | 1.037× | 0.709× | 462,048 | 1,011,512

The nine-product block took less CPU time than the ten-product block in
58 of 72 paired trials. Whole-iteration gains were smaller and reversed
at one width. Direct GMP used less median CPU time than the split methods
at every width here. At 786,432 bits, the nine-product path used about
54% fewer tracked bytes than the direct path. This tradeoff matters when
the full method exceeds the available allocation budget. Rerun on the
target machine because GMP thresholds and processor speeds vary.
