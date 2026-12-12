# Batched counts and weighted sums

Use [Panel](bitgroups.py) when many filters share the same record columns. Its Python implementation uses arbitrary-precision integers. An optional [C++17 scan](bitgroups.cpp) runs an entire filter batch in one call through the standard library's `ctypes` module.

On the recorded arm64 run, the native scan was **7.30–15.83× faster on fresh weighted filter batches** than Python integer intersections. Packing plus one weighted batch beat Python in all four weighted examples. The four-filter, 64-record example favored Python. The measurements below include the costs that can reverse the choice.

## Try it

Run from this directory. Python 3.10 or newer suffices for the reference implementation.

~~~sh
python3 -B check.py
~~~

With a C++17 compiler on macOS or Linux, build in a temporary directory. No installation is needed.

~~~sh
out=$(mktemp -d)
if [ "$(uname -s)" = Darwin ]; then export SDKROOT="$(xcrun --show-sdk-path)"; fi
c++ -std=c++17 -O3 -Wall -Wextra -pedantic -shared -fPIC bitgroups.cpp -o "$out/bitgroups.so"
c++ -std=c++17 -O3 -Wall -Wextra -pedantic -DBITGROUPS_PORTABLE -shared -fPIC bitgroups.cpp -o "$out/portable.so"
python3 -B check.py "$out/bitgroups.so" "$out/portable.so"
python3 -B bench.py "$out/bitgroups.so" --trials 7
python3 -B bench.py "$out/portable.so" --trials 7
(cd ../.. && python3 -B -m bulk.native.demo "$out/bitgroups.so")
~~~

The second build uses portable unsigned arithmetic for population counts. A compiler may still optimize that arithmetic to available machine instructions. Both builds are single-threaded. Only load a shared library you built or trust. The Python code never searches for or builds one automatically.

## Input and output

Bit `i` in every mask describes record `i`, starting at zero. Each filter has two sequences of column indices. The record must occur in every required column and in none of the excluded columns. The empty filter selects every record. The input groups are arbitrary masks and may overlap.

Each returned tuple starts with the selected record count and weight sum. Subsequent count/sum pairs apply each group in order to the same selection. A record's weight is the sum of powers of two for the weight planes containing it. The lowest plane comes first. Omitting `weight_planes` assigns one per record. An empty plane sequence assigns zero.

~~~sh
python3 -B - "$out/bitgroups.so" <<'PY'
import sys
from bitgroups import Panel

# Four record weights are 7, 5, 2, 4.
p = Panel(4, columns=[0b1101, 0b1100],
          filters=[((0,), ()), ((0, 1), ())],
          groups=[0b0001, 0b1010, 0b0100],
          weight_planes=[0b0011, 0b0101, 0b1011])

assert p.python() == [(3, 13, 1, 7, 1, 4, 1, 2),
                      (2,  6, 0, 0, 1, 4, 1, 2)]
fast = p.native(sys.argv[1])
assert fast.run() == p.python()
changed = [((), (0,))]
assert fast.run(changed) == [(1, 5, 0, 0, 1, 5, 0, 0)]
assert fast.run(changed) == p.python(changed)
PY
~~~

Passing fresh filters leaves the default batch intact. `fast.flat()` and `fast.flat(changed)` return the same entries in a row-major `array("Q")`. [demo.py](demo.py) shows how to use `Bulk.match`, a numeric threshold and a Boolean field with missing values. It checks counts and sums against `Bulk.summarize`.

## Correctness and limits

The Python constructor checks mask bounds. A complemented posting is the XOR of its mask and the universe of exactly `n` bits. Intersecting the postings therefore selects exactly the records satisfying the conjunction. Packing into little-endian 64-bit words with a host byte swap where needed preserves every bit index. Bits beyond the last record are zero. The group masks include the universe, so an empty conjunction also respects the last word's length.

For each filter and group let `S` be the selected records, let `P[b]` be a variable weight plane and let `c` be the sum of the powers for planes set on every record. Switching the order of the sums gives

~~~text
sum(weight[i] for i in S)
    = c * count(S) + sum(2**b * count(S & P[b]) for each variable plane b).
~~~

The scan processes at most 64 words at a time. It intersects filters once per block and reuses the selection for every group. Dense scans sum contiguous population counts plane by plane. In blocks with at least two variable planes and at most one selected record per 24 words, it skips empty words and sums the same terms in word order. The two orders are exact integer identities. A single group with constant weights uses direct intersection counts. The fixed-width loops for one through five postings let a compiler vectorize the scan.

All weights are nonnegative. The binding checks that their sum over the universe is at most `2**64 - 1` before loading native code. This bounds every nonnegative term and partial sum of every group individually. An overflow raises `OverflowError`. Use `p.python()` for larger totals. The C++ entry point assumes the validated layout supplied by the Python binding.

`buffer_bytes` counts packed input arrays. For `W = ceil(n / 64)`, `C` input columns, `G` groups including the universe, `B` variable planes, `Q` filters and `T` total required and excluded indices, this is `8 * (W*(2*C + G + B) + B + Q + 1 + T)` bytes. The native output array adds `16*G*Q` bytes. The scan uses two 64-word scratch buffers. Python objects, new filter indices, loader costs and allocation overhead are additional.

## Evidence

[check.py](check.py) compared each implementation to a record-by-record oracle on **110 panels, 5,411 filters and 33,351 count/sum pairs**. It exhausts the three-row combinations of one required mask, one excluded mask, every group mask and weights in `{0, 1, 2}`. Other cases include overlap, repetitions, contradictions, changing filters, constant and sparse weights, empty inputs, 63/64/65-bit edges, a 4,097-row block boundary, exact maximum totals and overflow rejection.

[bench.py](bench.py) uses deterministic synthetic masks and two independently drawn filter batches per case. Both methods validate fresh filter indices and return Python tuples. The second batch reuses packed columns with a new set of filters. No query result is cached. Every timed method's output is checked against Python. The table uses medians of seven process-CPU trials in microseconds. Tiny and unit cases average 64 and three calls per trial respectively. The remaining cases time one call per trial. Methods rotate order. Mask generation and the common Python panel constructor are excluded.

| Case | Rows | Filters | Variable planes | Native packing | Python fresh | Native fresh | Fresh speedup | Estimated batches to recover packing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| tiny | 64 | 4 | 0 | 350 | 4.125 | 11.391 | 0.36× | never at these rates |
| unit | 4,096 | 192 | 0 | 652 | 478 | 286 | 1.67× | 4 |
| wide_unit | 32,768 | 128 | 0 | 925 | 386 | 166 | 2.33× | 5 |
| dense | 8,192 | 128 | 12 | 753 | 3,405 | 451 | 7.55× | 1 |
| sparse | 8,192 | 192 | 12 | 687 | 5,584 | 765 | 7.30× | 1 |
| tail | 32,771 | 96 | 10 | 1,161 | 7,216 | 980 | 7.36× | 1 |
| rare | 32,771 | 96 | 24 | 1,352 | 14,265 | 901 | 15.83× | 1 |

[Native results](native.tsv) and [portable arithmetic results](portable.tsv) include first packing time, default-filter timings, fresh-filter timings, packed bytes and checksums. The estimates divide median packing cost by the fresh-batch time saved and round up. The first packing observation of the first case also includes initial library loading. Compile time is excluded. The recorded system used CPython 3.15.3 and Apple Clang 21.0.0 on arm64 with other work running. Ratios depend on filter shapes, data density, compiler and hardware. The portable arithmetic build reached 6.01–14.14× on the same fresh weighted batches.
