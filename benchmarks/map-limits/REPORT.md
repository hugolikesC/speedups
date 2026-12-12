# Limits of the stratified AdaptiveMap policy

The fixed sample can miss arbitrarily many duplicate calls. It can also
recommend caching when the unseen inputs are costly to hash. Both use stable integer keys.

## Count jobs first

Let `n = 64 + 8L` with `L > 64`. Keep the first 64 keys distinct. In each
successive block of length L, put new distinct keys in its last 64 positions.
Fill every other position with the first key. Only 576 keys exist. The
stratified probe sees no hits. The policy takes the direct tail whether the
cost gate opens or stays shut, so there are exactly n callback evaluations.
The ratio `n / 576` to full reuse is unbounded as L increases. This is a
callback count, with no claim that wall time grows by the same factor.

At `n = 577` the eight blocks cover all but **one** tail position, zero-based
index 512. A costly duplicate at positions 512 and 513 gives zero observed
hits. Swap positions 511 and 512 and one hit becomes visible. The multiset
and first 64 inputs are identical. The test computes exact integer square
roots of `2**b - 1`. With `b = 524288` for the repeated job, one extra call
mattered. The zero-hit route is forced. The one-hit route depends on timing.

Reversing the first example makes all 512 probe positions hits. The 3,584
unseen numbers are distinct 32,768-bit integers. The callback rejects wide
numbers by bit length before computing a root. In an untimed run with a
counting integer subclass, caching made 7,168 wide-key hash calls. Even a
batch of just 64 distinct 262,144-bit integers incurs 128 such hashes on
the short-batch path, while `int.bit_length` alone needs no dictionary.

## Measurements

Seven shuffled trials after one warm-up, CPython 3.13.18 on macOS arm64.
All times below are median milliseconds with ordinary integer inputs.
Cache means a fresh `functools.cache` per batch, cleared before return.
The observed strategy was consistent across these trials.

| Case | Hits if probed | Adaptive calls | Direct | Cache | Adaptive |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hidden repeats, 4,160 jobs | 0 | 4,160 | 5.626 | 1.284 | 5.881 |
| Same tail shuffled | 453 | 576 | 5.680 | 1.335 | 1.396 |
| Reverse skew | 512 | 3,648 | 1.060 | 8.283 | 15.861 |
| Wide keys, 64 jobs | — | 64 | 0.0014 | 1.018 | 2.063 |
| One omitted slot | 0 | 577 | 19.492 | 15.774 | 19.452 |
| Two positions swapped | 1 | 576 | 19.686 | 15.675 | 15.846 |

## Correctness and practical choices

I found no wrong answers within the supported contract. The pilot uses the
first representative in each class. Each subsequent answer is either a
fresh evaluation or a copy of the stored reference for that key. Stable,
nonthrowing key extraction, hashing and comparison plus interchangeable
immutable outcomes make both choices valid. The callback can fail. Equal
keys must agree about success versus failure as well as the value returned.
Keys can be inspected ahead of evaluation and more than once.

Two examples show why this matters. The default keys merge signed zeros
even though `copysign(1, x)` distinguishes them. Use `struct.pack(">d", x)`
for a bit-exact float key. Parsing the last field in `["A,1", "A,bad"]`
with a key based only on the first field returns `[1, 1]` and masks a
`ValueError`. Validate before grouping or keep all fields that affect the
outcome. Both examples violate the key contract.

Use a direct comprehension for cheap callbacks, expensive keys or strict
exception order. Choose explicit batch-local reuse for reliably repeated,
costly work given enough memory. Varying sample positions could reduce
alignment bias but cannot certify an unobserved tail.

Run `python3 -B limits.py ../../speedups/adaptive.py --trials 7`.
Use `--trials 0` for counts and correctness checks alone. The script derives
counts before timing and records the public source digest. Python 3.10,
3.13 and 3.15 passed all default and custom-key cases, 78 ordinary faults
and seven `StopIteration` checks, including an outer map of batches.