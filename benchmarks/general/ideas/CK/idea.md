# Watching one decisive row

An `any` query needs only one true row to remain true. An `all` query needs
only one false row to remain false. This gives a sufficient set of inputs
even when the original scan visited most of a table. Learn that set on the
next ordinary retry of the row. No scan of the earlier reads, separate
discovery pass, or speculative predicate replay is needed.

## Contract and use

Replace repeated `any(test(cells, i) for i in range(n))` after edits with
one persistent query. Pass `all` as the fourth argument for universal queries.

```python
from experiment import Decision

def large_total(a, i):
    return sum(a[4*i + j] for j in range(4)) >= 20

query = Decision([1, 1, 1, 1, 5, 5, 5, 5], 2, large_total, any)
assert query.apply(())                  # discovers row 1
assert query.apply([(0, 2)])            # retries row 1 and records its keys
assert query.apply([(1, 2)])            # no predicate call
assert not query.apply([(7, 0)])        # rechecks row 1, then row 0
```

* Use a fixed array of immutable integers and a fixed nonnegative row count.
  Each list or tuple of writes uses exact integer indices in `[0, len(cells))`.
  Apply every write in order, including duplicates, before one Boolean result.
  The query owns a shallow copy. All changes go through `apply`.
* A row test is a total deterministic function returning a built-in bool.
  Its only variable inputs are indexed reads from the argument with canonical
  nonnegative integer keys. Selectors and repeated reads are allowed. No
  slices, negative aliases, mutation, retained views, identity or type checks,
  changing closure data, reentry, concurrent edits, or observable side effects.
* Only the sequence of Boolean answers is observable. Row evaluation order can
  change. For a first-match query, changing rows from [false, true] to
  [true, true] moves the first index from 1 to 0 while row 1 still succeeds.
  The same shortcut would give a stale index.

## Discovery, validation and fallback

A normal short-circuit scan keeps just the decisive row number. Try it first
next time. If it still decides, the reads of that retry through an indexing
proxy can serve as a certificate. No annotation of a predicate's dependency
graph or explanation of its branches is required.

While a certificate exists, probe its set once per write until the first
intersection. Even a same-value write invalidates it. A surviving certificate
answers immediately. Determinism gives an induction on reads. The first
address and value are unchanged, so each subsequent address, value and branch
also repeats, including indirect lookups. One unchanged outcome forces the
quantifier's answer regardless of the other rows. On invalidation the row
number remains a hint. If its retry fails, scan the remaining rows once.
Without a decisive row, rescan on the next nonempty batch. Empty batches after
initial evaluation always reuse the last answer.

The prototype records at most 64 reads and installs only after 4–64 reads.
A longer retry still pays proxy dispatch on all reads and discards its partial
log. A failed recording or a certificate invalidated before a hit suppresses
recording on eight subsequent hint retries. Batches larger than eight writes
discard any certificate without probing and bypass recording. These fixed
heuristics limit wasted work and can also miss profitable cases.

## Work accounting

Each mode copies M cell references once and writes each edit once. The watch
uses one row number, flags, counters and at most 64 distinct key references
in one set. For B writes, a hit takes O(B + 1) expected work with ordinary
integer hashing and zero cell reads. A miss may test all n rows and perform
one extra row-index comparison per scanned slot to skip a failed hint. The
retry is part of that budget. Releasing a set costs O(number of stored keys
+ 1) here. No reverse index, past batches or other rows' reads are retained.
The caller must already have the writes. Diffing two complete snapshots
would add O(M) work per batch.

Against a previous-row hint, a hit saves exactly one full predicate call.
Break-even requires the combined cost of these saved calls, including their
reads, to exceed the extra write checks, membership probes, logging, set
allocation and release, and decision bookkeeping. For example the order
stream saves 155 calls containing 3,720 reads over the hint, at 171 probes,
18 logs covering 386 reads and 362 released keys. These units have different
costs. No conversion to elapsed time is assumed.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory.
The demonstration compares every answer against a fresh short-circuit scan.
The hint baseline uses the same row order as watch on misses and never logs.
Counts include discovery and invalidation. Each stream has 192 batches.

| Stream | Calls direct / hint / watch | Cell reads direct / hint / watch | Hits | Write probes | Logs / traced reads |
|---|---:|---:|---:|---:|---:|
| Phrase search | 51584 / 2209 / 2043 | 54404 / 5029 / 2373 | 166 | 170 | 5 / 50 |
| Catalog parent depth | 36864 / 2866 / 2708 | 70176 / 6624 / 4886 | 158 | 165 | 6 / 49 |
| Image brightness | 55488 / 1344 / 1177 | 887808 / 21504 / 18832 | 167 | 370 | 14 / 224 |
| Order fulfillment | 261 / 215 / 60 | 4631 / 4585 / 865 | 155 | 171 | 18 / 386 |
| Absent witness | 12288 / 12288 / 12288 | 12288 / 12288 / 12288 | 0 | 0 | 0 / 0 |
| Alternating winner | 288 / 383 / 383 | 288 / 383 / 383 | 0 | 0 | 22 / 22 |
| Hot key | 192 / 192 / 192 | 3072 / 3072 / 3072 | 0 | 22 | 22 / 352 |
| Oversized read set | 192 / 192 / 192 | 24576 / 24576 / 24576 | 0 | 0 | 22 / 2816 |

The demo also reports initial cells, rows, writes, true results, skipped
indices, set-add attempts, cumulative distinct keys per log, installations,
released keys, peak log size and keys live before teardown. Final disposal
releases those live keys. The demo meter counts callbacks and cell reads
in all modes. Traced reads are a subset of cell reads.

Most savings over direct scan in the first three streams come from trying
the previous row first. The order example isolates the benefit of watching
an already early witness. In the negative streams a full scan can be
unavoidable, retrying a stale row can add a call, and tracing can cost work
without a single hit. The tests also cover indirect rerouting, repeated
addresses, duplicate writes, zero rows, bulk writes and both capture bounds.

## Related ideas

Short-circuit evaluation, caching a previous successful candidate, dynamic
read tracking in self-adjusting computation, and write-triggered invalidation
in reactive systems are established techniques. Watched literals in Boolean
solvers also use small witnesses to avoid revisiting a whole constraint.
This experiment combines a quantifier's decisive outcome with bounded
dependency recording on an already necessary retry. No novelty claim.
