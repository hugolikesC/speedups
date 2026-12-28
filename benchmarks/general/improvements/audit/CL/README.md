# A moving rejection can force quadratic queue replay

A checkpoint can skip a long unchanged prefix. It says little about how much of the suffix still needs inspection. A queue with a single rejection per capacity exposes this gap even when the stack never needs more than one rejection checkpoint.

## Two declining bursts

For a positive integer m, use event pairs of the form (s, s + 1). Service s runs from m down to 1 twice. Query every capacity from 2m through 3m in reverse order. The sweep processes the distinct capacities in increasing order.

With every arrival accepted, the first load is m + 1 and each later load rises by one. At capacity q = 2m + t for 0 ≤ t < m, the first rejection therefore occurs at zero-based index m + t. The previous load is q and the service is m − t, leaving m + 2t. This is at least m, so the remaining m − 1 − t events can each increase the load by one without a drain to zero. They all fit, with final load q − 1. At capacity 3m everything fits.

For example, when m = 3, capacities 6, 7 and 8 reject indices 3, 4 and 5 respectively. Capacity 9 rejects nothing. The checkpoint sweep inspects all six events for capacity 6, two more for capacity 7, one for capacity 8 and none for capacity 9.

No service reaches the largest capacity. Each rejection proposes exactly q + 1 and expires on the very next query. The implementation resumes immediately after the previous rejection. Its total event visits are therefore 2m + m(m − 1)/2. That is quadratic even though there are only 2m input events, m + 1 answers and m rejected indices across all answers. Most of the replay checks arrivals that fit.

## Skipping a block of accepted work

The audit includes an alternative queue evaluator. It builds a balanced segment tree of unlimited queue calculations. A block has four integers d, b, h and c. For incoming load x, the block's final load if all arrivals are admitted is max(x + d, b). Its largest load including x is max(x + h, c).

For one event with service s and arrival a, the final load is max(x + a − s, a). Taking the maximum with x gives the peak. For adjacent blocks, feed the left final load into the right block and take the maximum of both peaks. Substitution gives another summary of the same form. Padding with an empty block preserves all nonnegative loads.

If the peak fits the capacity, every decision succeeds and the final load can be used directly. Otherwise descend into the left child and then the right using the actual load after the left. Only a failing leaf records a rejection, retaining the service reduction. This gives the exact rejected indices in chronological order.

The same argument applies to a storage buffer with scheduled withdrawals and indivisible incoming shipments. In greedy text wrapping, the total width of a block certifies that it fits on the current line. A failed block requires locating the break and using the resulting line state for the remaining text. Positive widths allow a simpler prefix sum index there.

For N events, the tree needs O(N) work and space to build. For U distinct capacities and D total rejected indices, the number of block probes is O(U + D log(N + 1)). Every failed internal node contains a rejection because the first crossing in its unlimited execution is also a rejection in the real execution. Each such node has two children to probe and each rejection has at most the tree height in ancestors. Query lookup and output restoration also require one pass over the requests under ordinary dictionary assumptions.

| m | Checkpoint event visits | Tree nodes built | Block probes | Failing leaves |
| --- | --- | --- | --- | --- |
| 64 | 2,144 | 255 | 961 | 64 |
| 128 | 8,384 | 511 | 2,177 | 128 |
| 256 | 33,152 | 1,023 | 4,865 | 256 |

The audit infers event visits from the implementation's restart rule and the verified replies. It counts tree probes directly, including failing leaves. For these powers of two each query with a rejection visits the root and two children at each level. The final capacity visits the root alone. A probe, a node construction and an event visit have different costs. The table excludes sorting, dictionary operations, allocation, integer size and copying. It gives no timing comparison.

## When to keep the sweep

Consider 128 identical events with zero service and arrival 129 at capacities 0 through 128. The sweep reads 128 events once and shares the same rejection tuple throughout. The tree visits all 255 nodes for each capacity, giving 32,895 probes and duplicating the rejection lists. A practical hybrid could leave interval sharing intact and build a block index only after several long replays with sparse rejections. For a run with known reset boundaries, skip only blocks inside the run. A certified block contains no failed decision, so skipping it cannot omit a future rejection checkpoint. The audit checks the standalone tree. The hybrid remains a proposal.

## Verification

`audit.py` takes the original module and the proposed module in that order. A separate reference spends remaining line width, searches for the next trail point from the most recently retained point, and tracks unused queue capacity. It compares complete ordered replies, including duplicate queries and nested integer and tuple types. All queue cases also check the tree.

The small cases enumerate widths from a three-value alphabet through length five, trails over three points through length six and queues over seven events through length four. Each sequence has two query batches. Additional cases exercise empty input, oversized boxes, repeated points, large integers, equality at a boundary and jumps across several saved thresholds. Another test adds capacities above existing service boundaries. This changes which resets the sweep can certify while the answers for earlier queries must remain fixed. Selected answers are checked again after intervening calls in reverse order.

All 8,674 batches agreed, covering 734 layouts, 2,193 trails and 5,747 queues. All 30 retained batches also passed the later checks. These finite tests leave longer histories and other input alphabets unverified.
