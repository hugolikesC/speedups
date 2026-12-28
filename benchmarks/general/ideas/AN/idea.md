# Memoization with a budget for failed comparisons

Use a small cache on **already available immutable chunks** within larger
computations. An image filter can reuse one row, a parser one record, a
planner one vector of daily rewards. The rest of the job can differ. The
goal is to avoid both repeated computation and preparing an expensive key
for every input during long stretches of unrelated work.

## Contract

Wrap one deterministic, total, side-effect-free function with
`f = ChunkMemo(fn)`. Call `f(x)` sequentially with plain Python `bytes`.
Equal byte sequences must always give interchangeable results. Keep all
other context fixed for this instance. Return immutable, shareable results
of bounded retained size V, with no observable identity or release effects.
Use direct calls for mutable results, observable callbacks, cheap lookups,
or when extracting chunks solely for reuse would already cost too much.
The wrapper does no splitting, serialization, copying or whole-key hashing.
It cannot recover costs already spent producing the inputs.

## Policy and exactness

* Lengths outside 64–1023 go straight through. For eligible inputs, after
  three consecutive probe misses skip seven eligible requests between
  probes. Any hit restores probing on every eligible request.
* A probe reads the first, middle and last bytes. Arithmetic on those
  bytes and the length picks one of eight sets and gives a tag. Each set
  holds one trial entry and one protected entry. Try identity on both.
  Otherwise consider just one matching tag, preferring the trial. Reuse
  requires full byte equality or identity. No tag alone can produce a hit.
* On a probe miss compute once and replace only the trial. On a trial hit,
  swap the entries. After any hit discard a same-tag rival so it cannot
  hide the confirmed key on a subsequent equal request. Skipped requests
  compute directly and leave entries intact. A scan can replace trials
  without flushing previously confirmed keys.
* Keep four integer debts for lengths 64–127, 128–255, 256–511 and
  512–1023. Each eligible input of length n reduces its bin's debt by n,
  floored at zero, even when skipping. While debt remains, decline distinct
  object comparison in that bin. A failed exact comparison sets the debt
  to 8n. A hit earns no credit toward future misses.

Every stored result came directly from the fixed function on its retained
key. A bypass, blocked check or collision can cost a missed opportunity.
It cannot change the answer. There is one reply per input in arrival order.

## Bounds for abrupt changes

1. Over any interval of B eligible bytes, failed comparisons cover at most
   **B/8 + 1,916 byte pairs**. Charge the full length even on a mismatch
   at byte zero. In each bin, every failure except its last requires 8n
   subsequent bytes through the next failure. These repayment intervals
   are disjoint. The last failures cost at most 127 + 255 + 511 + 1,023.
   This bound holds immediately after an arbitrarily long profitable run.
   Successful distinct hits cost up to one comparison of their own length.
2. For q consecutive eligible requests without a hit, at most
   `min(q, 3) + max(0, q-3) // 8` probes and admissions occur. There is
   never more than one real callback per request.
3. When every subsequent eligible chunk has the same contents, the first
   hit occurs by request **23** of that run, then every one hits. The
   first probe arrives by 8. A miss installs the right trial. Old debt
   clears within 16 requests because the bin maximum is less than twice
   the current length. A failed first probe adds debt cleared in eight
   further requests, also by 16. Later probes before repayment keep
   installing the right key. A probe occurs between 16 and 23 inclusive.
   Removing same-tag rivals on hits makes the resulting reuse stable.
   This guarantee applies to a constant run, not arbitrary periodic input.

## Cost and replay

Setup initializes 16 slots and four debts. At rest, at most 16 entries
retain 16,368 input bytes in total plus at most 16V result storage and
constant metadata. There can be a transient new result during replacement.
For N requests and P probes, budget N wrapper calls and length gates, one
bin and skip check per eligible call, 3P sampled byte reads, P tag and index
calculations, two slot reads per probe, and constant comparisons and control
work per probe. Admissions allocate one tuple, promotions swap references,
and replacements and drops release references. Include release cost if
results are large. No key payload bytes are copied by the cache.

Break-even requires the cost of the avoided callbacks to exceed setup,
gating, probing, comparisons, entry maintenance and release combined.
For example, the image filter reads three pixels per interior output.
On the first full stream below, 179 skipped rows avoid 136,398 pixel
reads, in exchange for 591 sampled reads, 43,264 byte pairs of equality
checks and the listed bookkeeping. These are different operations. The
counts give no wall-time guarantee, especially for cheap native callbacks.

Run `python3 -B experiment.py` and `python3 -B check.py` on Python 3.10+.
Each input batch is built once outside all methods. The demonstration
checks complete ordered results against direct calls and a 16-entry
`functools.lru_cache`. The optional counters count calls and lengths of
inputs actually evaluated. They exclude data generation, result checking
and counter operations. LRU figures report callback work only. Its internal
hash and equality costs depend on the runtime and prior byte-object use.

| Stream | Direct / memo / LRU calls | Direct / memo / LRU callback input bytes | Probes | Equal / failed pair lengths |
|---|---:|---:|---:|---:|
| Image smoothing | 288 / 109 / 103 | 73728 / 27904 / 26368 | 197 | 43264 / 0 |
| CSV separators | 288 / 109 / 103 | 62388 / 24207 / 22965 | 197 | 36111 / 0 |
| Job planning | 288 / 109 / 103 | 51840 / 19620 / 18540 | 197 | 30420 / 0 |
| Image bursts with scans | 320 / 190 / 200 | 81920 / 48640 / 51200 | 168 | 33280 / 0 |
| Late mismatches | 96 / 96 / 96 | 24576 / 24576 / 24576 | 14 | 0 / 3072 |
| Nine-key conflict | 90 / 90 / 9 | 23040 / 23040 / 2304 | 13 | 0 / 0 |

The first three streams each use 72 repeated requests, 96 unrelated,
72 returning to earlier content, then 48 on a new constant input. The
cache makes 10, 96, 2 and 1 callbacks respectively. Each stream has 169
distinct-object hits, 10 identity hits, 18 admissions, four promotions
and 11, 8 or 11 trial replacements respectively. The printed rows also
show blocked checks, drops, ending entry counts and retained key lengths.
LRU needs fewer callbacks on all three. On five alternations of 32 requests
for eight recurring rows and 32 unique rows, protected entries survive the
scans. The wrapper makes 38 admissions, 27 replacements and eight promotions.

The last two rows are deliberately unfavorable. Late mismatches add
12 unsuccessful checks and 14 admissions without saving any callback.
Nine keys mapping to one set defeat this cache while fitting in LRU.
Periodic sampling can also miss entire patterns of reuse. A function
reading just one byte can lose even on hits that require full equality.

## Background

This combines familiar memoization, set-associative caches, probationary
and protected segments as in segmented LRU, sampling after misses, and
rate limiting. The useful design choice here is charging only failed
validation by length, with separate size classes and no accumulated credit,
alongside a distinct limit on probe frequency. No novelty claim is made.
