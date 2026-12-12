# Fast repeated register updates

Use this module to advance a simulation with integer counters and an
accumulated cost. It computes exact residues modulo a power of two.
Three optimizations cover different workloads.

* **Batch** a fixed sequence so one call crosses the Python/C++ boundary.
* **Prepare** a repeating update once, then evaluate it at many different counts.
* **Compose in order** when a phase accumulator selects an update from a few intervals.

## Run from the labs directory

```sh
cd labs
python3 -B clock/examples.py
python3 -B clock/check.py
python3 -B clock/bench.py --quick --python-only
python3 -B clock/check.py --native
python3 -B clock/bench.py --bits 64 256 --rounds 5 --json
```

Python 3.9+ and the standard library suffice for the first three commands.
The optional native backend requires little-endian POSIX and a C++17
compiler supporting unsigned 128-bit multiplication. Set `CXX` to choose
a compiler. It builds [native.cpp](native.cpp) in a temporary directory
for the requested width, from 1 to 4,096 bits. Reuse that engine to
amortize compilation. All workloads run offline.

## A compact duration example

```python
from math import comb
from clock import PythonClock, block

clock = PythonClock(128)
step = clock.compile(block(length={"": 1}, moment_length={"": 1},
                           time_moment={"": 1}, time_length={"": 2},
                           time={"": 3}))
plan = clock.plan(step)
initial = (0,) * 7
k = 2**4096 + 17
result = plan.apply(initial, k)
assert result[-1] == (comb(k, 3) + 2 * comb(k, 2) + 3 * k) % (1 << 128)

walk = clock.batch([step, step, step])
assert walk(initial) == plan.apply(initial, 3)
```

The same code works with `NativeClock`. Construct and use compiled blocks
with one engine. To transfer a block, pass `engine.coefficients(step)`
to the other engine's `compile`. Values already reduced at a smaller
width have lost their high bits.

The seven registers are `A, B, V, N, L, M, T`. All expressions use the
old state. The argument `shift=(e,f,h,d)` defaults to `(1,0,0,0)`.

```text
A' = e*A + f*B                 B' = f*A + (e+f)*B
V' = V + h                     N' = N + d
L' = L + length
M' = M + moment_length*L + moment
T' = T + time_moment*M + time_length*L + time
```

Coefficients are mappings from a monomial to an integer. For example,
`{"": 3, "AB": 2}` means \(3+2AB\). The functions `length`,
`moment_length` and `time_moment` allow degree one in A, B and V.
The functions `moment` and `time_length` allow degree two. The `time`
term allows degree three plus N, AN, BN and NV. Missing terms are zero.

`clock.compose(first, second)` applies the earlier update first.
`clock.power(step, k)` uses binary powering. A prepared plan uses
a radix table and finite differences. The weighted monomials of
degree at most three, with M of weight two and T of weight three,
form a 63-dimensional linear representation. When either e or f is
odd, the first or third power of the action is triangular with unit
diagonal modulo two. Its 64th power is the identity modulo two.
Each further squaring gains a bit, allowing exact truncation of the
binomial expansion in [kernel.py](kernel.py). For even e and f the
plan falls back to binary powering.

## Phase-driven schedules

[rotation.py](rotation.py) is also usable on its own. It accepts any
pure associative operation with an identity and hashable results.
Each query gives a starting coordinate and a nonnegative length.
Every point takes the label at its greatest lower cut.

```python
from clock import ordered_products

words = ordered_products(11, 4, [0, 5, 8], ["A", "B", "C"], [(0, 7)],
                         combine=str.__add__, identity="")
assert words == ["AACABCA"]
```

For long sequences choose bounded-size labels such as modular affine
maps or clock actions. The algorithm groups the entries between wraps,
clips the two end blocks and descends by Euclidean division. This
preserves order and requires no inverses. Large output strings still
take space proportional to their length.

## Reading the benchmark

One local five-round run gave the following median wall times in
milliseconds. Each backend used the same deterministic input and
returned exactly the same outputs. The benchmark warms each workload
before timing and reports setup, packing and plan construction separately.

| Workload | Python 64 bits | C++ 64 bits | Python 256 bits | C++ 256 bits |
|---|---:|---:|---:|---:|
| Compose 255 dense blocks | 28.626 | 0.240 | 43.511 | 0.666 |
| Apply 1,024 updates one by one | 8.073 | 3.482 | 15.561 | 4.698 |
| Apply those updates as a batch | 10.092 | 0.024 | 15.956 | 0.725 |
| Four 256-bit counts by binary powering | 102.802 | 1.557 | 232.592 | 3.996 |
| The same counts with a prepared plan | 0.449 | 0.183 | 1.346 | 0.460 |

Native setup took 392 and 541 ms respectively. At 64 bits, packing the
1,024 actions took 0.195 ms and preparing the native plan took 0.154 ms.
For a short, one-off workload compilation can dominate. Actual timings
depend on the machine and compiler. The separate rotation measurement
compares a direct loop with ordered composition on the same affine maps.
[check.py](check.py) also compares register updates with a direct scalar
interpreter, exercises partial machine words and checks the compact
[fixtures](fixtures.json).
