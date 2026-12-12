# Search from both ends without repeating candidates

Use this when two procedures test **the same finite set of positions**
and either can decide whether a range contains a match. Keep one untested
interval. A failed block removes a prefix or suffix from that interval,
so the two searches cannot duplicate candidate positions on a miss.

This needs random access and interchangeable, exact range tests on stable
input. It answers existence questions. A first occurrence, a particular
evaluation order or two algorithms with incompatible search spaces would
need a different contract.

**Wider test.** On 384 generated queries, the shared method beat ordinary containment on 62. Late hits produced most of the savings. The [position and file study](FOLLOWUP.md) also includes 387 real Python files and measures the worst slowdowns.

## Try it

Python 3.9+ with the standard library is sufficient. From this directory
run the following commands.

```sh
python3 check.py
python3 bench.py --repeat 3
python3 bench.py --report benchmark.json
python3 bench.py --json > local-results.json
```

```python
from covered import Plan, contains, has_inversion, intersects

assert contains(b"abc123", b"c1", Plan(1, 2))
assert has_inversion([1, 4, 3, 7])
assert intersects((3, 9, 12), {9, 17})

# A reusable policy with three out of four turns going to the right.
data = b"." * 50000 + b"!"
plan = Plan(first=512, limit=4096, weights=(1, 3))
assert plan(len(data), lambda a, b: data.find(b"!", a, b) >= 0)
```

`plan(n, left, right=None)` assigns half-open ranges `[a,b)` of
`range(n)`. Each callback accepts two integers and answers whether any
candidate there matches. Supplying only one callback reuses it on either
side. An empty input returns false and exceptions propagate. Weights
are nonnegative integers with a positive sum. A zero fixes the direction.
The block size starts at `first` and doubles after each pair of turns
up to `limit`. Set them equal for fixed-size blocks.

## Guarantees

After each failed test the remaining interval contains precisely the
unassigned candidates. Both callbacks answer the same question. A true
block therefore establishes success and exhaustion proves absence. On
a miss each candidate is assigned once. A successful callback may stop
inside its final block. No candidate can be assigned twice.

Let \(f\) and \(B\) be the initial and maximum widths. The scheduler
stores a constant number of integers. Every callback gets at most \(B\)
positions. A complete miss takes exactly the least \(K\) such that

\[
 \sum_{i=1}^K \min(B, f2^{\lfloor(i-1)/2\rfloor}) \ge n .
\]

Thus \(K\le\lceil n/f\rceil\). For left and right weights \(a,b\),
let \(p=a/(a+b)\). The credit starts at \(\lfloor(a+b)/2\rfloor\).
Adding \(a\) each turn and subtracting \(a+b\) on each left assignment
gives exactly \(\lfloor tp+1/2\rfloor\) left calls in any prefix of
\(t\) turns. Both turn counts are within half a call of their ideal.

There is also a bound on assigned positions. Let \(w_i\) be each actual
width and \(D_i\) the left turn discrepancy through turn \(i\), with
\(D_0=0\). The deviation of left assignments from \(p\sum w_i\) is

\[
 \sum_{i=1}^t w_i(D_i-D_{i-1})
 = w_tD_t+\sum_{i=1}^{t-1}(w_i-w_{i+1})D_i .
\]

Widths grow monotonically until a possibly clipped final block. Since
\(|D_i|\le 1/2\), the absolute deviation is at most
\(\max w_i-w_1/2<B\) for any nonempty prefix.

If a one-sided search with the same width schedule needs \(k\) blocks,
a side with share \(s>0\) suffices within \(\lceil k/s\rceil\) turns,
or the search ends earlier. By then it would have at least \(k\) calls.
Its \(j\)-th call receives at least the width of the \(j\)-th one-sided
call unless the remaining interval is exhausted. These are work bounds.
Python overhead, unequal callback costs and short-circuiting affect time.

## Three adapters

- `contains` assigns **token starts**, with \(m-1\) bytes of lookahead
  for an \(m\)-byte token. Bytes may be reread across boundaries, but each
  start has one owner. A block scans at most \(B+m-1\) bytes. The first
  right block uses native `rfind` to catch a suffix hit. Interior blocks
  use `find` because only presence matters. Empty tokens match.
