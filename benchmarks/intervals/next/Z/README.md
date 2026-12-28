# Choosing when to index editable intervals

`candidate.make` implements `query`, `repeat`, `replace` and `clear` for valid
calls under the interval API. It accepts the reference class for interface
compatibility and runs independently. The engine assumes pure scans,
immutable items and contributions, finite integer states, and an ordered
associative join with the supplied identity. It omits input validation and
reentry checks.

## Admission policy

The minimum block contains G = max(32, width) items. A nonempty range shorter
than 4G always uses an exact answer or one scan. The key includes both
endpoints and the incoming state. After filling 64 keys, the next miss starts
a new sample. Fewer than four hits in the previous sample triggers 192
short requests of reduced caching. During that period only every sixteenth short
request consults the table, and a sampled hit ends the pause early.

On a wide miss, choose a power-of-two multiple of G so the query spans four
to eight tile lengths. Keep the last miss at each scale. Split the query
only if it shares at least two whole aligned tiles with that miss and has
the same incoming state. Scan partial ends directly. A tile at the end of
the array may be clipped. Each tile caches one incoming state and answer.
Every lookup checks its actual incoming state, including changes propagated
from earlier tiles.

A new tile normally takes one scan. A write marks cached ancestors of
each affected block invalid, even when intermediate nodes are missing.
On demand, an invalid tile splits in two. When just one block changed,
refine the path to that block immediately on the next admitted use. This
allows repeated local edits to reuse the surrounding data. Writes touching
at least half the blocks discard the tile index and overlap history.

## Ordered reuse and limits

All scans receive tuples and absolute offsets. Each join takes the earlier
piece on the left. Repetitions build a separate list of powers of two per
position and reached state. Doubling uses the first half's outgoing state
for the second half, keeping the original position for every visit. Zero
length and count return the supplied identity. Replacements commit in order
and invalidate exact results and the affected powers even for equal values.
Clearing drops the entire cache while retaining the current items.

Setup retains the input tuple. The first nonempty write copies it to a list.
With B blocks the tile index holds O(B) entries. Sparse writes walk
O(log(B + 1)) levels per dirty block. A cold query can scan its whole
range. The wide and repetition results share 128 exact entries, with
disjoint keys. Up to 32 positions retain powers, each with up to 63 pairs
per state. For S states and positive count C, a cold repetition uses at
most S single-item scans and O(S log(C + 1)) work outside callbacks.
These bounds exclude the storage and processing of the values themselves.

## Checks and tradeoffs

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with the trusted reference
module. The checks cover ordered opaque contributions, interleaved edits
and engines, retained answers, clipped ranges, empty results and counts
through 2⁶³−1. The table gives observed scanner calls, total input items
and joins per complete synthetic stream, using 8,197 items and width 32.

| Requests | Reference | Candidate |
|---|---:|---:|
| 160 reads cycling over eight 41-item ranges | 160 / 6560 / 0 | 8 / 328 / 0 |
| Two overlapping nearly full reads | 258 / 16392 / 256 | 6 / 16392 / 4 |
| 40 disjoint reads of 160 items | 226 / 6400 / 195 | 40 / 6400 / 0 |
| 80 reads of 96 items sliding by 32 | 82 / 2688 / 198 | 80 / 7680 / 0 |

Both engines also scan 8,197 items on each of the first two full reads
and 32 on each of the next eight when one position changes between reads.
The counts omit dictionary traffic, copying, validation and callback costs.
The policy assumes small scans can cost less than splitting and joining.
The sliding example shows why this can lose for expensive scans. A pause
can miss a new hot range, alternating states can evict useful tile results,
and coarse tiles can leave long partial edges.
