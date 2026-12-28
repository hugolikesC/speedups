# Ordered range products under corrections

**Verdict — a niche optimization.** The original page policy lost to a
flat segment tree on every substantial workload here. A small change to
invalidation reversed that result for repeated local selections. The tree
still won decisively on broad or aligned ranges. The experiments count
work and establish no wall-clock speedup.

## Application and rivals

For signed integer samples of generation minus demand, return the total,
largest prefix sum, largest suffix sum and largest contiguous surplus
inside a selected interval. Allow the empty interval. Order matters.
The best surplus of [5, −9, 4] is 5, while [4, 5, −9] gives 9.
For adjacent pieces the best interval lies inside one piece or combines
the left suffix with the right prefix. This gives an exact associative
product on four integers. All four fields are checked.

* **Scan** uses raw samples and tracks the running sum, its maximum and
  minimum, and the best rise above the minimum. It avoids creating a
  product per sample.
* **Tree** builds a contiguous segment tree. It takes the largest aligned
  power-of-two piece fitting at the current position and visits those
  nodes left to right. Aligned queries take a single read. A correction
  reuses the changed child locally and reads just one sibling per level.
* **Rows** specializes the earlier online rule to a fixed length and
  point replacements. Arithmetic page addressing avoids directory rebuilds
  and copying on edits. Complete 64-item pages save the first product.
  For partial lengths n ≥ 3, the highest differing bit of the two included
  endpoints selects a split. Each scan adds 2n − 4 credit. When prior
  credit covers n, build only the requested suffixes on the left and
  prefixes on the right. Extend on demand. One edit forgets that page.
* **Trim** changes only which products survive a correction.

### The reusable change

At split p, the left products cover [p−k,p) for successive lengths k.
A change at i < p leaves the first p−i−1 products valid. On the right,
[p,p+k) leaves the first i−p products valid for i ≥ p. Truncate only
the affected list. Even an empty arm can restart from its adjacent leaf.
The opposite arm remains exact, and future extensions prepend on the
left and append on the right. Discard the whole-page answer and reset
uncommitted credit at affected splits.

Only one split per binary level can contain i. A nonempty page needs six
dictionary probes including the whole-page key. There can still be many
slots to release. Keeping the results is worthwhile when the products
preserved would otherwise have to be recomputed. The logic needs only an
associative, pure, immutable product. It does not depend on sample values.

## Evidence

Run `python3 -B independent.py` on Python 3.10+. Each row combines seeds
37 and 83, each starting from 1,024 samples. All engines receive the same
events. There are 128 actual corrections per row. No peeking at later
events is needed.

| Family | Queries | Scan | Tree | Rows | Trim |
|---|---:|---:|---:|---:|---:|
| Local windows | 768 | 143,488 | 56,072 | 91,320 | 15,656 |
| Same windows, pivot edits | 768 | 143,488 | 56,072 | 91,320 | 37,120 |
| Mixed endpoints | 512 | 658,282 | 54,632 | 216,368 | 165,048 |
| Aligned ranges | 512 | 1,802,752 | 28,784 | 122,768 | 122,768 |
| Six-sample churn | 256 | 7,936 | 32,880 | 12,416 | 7,680 |
| Three-sample churn | 256 | 4,096 | 30,832 | 6,272 | 6,272 |

The table counts integer additions, subtractions and comparisons on the
values. One product costs eight, leaf conversion costs one and a raw
nonempty scan costs 5n + 1. Setup and correction costs are included.
They are respectively 0 and 0 for Scan, 18,416 and 10,368 for Tree,
and 2,048 and 128 for each row method. Even removing setup, local work
is 13,608 for Trim against 37,656 for Tree.

Account separately for finding and maintaining the answers. Each cell
below gives **logical slots / navigation events**. Slots sum data reads,
writes and additional discarded cache slots. Overwrites count once.
A slot can hold a scalar or a reference to a four-integer product.
Navigation sums query or update piece visits, dictionary probes, credit
decisions and metadata changes. The script prints their components.
These are different units and are not byte counts or instruction costs.

| Family | Scan | Tree | Rows | Trim |
|---|---:|---:|---:|---:|
| Local | 32,768 / 0 | 19,149 / 5,459 | 27,979 / 2,328 | 7,594 / 2,468 |
| Pivot | 32,768 / 0 | 19,149 / 5,459 | 27,979 / 2,328 | 15,904 / 2,568 |
| Mixed | 135,778 / 0 | 18,713 / 5,023 | 43,628 / 6,960 | 31,813 / 7,152 |
| Aligned | 364,672 / 0 | 15,482 / 1,792 | 20,094 / 11,708 | 20,094 / 12,464 |
| Six samples | 5,760 / 0 | 15,738 / 2,048 | 7,248 / 1,304 | 6,184 / 1,544 |
| Three samples | 4,992 / 0 | 15,482 / 1,792 | 4,992 / 1,304 | 4,992 / 2,024 |

## What breaks the advantage

Local selection makes six varying queries after each correction in one
of four active pages. Three quarters of corrections precede all requested
ranges. The pivot control keeps every query identical and moves every
edit to the first element of the right arm. Discarded Trim slots rise
from 253 to 3,077. Returning to the same page alone is a weak signal.

Mixed ranges often touch many pages. On aligned quarter, half and whole
sequences Tree needs zero query products, while Trim must still combine
page answers. Tiny ranges corrected after two queries favor a direct
scan. Even the 256 arithmetic operations saved by Trim on six-sample
churn come with 1,544 navigation events and extra slot traffic. For such
a stream, start with raw scanning. For broad reads prefer Tree.

The code uses power-of-two lengths of at least 64, point replacements
and exact integer summaries. A positional insertion can change both
split membership and local offsets. The trimming rule alone is unsafe
there. Rebuild affected pages as in the editable implementation. The
earlier fixed-lifetime admission bound is not asserted across trims.
Tree holds 2N slots. Row methods hold N leaves and at most six summary
slots per item plus a whole product per page, with linear metadata.
Allocator behavior, index arithmetic and instrumentation are excluded.

Small checks enumerate all contiguous candidates inside test windows,
exercise empty ranges, duplicates, both sides of splits and page edges,
and retain earlier replies across edits and engine destruction. All
3,072 workload replies per method matched the independent raw scan.
Segment trees, maximum-subarray summaries and selective invalidation
are established techniques. This is a workload comparison.