- `has_inversion` assigns adjacent pairs of numbers. One endpoint is
  shared by neighboring blocks. A strictly decreasing pair is a hit.
- `intersects` checks a list or tuple against an existing set. Blocks
  call `isdisjoint` on slices. The last two adapters may copy up to
  \(B\) references per call. All three bypass the scheduler for tiny inputs.

## Whole-query measurements

[benchmark.json](benchmark.json) contains all samples, execution orders
and separate interval counts. On an arm64 Mac, each cell below is the
median wall time in microseconds over 21 shuffled rounds after two
warm-ups. Tiny cells average 512 complete calls per round. Others time
one call per round. The timer includes per-query function and callback
setup, scheduling, searches and a boolean check. Immutable policy settings
and generated input data are prepared once. There is no result cache.

Direct uses native `token in data`, an early-exit Python loop over
timestamps or native set disjointness. Native back is whole-log
`rfind`. Front and back are fixed one-ended blocked loops. Independent
alternates two full scans until either can answer. Flat uses shared
retirement at a fixed initial width. Shared grows the width in pairs.
Weighted uses the same growth with left and right weights of 1 and 3.

The normal log has 32,768 distinct 64-byte records. Early and late hits
are roughly 64 KiB from either end. First and last test the extreme
records. The other workloads each have 65,536 positions. Early and late
hits are roughly one thirty-second of the input from an end.

Case | Direct | Native back | Front | Back | Independent | Flat | Shared | Weighted | Direct / shared
---|---:|---:|---:|---:|---:|---:|---:|---:|---:
log-tiny | 0.291 | 0.160 | 0.305 | 0.308 | 0.303 | 0.304 | 0.306 | 0.302 | 0.95×
log-early | 35.958 | 1062.291 | 36.750 | 875.042 | 69.625 | 69.458 | 53.458 | 180.875 | 0.67×
log-late | 1011.833 | 34.459 | 1006.083 | 65.458 | 132.208 | 101.375 | 85.625 | 52.041 | 11.82×
log-none | 1064.625 | 1114.833 | 1059.167 | 1071.792 | 2112.625 | 1068.000 | 1068.000 | 1065.750 | 1.00×
log-first | 0.458 | 1105.667 | 0.833 | 1024.791 | 0.875 | 0.875 | 0.959 | 17.792 | 0.48×
log-last | 1051.750 | 0.167 | 1051.541 | 0.875 | 19.250 | 19.333 | 19.209 | 0.917 | 54.75×
order-tiny | 0.152 | — | 0.188 | 0.187 | 0.188 | 0.188 | 0.191 | 0.189 | 0.79×
order-early | 20.041 | — | 22.458 | 767.750 | 41.167 | 49.000 | 46.625 | 156.500 | 0.43×
order-late | 651.667 | — | 663.542 | 27.625 | 55.750 | 54.584 | 70.750 | 30.208 | 9.21×
order-none | 641.250 | — | 673.084 | 793.250 | 1438.958 | 762.542 | 717.625 | 756.667 | 0.89×
set-tiny | 0.092 | — | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.83×
set-early | 10.958 | — | 16.083 | 405.333 | 30.166 | 29.709 | 27.333 | 46.417 | 0.40×
set-late | 346.000 | — | 448.917 | 21.917 | 42.833 | 36.458 | 48.000 | 19.542 | 7.21×
set-none | 353.334 | — | 446.875 | 455.375 | 899.833 | 466.458 | 456.458 | 446.208 | 0.77×

On a missing log token, independent scans offered 4,128,759 starts over
25 calls. Shared retirement offered 2,097,143 starts exactly once over
13 calls. It took 1,068.000 µs versus 1,064.625 µs for native containment,
a roughly 0.3% difference on this run. An absent token can be slower on
other machines or data. The order and set misses lost about 12% and 29%
in elapsed time against direct checks.

If the likely hit direction is known, starting there can be faster.
Native reverse search took 34.459 µs on the late log versus 85.625 µs
shared. Shared beat forward containment there by 11.82×, while forward
containment won on the early hit. These are development examples on
synthetic inputs. The suffix strategy was selected after exploratory
timing. Workload shape and native substring algorithms matter.
