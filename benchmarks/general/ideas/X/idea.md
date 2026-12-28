# Reuse the cells a computation actually read

A program may produce several outputs from the same expensive intermediate.
It can also reuse that intermediate across rows and batches even when every
full row is distinct and slot numbers are reassigned. Record the short path
of cell reads that determined an answer. Validate that path on demand.

## Contract and proof

Bind one `Reuse(kernel, Counts())` to one fixed, deterministic function.
The function receives only `read(index)`. Each call uses one immutable row
of a common schema. All legal cells are safe to read in any order. Indices,
values and results are plain bounded integers (32-bit words suffice here).
All variable dependencies, including configuration, must go through reads.
Use a fresh cache when changing the function or fixed environment. Calls
are sequential. Effects, changing globals and observing object identity
invalidate this contract.

A stored path contains every read in order, including repeats. On a hit,
the first read returns the original value. By induction the same state
chooses the same next index, receives the same value and ultimately
returns the same answer. The proof includes paths with no reads. A fifth
read prevents admission, so a partial path can never authorize a hit.
The function can depend on a transient ID if it reads that cell.

`emit` receives ordered pairs of a row and its requested ports. It skips
empty requests, evaluates once per active row and runs the final calculation
separately for every port in order, including duplicates. The example
returns (current slot, port, answer + (port + 1) × current serial). Only the
intermediate is shared. The same split works for a sampled shape used by
multiple raster channels, a paragraph line count used for layout and scroll
extent, or lost demand used in an inventory report and alert.

## Bounded policy

* Search four protected entries then two trial entries, newest first in
  each list. Compare cells exactly and stop on the first mismatch.
* A miss records up to five index/value pairs. Admit a complete short path
  to trial. When full, replace the newer trial unless this is the sixth
  or twelfth consecutive miss. Then replace the older one. This lets one
  trial survive a three-key cycle while the other accepts new arrivals.
* A trial hit moves that entry to the protected list, evicting the oldest
  protected entry if full. A protected hit leaves it in place. A one-off
  scan of distinct new paths cannot evict protected work. Only separate
  active rows can cause promotion, regardless of the number of ports.
* A hit resets the miss streak. After twelve consecutive misses bypass
  search and recording for 36 active rows, then retry with the same tables.
  This can miss the start of a new hot phase. Known cheap kernels can use
  fused direct evaluation throughout.

With N rows, A active rows and F outputs, all methods do N demand tests,
F final calculations, two final field reads per output and F output writes.
The guarded method makes A decisions, at most 6A candidate probes and at
most four cell comparisons per probe. A recorded miss appends up to five
pairs. List edits move at most three references per removal. Six entries
hold at most 24 pairs and six results, plus one pending path and answer.
There is no row-ID index, retained row or dependency graph. Input, output,
kernel workspace and diagnostic counters are separate. Counters can be
reset between reports without changing the policy.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The driver builds one shared nine-cell input list per batch for replay,
compares every ordered output to direct evaluation, and counts operations.
The reusable method can consume rows as a stream. Each nonempty case has
16 batches of 2,048 rows, 256 active rows out of 32,768 and 512 outputs.
Serial numbers are unique. The same 16 active IDs rotate among new rows.
A selector chooses which of two triples to read. The unused triple changes.

The mixed sequence has nine active rows drawn from four recurring settings
then seven new settings per batch. The following counts apply separately
to each of the three kernels. They share the same access pattern. Each
call visits exactly 64 grid samples, words or demand days. The cheap and
wide controls have only field work, excluded from the inner-visit column.

| Method | Calls | Inner visits | Kernel reads | Probes | Cell checks | Pairs logged | List edits | Shifts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Per output | 512 | 32768 | 2048 | 0 | 0 | 0 | 0 | 0 |
| Fused direct | 256 | 16384 | 1024 | 0 | 0 | 0 | 0 | 0 |
| Six-entry trace LRU | 176 | 11264 | 704 | 1163 | 1902 | 704 | 378 | 898 |
| Guarded, reset each batch | 176 | 11264 | 704 | 944 | 1547 | 704 | 384 | 16 |
| Guarded, persistent | 116 | 7424 | 464 | 1025 | 1830 | 464 | 234 | 16 |

LRU uses the same validation and recording with immediate admission. Reset
builds 16 caches. Persistent methods build one. List edits count append
and pop operations, shifts count displaced references. Validation reads
are counted separately from kernel reads. Persistent guarded reuse hit
140 of 256 requests with four promotions and 110 evictions. Keeping the
cache across batches saved 60 calls relative to reset.

Against fused direct, the 140 avoided calls must cost more than cache
setup, 256 policy decisions, the probes, checks, recording, list work
and any extra dispatch and cleanup. The table gives distinct units for
these costs. They cannot simply be added as elapsed time. Dense demand
discovery alone still visits all 32,768 rows.

## Where it loses

* Four recurring paths need 4 calls out of 256. For a one-read kernel even
  254 hits leave 382 validation reads plus two kernel reads versus 256
  reads fused. Bypass this cache for such work.
* With only the last cell changing, all 256 calls run. The guard skips
  184 lookups, still doing 564 checks and logging 288 pairs. Nine-read
  paths also get no hits and log 360 pairs before rejection or bypass.
* Cycling through five keys twice each forces 128 calls versus 5 for LRU.
  Promotion continually evicts the next needed protected entry. A
  three-key cycle needs 4 calls versus 3 for LRU.
* Omitting a dependency can give a wrong answer. For example, reusing a
  wrapped line count after a hidden font change violates the proof.

This combines familiar memoization, dynamic dependency tracking, common
subexpression elimination and the probation/protection idea in segmented
caches such as 2Q. The small admission rule and cutoffs are heuristics.
No claim of novelty or elapsed-time improvement is implied.
