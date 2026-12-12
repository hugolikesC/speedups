# Fast integer iterations and packed binary traces

When an integer gains bits at every iteration, repeatedly shifting or
multiplying the full state gets expensive. [lowbits.py](lowbits.py)
splits a long calculation into blocks of low digits, then combines
their exact endpoints with large integer multiplications.

The default table has 256 entries. In the [recorded run](timings.json)
it reduced 131,072 applications of `(5*x + 3) >> 2` from 398.3 ms to
12.9 ms in one CPython process. This is a **30.8×** speedup on that
input. Results vary with the map, input length and machine.

The modules use only the Python standard library, with Python 3.9
or later. From this directory run

```sh
python3 check.py
python3 bench.py --quick
python3 bench.py --repeats 3 > my-timings.json
python3 orbit.py 155 32 --full
```

## Choose an interface

| Need | Call |
|---|---|
| Only a final integer | `DigitMap.advance(seed, steps)` |
| Final integer plus every discarded digit | `DigitMap.run(seed, steps)` |
| Weighted prefix extrema and runs of existing binary data | `packed.scan(data, length, zero=2, one=-1)` |
| State, parity trace, counts and extrema for `x += x >> 1` | `orbit.simulate(seed, steps)` |
| Individual constant-parity runs of that recurrence | `orbit.valuation_runs(seed, steps)` |

### Block jumps with signed inputs

A supported map has a fixed digit width `b` of 1, 2, 4 or 8 bits.
Set `D = 2**b`. Its rule is

```python
q, digit = divmod(x, D)
x = multiplier * q + tails[digit]
```

The multiplier must be identical for every digit. The seed,
multiplier and tails may all be signed integers. Division rounds
toward negative infinity. The affine constructor handles integer
rescaling with a power-of-two denominator, including an offset for
rounding. The general constructor also supports nonlinear corrections
selected by the discarded digit.

```python
from lowbits import DigitMap

scale = DigitMap.affine(multiplier=5, shift=2, offset=3)
assert scale.advance(17, 6) == 69
out = scale.run(17, 6)
assert out.endpoint == 69
assert list(out) == [1, 2, 0, 3, 0, 3]
assert out.data.hex() == "c90c"
assert out[-1] == 3

custom = DigitMap(bits=2, multiplier=7, tails=(3, 1, 5, 2))
assert custom.advance(-9, 6) == -298
```

The first digit occupies the low `b` bits of byte zero. Unused high
bits of the final byte are zero. `advance` skips allocation of the
digit stream. `run` uses one packed byte per `8 // b` iterations.
Reuse the map instance to reuse its tables.

### Binary scores, runs and extrema

[packed.py](packed.py) accepts bytes or a bytearray. Its input order
is least-significant bit first within every byte. The optional bit
count lets a caller ignore padding or trailing bytes. Both weights
may be any integers. The empty prefix is included, and ties choose
the earliest position.

```python
from packed import scan

r = scan(bytes([0b10110010]), 7, zero=-3, one=5)
assert (r.ones, r.zeros, r.runs, r.score) == (3, 4, 5, 3)
assert (r.minimum, r.minimum_after) == (-4, 4)
assert (r.maximum, r.maximum_after) == (6, 6)
```

Summaries can be concatenated with `left.then(right)` without retaining
the source bits. The weights must agree. This is useful for chunked
telemetry, binary masks or event streams. The scan uses a 256-row
prefix table for each pair of weights, retaining at most eight tables.
A population count of the XOR of adjacent bits counts transitions
after removing the artificial final comparison against zero.

### Special case with valuation runs

[orbit.py](orbit.py) specializes the map to `H(x) = (3*x) // 2` on
nonnegative integers. The trace records parity **before** each step.
Each even value adds 2 to the score and each odd value subtracts 1.

```python
from orbit import simulate, valuation_runs

r = simulate(155, 32)
assert (r.even, r.odd, r.runs, r.score) == (10, 22, 15, -2)
assert r.endpoint == 0x3f93a42
assert r.parity == 0xf69ef7d1
a = simulate(155, 11)
assert a.then(simulate(a.endpoint, 21)) == r
assert sum(run.length for run in valuation_runs(155, 32)) == 32
```

