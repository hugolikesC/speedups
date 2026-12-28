# Find the first text run on a numbered proof line

An editor follows a list of annotations on a printed proof. The proof has a
numbered grid in the margin. Blank bands keep their numbers. A change of
typeface can split one line into several text runs. Each lookup returns the
zero-based index of the first stored run on that line, or −1 if it is blank
or absent. Requests keep their input order, including repeats.

## Placement model

Each row is a tuple of page index, horizontal position, unadjusted baseline,
run width and signed vertical correction. Pages start at zero. Coordinates
are in tenths of a point, with vertical distances increasing down the page.
The corrected baseline must lie in one of 48 bands starting 60 points from
the top, each 14 points high. Each band includes its upper edge and excludes
its lower edge. Line numbers start at one and continue across pages.

For example, a baseline at 73.9 points belongs to line 1 on the first page.
A correction of 0.1 point moves it to line 2. Horizontal position and run
width describe the printed run but do not affect its line number.

## Workloads and baseline

`cases(seed)` builds two immutable batches. Each proof has 11 or 12 pages,
a two-run heading on each page and one to three runs per body line.
Occasionally a line moves down one band. In the ordinary proof, the next
line leaves room for that correction. Annotations come in groups of four
within short passages. The adverse proof uses double spacing and scattered
references from an earlier draft, so more references can land on blank
bands. Each list includes a heading lookup and an outdated page reference.

`project(row)` computes the printed number from the corrected baseline.
`special(rows, requests)` builds a new dictionary in one pass, keeping the
first index per line even if runs arrive out of page order. For N rows,
Q requests and D occupied lines, expected work is O(N + Q), with O(D)
temporary storage and Q answers. The index is rebuilt for each batch.
It assumes a fixed grid and already resolved corrections. It cannot recover
the original text of an annotation after a document reflows.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The check compares both generated cases with a scan that converts each
request into a page and vertical interval. It also covers exact boundaries,
negative corrections, duplicate lines, missing numbers and saved answers.
