# Testing a range cache against direct invalidation

**Verdict — a niche result.** The 32-change journal keeps writes cheap
regardless of fan-out. One additional off-screen edit can erase all reuse.
An eager index with one-shot subscriptions avoided that cliff. Selectively
moving popular sources to lazy validation bounded notification work per
edit, with a separate cost on reads. The counts give no general speed claim.

## Experiment

Run `python3 -B independent.py` with Python 3.10+. Pass the directory
containing the original `experiment.py` as one extra argument to include
its unmodified `Tiles` implementation (Journal). Seeds 173 and 941 use
local generators. Each method commits edits in order before returning a
tuple over an increasing half-open interval. The oracle updates a separate
cell vector and calls the same pure row function directly. Every full tuple
is compared, and selected old replies are checked again after dropping the
engines. Two additional 127-request streams exercise conditional and repeated
reads, empty ranges, multiple writes to a cell, cross-mode promotion and
partial revisits.

The new application greedily wraps 384 paragraphs at a shared width. Each
paragraph selects one of two immutable 16-word length vectors and the mode
chooses one or two spaces. A callback reads two cells, visits 16 words and
returns the paragraph ID and ordered line ends. Each seed builds 12,288
word lengths once for all methods. Mutable input starts with 385 cells.
Two initial full views populate 48 blocks of 16 rows across two modes.
Another 64 views mix resizes, edits and windows of 1–117 paragraphs.

## Competing methods

All use the same mode and block boundaries. Keep associates each observed
cell with a dictionary of interested blocks and row masks. Writes OR masks
into those blocks. Once clears that cell's subscriptions after notification.
Later writes to a dormant source have no subscribers. On reevaluation, rows
subscribe only to the cells they read. An old subscription from an abandoned
branch can cause a conservative extra invalidation.

**Promote** starts with Once. A fifth simultaneous block subscription moves
the first four masks to their blocks and adds the new one there. A promoted
source stores its latest change number. Only writes to promoted sources
increment the shared counter. A visited block behind this counter checks
its promoted keys, marking all affected rows before advancing its cursor,
even when the query requests only part of that block.

The new stamp begins at zero because all preceding changes were delivered
by push. At every subsequent read, a clean result has either a live
subscription for each dependency or a local mask checked against its stamp.
A subscription can disappear only after dirtying its users or transferring
the mask. Unchanged observations reproduce the same control flow. This
requires deterministic independent rows, all mutable inputs accessed through
the reader or mode, no escaping reader, and immutable results compared by value.

## Work including cold fills

The layout runs together had 132 requests, 283 changed cells, 6,896 outputs
and 550 block visits per cached method. The following columns count distinct
operations and should not be added as equal-cost units.

| Method | Callbacks | Cell reads | Block notifications | Stamp or journal probes | New reader bits | Peak notifications per edit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 6,896 | 13,792 | 0 | 0 | 0 | 0 |
| Journal | 6,604 | 13,208 | 0 | 4,914 | 3,072 | 0 |
| Keep | 6,256 | 12,512 | 1,302 | 0 | 3,072 | 48 |
| Once | 6,256 | 12,512 | 917 | 0 | 8,139 | 48 |
| Promote | 6,256 | 12,512 | 502 | 363 | 3,432 | 2 |

All three rivals allocate a 385-slot route array and 385 lazy source maps
per layout run. Each read checks the route and membership. Once retired
917 masks, Promote 502. Promotion required 1,906 threshold tests, two
promotions, eight migrated masks, 16 hot writes and 363 cursor advances.
Final retained block masks per seed were 816/816 for Keep, 729/709 for
Once and 757/733 for Promote. Journal allocated a 32-entry ring per run,
appended 283 changes in total, wrapped on 110 block visits, bypassed
2,450 rows and tracked 8,308 reads. Each rival installed every callback
result and sliced 6,896 answer references. Journal installed and sliced
4,154. All materialized every output.

## Attempts to break reuse

Each gap case warms one full view, then edits distinct paragraphs in the
hidden half before each of 24 nearly full visible-half queries. Within a
seed the windows and edit prefixes match. Each row below combines two runs,
50 requests and 9,666 outputs. Only the initial 768 results require evaluation.

| Edits per burst | Total edits | Journal probes | Journal calls | Once notifications | Once calls | Promote calls |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 31 | 1,488 | 17,856 | 768 | 381 | 768 | 768 |
| 32 | 1,536 | 18,432 | 768 | 381 | 768 | 768 |
| 33 | 1,584 | 0 | 9,666 | 381 | 768 | 768 |

At 33 writes Journal lost history on all 576 subsequent block visits. Once
avoided 8,898 callbacks and 142,368 word visits relative to Journal. Promote
matched Once here but paid 778 discovery tests and eight migrations for a
shared width that never changed.

**Counterexample to promotion.** Two regions each read eight disjoint
popular cells. Edit only the hidden region and query the visible one.
Per seed all methods using caches evaluated 384 of 4,992 rows. Promote
performed 2,304 stamp checks, 80 threshold tests and 64 migrations. Journal
made 288 probes and Once sent 96 notifications. A global counter can force
unrelated validation across every popular input of an active block.

## Decision rule and limits

Use Once when dormant inputs change repeatedly and a burst of eager
notifications is acceptable. Promotion bounds each changed cell to four
notifications or one stamp write, shifting up to four transfers to a first
read. The bound applies per edit, not per request. Its benefit depends on
the cost of those bursts relative to discovery and later polling. Here the
layout saved only 640 callbacks versus Direct. Whether that pays for tracking
12,512 reads, block visits and maintenance depends on callback cost.

With C cells, B allocated blocks and D retained cell/block pairs, the rivals
use O(C + 16B + D) slots plus saved values. D can reach CB as branches
change. Journal caps keyed masks at 64 per block and has no C-slot reverse
array. Prefer it under tight metadata budgets with short write gaps. Prefer
Direct for one-pass or rapidly changing cheap callbacks. These choices draw
on familiar observer lists, dirty masks and version checks.
