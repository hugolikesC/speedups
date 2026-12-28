# Testing conditional evaluation on overlapping clearance queries

**This is a niche optimization.** A gate can suppress work on disjoint
alternatives. When many remaining decisions overlap, sharing that work can
matter more than pruning. In scattered queries or with early obstructions,
the sharing machinery can cost more than a simple scan.

## Application and contract

Consider a layout editor checking whether a vertical part fits in a tray.
Bit x of row R[j] means column x is free. A batch shares one immutable board
and a positive height h. Each independent edit (y, a, b, g) proposes a set a
of marked anchors in place of b, subject to editable positions g. Use a bit
of a only when the same bit of g and every row in R[y:y+h] are set. Return
all resulting masks as a list in input order. Use plain nonnegative integers,
valid windows and a stable batch. Each implementation also returns counters.

Let D = (a XOR b) AND g. At D = 0 the old answer b is certain. Otherwise
the answer is b XOR (D AND the intersection of those h rows). Only the
unmasked row intersections may be shared across edits with different D.
The same contract covers a set of signal channels enabled throughout a
fixed observation window or formatting options valid across a run of lines.

## Falsification and improvement

* **bulk** folds every slice with native `reduce(and_, slice, D)`. **guard**
  applies the original zero test first. **scan** instead intersects one row
  at a time and stops at zero, avoiding slices and cache setup.
* **index** builds all prefixes and suffixes of each aligned h-row block
  with native `accumulate`. This strong competitor has linear setup in the
  board length and constant query work. The familiar block technique for
  sliding extrema also works for AND.
* **local** first checks that a decision could matter, then builds the tables
  for its block of starts. Let r = y mod h and c = y + h − r. Every window
  in this block uses the last h−r rows before c and the first r rows from
  c. Cache all h suffixes and up to h−1 next prefixes at the first live
  request. Their union of intervals covers exactly the needed window for
  each lookup. Skip the prefix lookup if r is zero or no candidate remains.
  This combines conditional evaluation with a reusable local index.
* **demand** tests the first row before admitting a block. It directly scans
  the first surviving request and stores a marker. On subsequent requests
  it extends two lists of intersections only to the required lengths,
  h−1−r and r. This avoids temporary slices but adds tests, dictionary work
  and repeated individual reads. It uses scan for h below 3 or fewer than
  two requests. The simpler local construction used fewer source reads
  on the clustered input.

All caches start empty and die with the batch. No sorting, lookahead or
cross-batch reuse is assumed. The partition uses integer division or
remainder on each live query. With L live requests in U blocks, local reads
at most U(2h−1) rows and stores that many mask references in U entries.
Neighboring blocks can read the same row. Guard reads Lh rows. For full
blocks the source-read crossover is L/U > 2−1/h. Index reads the whole
board once. If the board already has an index, its setup charge vanishes.
The comparison changes again if scans are usually cut short. Use a scan
for known isolated starts or early failures. No input-independent choice
won all families.

## Evidence

Run `python3 -B independent.py` on Python 3.10+. Seeds 37 and 811 generate
shuffled edits on 2,048 rows of 128 columns with h = 32. Cluster has 144
live edits in six blocks and 432 whose differences lie outside their gates.
Dense touches all possible starts. Scatter takes one per block for the
first 63 blocks. In second, a single relevant bit survives the first row but fails
the second, twice per block.

Source mask reads include setup. Ranges give the two observed extremes.

| Family | Answers per seed | Bulk | Guard | Scan | Index | Demand | Local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cluster | 576 | 18,432 | 4,608 | 4,608 | 2,048 | 700–702 | 378 |
| Dense | 2,017 | 64,544 | 64,544 | 64,544 | 2,048 | 7,903–7,904 | 4,001 |
| Scatter | 63 | 2,016 | 2,016 | 2,016 | 2,048 | 2,016 | 3,969 |
| Second | 126 | 4,032 | 4,032 | 252 | 2,048 | 2,068–2,072 | 3,969 |

The original guard saves no reads on three families. Dense pays 2,017
extra tests over bulk. On second, scan needs 630 mask operations against
4,347 for local. Even delayed admission can lose when a second query
triggers a long backward fill before encountering the obstruction.

Full cluster accounting, per seed, includes discovery and maintenance.
Each path also reads 576 edits and writes 576 answers.

| Method | AND/XOR | Mask tests | Slice writes / reads | Cache writes / reads | Directory accesses / entries |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bulk | 20,160 | 0 | 18,432 / 18,432 | 0 / 0 | 0 / 0 |
| Guard | 5,904 | 576 | 4,608 / 4,608 | 0 / 0 | 0 / 0 |
| Scan | 5,904 | 5,184 | 0 / 0 | 0 / 0 | 0 / 0 |
| Index | 5,546 | 714 | 2,048 / 4,096 | 4,096 / 282 | 346 / 64 |
| Demand | 2,250 | 1,038 | 0 / 0 | 370–372 / 252–254 | 156 / 6 |
| Local | 1,944 | 714 | 378 / 378 | 378 / 282 | 150 / 6 |

Counters track logical mask operations, mask truth tests, temporary slice
slots, stored aggregate slots and fetches, and directory lookups or writes.
Entries count blocks including markers. Setup and native-loop counts follow
from actual lengths. These units leave out interpreter dispatch, scalar
index arithmetic, allocation sizes and internal dictionary probes. They
cannot establish an elapsed speedup.

All six paths matched a separate blocked-column union oracle on 5,564
seeded answers per method, every four-row one-bit board and legal height
with all start and mask combinations repeated three times, and empty and
singleton cases. The checks reverse edits and boards, rerun both variants,
clear input lists and recheck saved answers.
