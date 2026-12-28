# Sharing work across a short queue of changing ranges

Four invoice totals need 16,384 line evaluations if each starts over. A plan
built from the four requests gets all four totals in 4,099 evaluations.
It pays for eight segment scans, 21 joins and some bookkeeping. An invoice
specialist that maintains a running total comes close at 4,102 evaluations
and may be simpler. The same planner works on ordered reductions such as
outage lengths and trail climbs, where subtracting old answers is insufficient.

These are deterministic work counts. Elapsed performance is unmeasured.

## Try it

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+
and the standard library. The first script compares the complete answers and
live lists after each request. The second checks ordered concatenation, source
coverage, planning decisions, early exits, independent consumers and cancellation.

```python
from operator import add
from experiment import coalesce

data = list(range(512))
jobs = [(0, 0, (), 0, 512), (120, 121, (99, 100), 0, 513)]

def subtotal(rows, lo, hi):
    return sum(rows[i] for i in range(lo, hi))

answers = coalesce(data, jobs, subtotal, add, 0)
assert next(answers) == 130816 and len(data) == 512
assert next(answers) == 130895 and len(data) == 513
```

## Contract

Supply a mutable list of immutable items and a fixed list or tuple of queued
requests. Each `(a, b, patch, lo, hi)` replaces the half-open slice `[a,b)`
with a separate immutable sequence, then reads `[lo,hi)` in the new list.
All indices are valid and nonnegative. The returned iterator applies exactly
one request per reply. A consumer may inspect the current list, retain answers
or stop early. Nobody else may mutate the data, queue or patches meanwhile.
If future commands depend on an answer, end the queue at that answer.

For every nonempty slice, `scan(data, lo, hi)` must return an immutable value
depending only on its ordered contents. For any two nonempty adjacent slices,
`join(left, right)` must give exactly the same value and type as scanning them
together. Order matters. The caller supplies the answer for an empty slice
separately. The callbacks must be pure and total. Object identity and callback
traces are outside the contract. Absolute-index formulas, side effects and
ordinary floating-point sums can violate it. For example, regrouping
`[1e16, -1e16, 1.0]` can lose the last unit.

## How it works

Planning reads only lengths and offsets. There is no warmup or persistent
index. For a pair, take the second splice and intersect the first read with
the second on either side of the edit. Surviving items before `a` keep their
indices. Items from `b` onward shift by `len(patch) - (b - a)`. Translate
the right intersection back by that amount. Fill the gaps in each read.
There are at most two shared pieces and six pieces altogether.

For three to eight requests keep one ordered list of lengths and bit masks.
A positive length is live. Splitting an entry copies its earlier demand bits
to both halves. Negate removed lengths, insert a fresh positive length with
no earlier bits, then cut at both read boundaries and mark all live pieces
in that range with this request's bit. Ignore retired lengths when locating
a current offset.

The live entries always spell the current sequence. Filtering by any earlier
bit still spells exactly that earlier read, since splitting preserves order,
retiring never erases a demand and new pieces have no earlier bits. Drop
unrequested entries and combine adjacent entries with equal masks. These are
contiguous in every read using them. Replay mutations in order. For each
request walk its selected lengths starting at `lo`, scanning on first use,
caching only if a later request needs the piece, and joining left to right.
A cache slot belongs to a specific piece, even when two lengths and masks
match. Cached values survive moves because scanning is position independent.

## Costs and admission

Let Q be the number of requests, E the number of nonempty reads and S the
sum of their lengths. Let P be the piece count, H the sum of mask bit counts
and U the sum of piece lengths. Each original or inserted occurrence has its
own identity. Two equal items at different positions still count separately.

* For an accepted, fully consumed plan without early exits, full scans have
  input volume U, exactly the union of demanded occurrences. There are P
  scans, H minus E joins and H minus P cache hits. The direct method has E
  scans of total length S.
  With independent arbitrary integers and no existing summaries, computing
  all sums must inspect every demanded occurrence. Otherwise changing an
  uninspected value can change an answer. This lower bound concerns that
  input model only.
* Each request adds at most four cuts and one inserted entry. At most
  `1 + 5*Q` entries exist. Planning and mask tests cost O(Q²) for these small
  masks. Extra space is O(Q) records plus up to P retained summaries.
  Both methods still apply every splice. Moving a long list tail can dominate.
* A singleton, an empty queue, over eight requests or `grain=None` goes
  straight to direct processing. Otherwise track a right boundary for all
  earlier reads through the splices. Only the part of a new read below
  that boundary could reuse earlier work. Sum these upper bounds, capped
  by S minus the longest read. Skip even the partition if this cannot pass
  the thresholds using Q as the minimum budget multiplier.
* The exact gate requires `8*(S-U) > S` and `S-U >= grain*max(Q,H)`.
  The default grain of 32 is a policy in item units, with no calibration.
  Declining on the ratio alone costs at most 8/7 of U for full reads.
  The absolute floor and queue cap can decline larger relative savings.
  A win needs the work saved on S minus U items to exceed planning, cache
  traffic, extra scan starts and ordered joins. Expensive summaries or
  cheap native scans shift that balance.

## Evidence from the executable examples

| Synthetic application | Replies | Direct visits | Shared visits | Scans | Joins | Mask tests | Cache stores / hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Invoice edits with per-line rounding | 4 | 16,384 | 4,099 | 4 to 8 | 21 | 32 | 7 / 17 |
| Outage runs in changing windows | 5 | 13,642 | 4,100 | 5 to 13 | 28 | 65 | 9 / 20 |
| Climb after a route detour | 2 | 7,190 | 4,099 | 2 to 6 | 6 | 12 | 2 / 2 |

The invoice control subtracts removed lines and adds new ones. It requires
full-list totals. Outage summaries carry length, initial run, final run and
maximum run so a join can bridge the cut. Trail summaries keep the endpoints
and climb, including the new edge between joined pieces.

In the output, `visits` counts actual indexed items against the total
requested length. `tests` counts mask probes and `checks` counts calls to
the optional stopping predicate. `cache` gives slots, stores and hits.
`plan` gives header visits, scratch entries, scratch probes, rewrites,
entries shifted by insertions and candidate pieces checked by the gate.
A pair uses two interval intersections instead of scratch entries. The
invoice and outage planners make 59 and 100 scratch probes respectively.
`edits` gives splices, items removed, items added and surviving tail positions
shifted. For the invoice both implementations shift 7,124 positions. These
counts describe logical work and exclude interpreter internals and the
harness's input generation, instrumentation and equality checks.

## When to decline

Four disjoint forward windows and three wholesale overwrites bypass partitioning.
Reversing the disjoint windows costs 18 scratch probes before the planner
declines. Two overlapping existence checks with no hits read 6,144 of 10,176
items. Put a hit at the start of each window and direct reads only two items.
Blind splitting now reads **2,050** because a trailing segment gets scanned
needlessly. For Boolean OR, `done=bool` reduces this to two visits plus the
planning cost. A true stopping predicate must guarantee that all continuations
leave the current answer unchanged. Earlier consumers can skip a shared piece,
so the cache uses an explicit missing marker. Use `grain=None` to avoid
planning entirely when short circuits are likely.

## Related techniques

Database systems can share scans among queued queries. Text editors use
piece tables to represent shifting ranges. Segment trees reuse associative
summaries, while incremental view maintenance can update additive totals by
subtracting deletions and adding insertions. Here the queue supplies the
few boundaries worth keeping. The plan and cached pieces last for one
iterator. No novelty or universal speed claim is intended.
