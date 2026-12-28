# Choosing high-ink pages for catalog proofs

A print desk has room for eight sample pages on a proof sheet. It wants to
inspect pages with high average ink coverage. The score for a page is the
sum of its average cyan, magenta, yellow and black percentages, in tenths of
a percentage point. A score of 1475 means 147.5% across the four inks.
This is a synthetic selection rule for a proof run. It says nothing about
peak ink coverage at a particular spot on a page.

The catalog has 512 pages. Facing pages share a layout, with tables, product
grids and photographs contributing different amounts of ink. The first
request has no edits. It supplies a shortlist from rounded thumbnail
estimates so the desk can prepare its sheet while the print files render.
Four sections of 128 pages finish in varying order. Each supplies a section
correction and individual page adjustments. Every page receives exactly one
replacement. The desk needs five complete answers, including the first.

## Running a job

With Python 3.10 or later, run this from the directory containing the files.

```python
from workload import cases, special

for initial, k, batches in cases(1).values():
    desk = special(initial, k)
    for batch in batches:
        print(desk.apply(batch))
```

A batch contains distinct pairs of page ID and replacement score, with at
most one replacement per page. IDs start at zero. Each answer is an immutable
tuple of the leading IDs after all replacements, with higher scores first
and earlier pages winning ties. Jobs share no state.

## Keeping the shortlist exact

For a job of n pages the desk stores the integer key `i - n * score` for
each page i. A one-point gain outweighs the largest possible ID gap.
Sorting keys from low to high therefore gives the requested order. Taking
the remainder modulo n recovers the page ID even for negative keys.

For short lists, the first request incorporates its edits and builds a
min-heap of the current keys. Later changes push fresh keys. During
selection, the desk checks each popped key against the page's current key
and discards stale entries. If a page returns to an old score, multiple
copies can pass this check. They come out consecutively, so the desk accepts
only the first. It restores the selected keys after collecting all k pages.
This leaves at least one current entry for each page for the next request.

Setup and the first heap build take linear work before selection. Each
changed key, selected page or obsolete entry removed costs O(log n) heap
work. Stale entries can accumulate and make a single selection expensive.
The desk rebuilds in linear time when a batch covers at least half the job
or could push the heap past twice the page count. For k at least a quarter
of n, it sorts the page IDs by key on each nonempty update. These cutoffs
are heuristics. Both strategies use O(n) space. An empty request after the
first returns the saved tuple. A short print run offers few opportunities
to recover setup costs.

## Checking the answers

Run `python3 -B check.py`. The check uses a stable full sort of the original
integer scores after every batch and rechecks saved replies. It interleaves
independent jobs and covers both catalog seeds, ties, score reversals, signed
extremes, sparse and dense edits, empty batches and full-length results.
