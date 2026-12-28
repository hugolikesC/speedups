# Reusing repeated inputs and translating sparse ranks

`make(score, post, initial, k, capacity)` creates an online processor.
Each `apply(items, changes)` first applies the replacements. It returns
final values in request order when `k` is absent, or the first `k`
positions by decreasing final value and then increasing position.

## Exact reuse

A dictionary miss runs the score once and shares the post calculation by
its integer input. A watched miss registers its key in the reader set of
each field it touches. A real change invalidates those keys and removes
their old registrations. For every surviving key the first read still
gets the same answer. Induction over the reads preserves every later
branch and the final value. Repeated reads need only one registration.

A constant run or short period can reduce an entire frame to one prefix.
The bounded search tries at most three candidate periods of up to 64
positions. Equality of the two slices displaced by the proposed period
proves every later key repeats, even with a partial last cycle. Mapping
repeats the prefix results. Ranking groups offsets by final value, then
emits each group by increasing cycle and offset. Repeating a sorted
prefix directly would misorder positions across cycles.

For a longer irregular ranking, count one likely common value. When at
most one position in 32 differs, keep all exceptions in position order.
Sort the higher exceptions stably, fill the tied middle from the gaps
between exceptions, then sort lower exceptions only if needed. Even an
extreme negative score is represented exactly. A poor guess uses a
stable full sort. A single winner needs only the first maximum.

## Transferring work between frames

A retained frame with valid dependencies can supply an exact matching
slice covering at least three quarters of both frames. A few endpoint
and midpoint checks reject bad candidates. Full slice equality authorizes
reuse. Mapping splices in the previous answers. Sparse ranking translates
only exceptions inside the overlap and examines the new edges. For
example, discarding five leading keys moves an exception at position 27
to 22 and removes one at position 3.

With the same input order and up to three invalidated keys, the processor
can instead remove their exceptions, rescore them and locate every copy
of any new exception by tuple search. If the summary grows too large,
normal evaluation resumes. Equal summaries at the same length give the
same complete rank reply. This compact summary can be used independently
in a runtime that already verifies unchanged regions.

## Costs and limits

For n positions, slice verification can take O(n) work and temporary
space. A verified period p needs p table lookups and O(p log p + k)
ranking work. With r exceptions, fresh detection scans n values and
ranking costs O(r log r + k). Translation still verifies keys but avoids
gathering scores for the overlap. Failed probes, frequent invalidations
and dense scores can add overhead before an O(n log n) sort.

For capacity C and F fields, persistent storage is O(C + F + E) entries
with at most E = C times F distinct key and field associations. Removing
invalid keys can visit all reader sets. Temporary storage includes the
frame and dependencies of new keys. On overflow the source cache keeps
keys in the last C positions and the post cache keeps its latest C
insertions. A duplicate-heavy suffix can waste space. The last ordered
frame is retained only when it fits, so all its keys remain tracked.
Zero capacity clears both tables after each frame and skips registrations.

Run `python3 -B check.py` for differential and capacity checks.
