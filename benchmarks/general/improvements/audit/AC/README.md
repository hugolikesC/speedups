# When one short range forces a full scan

The range evaluator sorts requests and groups spans connected by overlap.
For an ordered rise in byte values, it can scan outward from a shared
boundary and stop each side once that side contains a zero followed by
255. If the spans have no shared boundary, it builds a tree over gaps
between consecutive endpoints. A single extra range can switch the whole
component to that tree, even when it adds no new bytes to the union.

## A family with a fixed answer for the long ranges

Take m equal to a power of two of at least four, padding s and an extra
range of length d with 2 ≤ d ≤ s. The buffer length is N = 2(m + s).
Set p = N/2 − 1. Use these half-open ranges in order.

* The first starts at zero. The remaining starts are s + i for
  i from 1 through m − 1.
* End i is p + 2 + i for i from 0 through m − 2. The last end is N.
* The extra request, when present, covers the first d bytes.

The data are 128 except for a leading 32 and the four bytes
`0, 255, 0, 255` beginning at p − 2. Every original range includes the
second rising pair. The first rightward scan reads those two bytes.
The first two leftward extensions encounter 255 and then zero, proving
that the left part has also reached the maximum. The remaining extensions
on each side can skip their bytes. All original answers are 255.

The extra request has answer 96. It overlaps the first range, so all
requests remain connected. Its end is before p, ruling out the shared
boundary. The tree scans all N bytes, including both long outer gaps.
With m and d fixed the added scan work grows without bound as s increases.

| Original requests | Extra length | Scan bytes before | Scan bytes after | Tree joins after | Scan bytes with partition |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 2 | 4 | 16 | 21 | 6 |
| 16 | 16 | 4 | 1024 | 111 | 20 |
| 32 | 2 | 4 | 8192 | 254 | 6 |

These are counts derived from the scan loops and range geometry. They
exclude endpoint sorting, allocation, dispatch and output. The tree has
2m real leaves and 2m − 1 construction joins. Each distinct fold joins
once per selected tree node and once to combine its two accumulators.
The check counts the selected nodes independently by splitting aligned
intervals from the root. With h = log₂ m, their total is (m − 1)h + 3.
The two requests starting at zero select three nodes together. The others
span m leaves starting at ranks 2 through m. Splitting at rank m yields
one node per set bit of m − r and r for a start at rank r. This gives
h + 1 − v nodes, where v is the exponent of two dividing r. Summing
gives the displayed counts.

## Separating cheap exceptions

The audit demonstrates a bounded partition without changing the evaluator.
Choose the greatest nonempty start p. Set aside nonempty ranges ending
strictly before p if their total length is at most the number of requests.
Scan those directly and send the remaining requests to the evaluator.
Every retained nonempty range can split at p, including a range ending
there. Restore results by position, since tokens may repeat.

In a production implementation the test could run per connected component
just before tree construction. The extra pass and direct scans then cost
linear work in the request count. On the examples the core still reads
only four bytes. Stock can also avoid tree joins this way, though its
outward scans have no saturation rule. Width already uses prefix sums.
The partition can lose when the rejected bytes are scanned twice and the
tree would have been small. A distant start can also make the greatest
start a poor choice. Other possible cuts remain unexplored.

This risk also applies to contrast queries on overlapping grayscale image
strips. Seeing both black and white fixes the maximum possible contrast.
One small preview window outside the focus area can remove that early
exit if it changes the indexing decision for all windows.

## Differential checks

Run `python3 -B audit.py TRIAL_MODULE IMPROVED_MODULE` with reviewed
Python sources. The script compares the direct and proposed methods and
any applicable partition against independent answers. Stock is computed
backward from the minimum final reserve of zero. Width is a sum over
explicit predecessor and glyph pairs. Rise compares first and last
positions of distinct values. All reply types, tokens, order and retained
values are checked.

For lengths zero through three, the script exhausts words over 0, 128
and 255 and every subset of their nonempty intervals in one ordering.
Longer examples vary query presentation, including a shared boundary
with empty halves, a bridge, disjoint ranges in both orders, empty ranges,
repeated spans, duplicate tokens and a complete asymmetric glyph table.
All 5,550 jobs matched for both methods. The partition also matched in
894 applicable cases. These counts do not measure elapsed performance.