Pass `engine="block"` for the default, `engine="runs"` for valuation
jumps or `engine="literal"` for a direct stepping baseline. The run
iterator is useful when the input has long strings of equal parity.
For a current bit `e = x & 1`, the identity
`H(x) - e = 3*(x - e)/2` holds. Each step removes one factor of 2
from the centered state until the parity changes. With
`k = min(remaining, v2(x - e))`, the exact next state is
`(x >> k) * 3**k + e`. Values 0 and 1 stay fixed. The last run is
clipped to the requested budget.

The CLI prints counts, extrema, a packed-trace checksum and compact
endpoint information. `--full` includes the seed, trace and endpoint
as exact hexadecimal integers. Combine the packed data with the
round count to preserve trailing zero bits.

## Why block splitting works

Write \(F\) for the digit map, \(m\) for its multiplier. For every
integer \(q\) and \(0\le r<D^k\),
\[
             F^k(D^k q+r)=m^k q+F^k(r).
\]
Both inputs emit the same first \(k\) digits. Indeed, after \(i\)
steps their difference is \(m^i D^{k-i}q\). For \(i<k\) this is
divisible by \(D\), so both use the same tail and the next difference
is obtained by dividing by \(D\) and multiplying by \(m\).

Apply the identity before each recursive half. Only its low digits
enter the recursion. Lift the result once for the high part. Below
`leaf` input bits, use a sequence of 8- or 16-bit table jumps.
The final incomplete chunk uses a short direct calculation. The code
also recognizes fixed single-digit states. Masks and multiplier powers
are shared within one request and released afterwards.

For fixed map parameters and an initial state of at most \(O(n)\)
bits, a request of \(n\) iterations costs at most
\(O(M(n)\log(n+1))\) bit operations under the usual assumption
that multiplication cost \(M(n)/n\) is nondecreasing. Stepping
literally on a steadily growing state visits \(\Theta(n^2)\) bits.
A much wider initial state adds a multiplication for its high part.
The working storage is linear in the state and trace sizes for fixed
parameters, plus the selected lookup table. A small, bounded or
rapidly contracting state can make direct stepping faster.

## Measurements and limits

[bench.py](bench.py) runs in one process, with a fixed synthetic
seed, deterministic packed data and a deliberately constructed
two-run input. The [sample](timings.json) is CPython 3.15.3 on
arm64. These are median wall times per call from three warm
batches. Each row compares identical requested outputs.

| Work | Steps or bits | Direct | Accelerated | Wall speedup |
|---|---:|---:|---:|---:|
| Affine offset, endpoint | 131,072 | 398.319 ms | 12.937 ms | 30.79× |
| Arbitrary tail table, endpoint | 65,536 | 207.870 ms | 7.716 ms | 26.94× |
| `x += x >> 1`, endpoint | 131,072 | 312.984 ms | 9.897 ms | 31.63× |
| Weighted binary scan | 131,072 | 14.884 ms | 1.824 ms | 8.16× |
| Full mixed trace | 4,096 | 0.943 ms | 0.174 ms | 5.41× |
| Full mixed trace | 65,536 | 102.265 ms | 5.445 ms | 18.78× |
| Full mixed trace | 131,072 | 439.183 ms | 14.820 ms | 29.63× |
| Full two-run trace, valuation engine | 65,536 | 436.863 ms | 4.661 ms | 93.73× |

The table uses the 8-bit jump engine except for the last row and
the weighted scan. The 8-bit table cost 0.22–0.36 ms per map in
this run. Building the optional 16-bit table from it cost another
22–26 ms. Use `width=16` after measuring repeated calls on your
workload. For short, one-off calls the smaller table is a better
starting point. For mixed 4,096-step traces the valuation engine
took 1.544 ms, slower than direct stepping. Long equal-parity runs
are the intended use of that engine. Timings include no file I/O.
The JSON records setup, per-call CPU and wall samples, batch sizes
and both table widths. The harness rotates the order of the methods
and checks exact equality outside each timed batch.

[check.py](check.py) compares all 65,792 rows of the two parity tables
to a direct arithmetic loop. It also checks 1,176 low-digit map cases,
3,306 weighted binary examples and 940 full orbit examples. The
tests cover signed arithmetic, fixed states, clipping at byte and
machine-word boundaries, long runs, nonzero padding, invalid input,
and concatenation of independently computed intervals.
