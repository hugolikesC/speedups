# Repair scattered edits inside cached intervals

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
constructs a fresh index. The base class is unused. The methods are
`query(lo, hi, state=0)`, `repeat(index, count, state=0)`, `replace(edits)`
and `clear()`. Inputs must satisfy the interval contract. In particular,
scanning consecutive pieces in order with the correct absolute offsets
and states, then joining their contributions, must equal one scan.
Empty work returns the incoming state and identity. The implementation
assumes valid sequential calls.

## Learn where a page changes

Writes commit in order. Until the next nonempty query, each changed
page records only the smallest span covering all its writes. No edit
walks a tree path. If the last span and a new one fit together inside
one quarter of the page, the evaluator splits that page around their
union. It caches the two unchanged sides separately. For example,
changes at offsets 9 and 11 in a 64-item page produce the middle span
[9, 12). Further writes inside it require scanning just those three
items when the states entering the sides stay the same.

The first split scans all three pieces. Expansion retires the side
whose boundary moved. An edit too far away starts discovery again.
Each side records its incoming state. A changed middle can force a
new suffix scan even though the suffix items are unchanged.

## Repair only affected results

* Up to 128 exact partial answers are retained. For each, binary search
  the ordered edit spans for the last start before its right endpoint.
  Only that span can be the last overlapping one. Disjoint answers
  survive, including queries ending inside a changed page.
* A full query on a materialized one-state tree repairs changed leaves
  together. At each level only parents of changed contributions need
  a join. Shared parents are processed once. If the join returns the
  identical object, higher levels can retain that input. Different
  objects always count as changes. No value comparison is needed.
* Otherwise the evaluator invalidates affected cells in batches by
  level. It recomputes cells on demand, checking the incoming state
  and passing each left exit to the right. Only one incoming state
  is cached per cell. Partial pages are scanned at their true offsets.
* When at least three quarters of pages have changes outside a reusable
  window, a whole query scans directly and retains that reply. Cut
  observations survive. The threshold is a heuristic.
* Repetitions cache powers by item index and incoming state. Each
  doubling feeds the first exit into the second copy at the same
  absolute position. Counts with multiple bits can reuse complete
  replies. A write drops only that position's repetition bank.

## Costs and limits

For B pages, the first edit copies the input to a list. Subsequent
writes take expected constant bookkeeping per edit, excluding release
costs. For D touched pages, checking a live exact cache costs
O(D log(D+1) + 128 log(D+1)) across the batch. A repair can touch
O(D log(1+B/D)) distinct tree cells. Scanning and callback costs are
additional. A cold full query builds O(B) cells. State changes can
force a full scan. Expensive joins and new objects returned on every
call can erase the benefit of retaining small fragments.

Array metadata and summaries take O(B) entries plus the bounded exact
cache. With S states, a first repetition needs at most S singleton
scans and O(S log(count+1)) power entries. Before another repetition
the evaluator clears the banks if more than max(8192, 63S) entries
have been created since the last reset. A call can add 63S powers and
one exact answer. These bounds exclude the sizes of opaque values and
retained replies. Clearing releases all summaries and edit history
while preserving current data.

## Replay

Run `python3 -B check.py path/to/interval.py`. The checks compare the
two engines with independent ordered replies, including opaque objects,
offsets, duplicate edits, clipped pages, interleaved states, saved
answers, clears and repetitions through 2⁶³−1.

The sum diagnostic uses 2,048 items in 64 pages. It includes the first
full query and eight further full queries after edits. Each cell below
lists items submitted to scans, scan calls and joins in that order.

| Edit pattern per round | Original | Candidate |
|---|---|---|
| One fixed position in each of 40 pages | 18,432 / 9 / 0 | 4,848 / 464 / 1,023 |
| Alternate adjacent positions in those pages | 18,432 / 9 / 0 | 5,088 / 464 / 1,023 |
| Move 13 positions modulo 32 in all 64 pages | 18,432 / 9 / 0 | 18,432 / 72 / 63 |

In the first row, after two edit rounds each subsequent repair scans
40 items. The extra callbacks have to be justified by the work saved.
In the last row, no items are saved and the initial tree adds overhead.
A separate test repeats 32 partial ranges over five rounds with edits
just outside their right endpoints. The original submits 3,616 items
to scans and the candidate submits 1,536. Counts omit dictionary work,
index maintenance and allocation.
