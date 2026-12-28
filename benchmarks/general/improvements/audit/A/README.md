# A new first hit can hide an expensive edit

The proposed document search defers writes beyond the previous cutoff.
It searches replacements inside that cutoff before it knows which lines
will be visible after the batch. Even with a limit of one and just two
lines, this can cause arbitrarily more input bytes to reach the search
routine than direct replay needs.

## A two-line example

Search for `b"!"` with limit one. Start with `(b".", b"!")`. Repeat
these two batches, with line numbers starting at zero.

1. Replace line 1 by a long line without the term. Replace line 0 by
   `b"!"`. The answer is now `((0, 0),)`.
2. Replace line 1 by `b"!"` and line 0 by `b"."`. The answer returns
   to `((1, 0),)`.

Only the completed batch is observable. The long version of line 1 is
never needed. The proposed search checks it because the previous hit
was at line 1. In the second batch the replacement at line 1 is deferred
and then searched when the first hit disappears.

With B rounds and long lines of L bytes, the proposed search makes
2 + 4B calls on 2 + B(L + 3) input bytes. Direct replay makes 2 + 3B
calls on as many bytes. Both formulas include the initial result.
They follow from the code paths and respect the proposed upper bound
on the number of searches.

## Visit pending lines in answer order

The demonstration in `audit.py` keeps a min-heap of all inspected
indices that have a saved match or a pending replacement. A dictionary
stores each such offset or replacement and any edits to unvisited
lines. Every inspected index outside the heap is a known miss. A write
replaces the dictionary entry and puts that index in the heap if it
has already been inspected and is absent.

After committing all writes, take the earliest index from the heap
before extending the cursor. Search only if the entry is a replacement
or a newly reached line. A saved match already has its offset. Stop as
soon as the limit is met, then return the selected hits to the heap.
Every skipped earlier index is a known miss. This proves that each
selected hit is the next one in order. A later edit can overwrite a
pending line before any search reaches it.

The same rule applies to listing the first failed checks in an ordered
build report. Each check must depend only on its own immutable record,
with no required side effects from evaluating a skipped check.

## Results and limits

The table uses 12 rounds and L = 65,536. Each entry gives search calls
and total lengths of the lines passed to those calls. The demonstration
counts both directly. The other counts follow from the two loops in the
reviewed implementations.

| Workload | Direct replay | Proposed search | Ordered demonstration |
|---|---:|---:|---:|
| Hidden line overwritten | 38 / 38 | 50 / 786,470 | 38 / 38 |
| Long miss stays in place | 51 / 852,006 | 27 / 65,562 | 27 / 65,562 |

The second workload starts with a miss, a permanent long miss and a hit.
Only the first line alternates between hit and miss. Both incremental
approaches keep the long miss across expansions of the visible prefix.
The counts exclude input construction, dictionary work, heap operations
and reply storage. They give no elapsed time comparison.

The demonstration revisits the visible hits even for empty batches.
For k visible matches and n lines this can cost O(k log(n + 1)) heap
work per batch. The proposed search can reuse its existing tuple in
that case. A practical next step is to keep its fast path for edits
wholly beyond a full cutoff, and merge pending edits with the ordered
visible hits only for batches that can displace expensive lines.

## Independent checks

Run `python3 -B audit.py trial.py improved.py` with the inspected sources.
The check compares every nested value, type and position against direct
replay and an independent reference, then revisits saved replies after
later jobs. All 3,686 answers per implementation agreed.

* The height reference tests every spanning chord. The audit visits all
  243 five-sample profiles over three heights and exercises adjacent
  drops, edits to a hidden gap, collinearity and large integer heights.
* The schedule reference uses simultaneous relaxation. The audit visits
  all 1,152 four-task graphs with one, two and two incoming slots for
  successive destinations, any preceding source and delays zero or two.
* The search reference uses membership and byte partitioning. The audit
  visits all 81 four-line combinations of a miss and two hit offsets
  for five limits, plus empty terms, embedded zeros and evicted hits.

Each enumerated sequence also runs with reversed distinct edits and
temporary writes restored inside the batch. These checks cover the
listed states along specific revision paths. They do not enumerate
every possible transition history.
