# First-match repair under repeated displacement

**Verdict — a useful niche optimization.** The one-hit method is exact under
its contract and can eliminate most predicate evaluations on local edits.
Repeatedly damaging the earliest hit can erase the entire saving. A second
piece of evidence repairs one important case while keeping constant storage.

## Transfer to route editing

Return the first four-stop window `a,b,c,d` where exchanging `b,c` shortens
a route with Manhattan distance. Test `ab + cd > ac + bd` because the
middle edge keeps its length. A tie is unprofitable. Each evaluation makes
four distance calls. The response is the window start or −1 after each edit.
This transfers to other fixed-width, position-independent tests when splice
bounds are supplied. A change to the cost model requires invalidation.

The direct scan and three incremental implementations use the same ordered
predicate, route and edits. The independent grouped competitor stores the
first hit per 32 possible starts. It rescans groups touching a replacement,
rebuilds from the affected group after a length change and reads group heads
in order until a hit. This is standard block decomposition. The one-hit
reimplementation matched the reviewed function's ordered answers, search
calls and candidate counts on each edit.

## Repair with a displaced suffix

For an edit replacing `[lo,hi)`, let `a = max(0,lo-width+1)`,
`b = lo + inserted_length` and `delta = b-hi`. Starts below a are unchanged.
New starts from b onward correspond exactly to old starts from hi onward.
The one-hit method uses a surviving suffix result only until it finds an
earlier hit. Keep the displaced result as an optional pair `(s,h)` meaning
that from start s onward the first hit is h, possibly −1 for absence.
There may be other hits between the current answer and s.

* Carry the pair unchanged if a real h is below a. Drop a real h in
  `[a,hi)`. Otherwise transport s to `max(s,hi)+delta` and shift a real h
  by delta. This trims away any part of the old suffix affected by the edit.
* If the primary hit survives before a, return it. If it survives after
  the edit or was absent, the ordinary suffix answer from b is available.
  When the primary is damaged, consume the transported spare instead.
* Search from a up to the available suffix start, excluding it. An earlier
  hit displaces that suffix into the spare. Otherwise promote the suffix
  answer. Without a certificate, search from a to exhaustion or first hit.

A spare starts strictly after a real primary. When the primary is damaged,
any surviving spare therefore starts at or beyond b. This bounds the only
search that could differ from one-hit repair by a prefix of its original
range. No extra discovery search is needed. This guarantees no increase in
sequential candidate evaluations or calls. Native search time can behave
differently.

## Evidence and limits

Each trace has 64 edits on 1,027 initial stops. Counts below are actual
predicate evaluations after setup.

| Trace | Direct | One hit | Spare | Grouped |
|---|---:|---:|---:|---:|
| Interior perturbations | 65,536 | 256 | 256 | 2,240 |
| Toggle a front swap | 32,800 | 32,800 | 128 | 1,056 |
| Insert and remove near front | 32,800 | 32,800 | 96 | 64,576 |
| Two nested front swaps | 16,624 | 16,496 | 16,432 | 752 |
| First hit always damaged and still first | 64 | 64 | 64 | 64 |

For M possible starts and a persistent hit at M−1, alternating a front
swap and its undo costs M+1 tests per pair for direct and one hit. The
spare uses four for any sufficiently separated tail. Nesting a second
front swap evicts the distant result. Undoing both then costs linear work
again. Grouping wins on this family. When the first window always wins,
direct avoids all maintenance for the same predicate count.

| Trace | Spare reads / writes | Group searches | Group reads / writes |
|---|---:|---:|---:|
| Interior | 64 / 64 | 70 | 2,048 / 70 |
| Toggle | 96 / 128 | 64 | 1,056 / 64 |
| Insert | 96 / 128 | 2,080 | 1,056 / 2,112 |
| Nested | 96 / 112 | 64 | 560 / 64 |
| Always first | 64 / 64 | 64 | 64 / 64 |

Direct, one hit and spare each use 64 searches. One hit reads and writes
64 primary records here. Spare totals include the primary. Each nonempty
spare is inspected once per edit and a change or eviction counts as one
record write. Also allow a presence check, equality check and constant
arithmetic per edit. Group deletions count as writes. Direct has no cache.

Setup copies 1,027 references per method. The first three methods search
once for 1,024 starts, or one on the always-first trace. Each watcher stores
one index initially. Grouping searches and writes 32 heads, testing 1,024
starts and reading 32 heads, or 993 starts and one read on always-first.
All pay the same splices. The insert trace shifts 65,600 logical suffix
positions. The other traces preserve length.

On toggle the extra maintenance must cost less than 32,672 saved predicate
evaluations, including 32 more record reads and 64 more writes than one hit.
Use the simpler path for a predictable early answer or cheap predicate.
These are work counts with no timing claim.

Run `python3 -B independent.py` with Python 3.10+. It checks every resulting
sequence, preserves saved integer replies after destroying the engines and
compares complete ordered histories. It also checks 8,064 six-edit binary
histories plus a nine-edit hidden-suffix case. Validation copies and counters
are excluded from algorithm costs.
