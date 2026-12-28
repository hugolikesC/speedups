# Sharing one computation across ordered requests

Three dispatch plans score depots on the same road network. The first considers sites 0 through 13, the second 5 through 22 and the third 11 through 26. Each plan assigns its own weights to destinations. At site 11, all three need the same shortest-path distances. Run the search once, let each plan score the result, then discard the distances.

If each plan runs to completion, a small cache may evict site 11 before the next plan needs it. Keeping every distance vector takes more space. Another option is to interleave the plans.

## Merge the next requests

The scheduler in `experiment.py` uses a multiway merge. Each job supplies a starting key, an exclusive stop, private state and a step function. Track each job's next key. Compute the value for the smallest pending key once. Advance every job waiting for it, including consecutive requests for the same key. Each step updates its job's state and chooses the next key. Reaching or passing the stop ends that job. A section header lets each edition of a manual skip records for other audiences. An image preview can use the contrast in a tile to decide how far to jump.

Each job sees its original sequence of keys and values. If keys within each job never decrease, every live key after a round is strictly larger than the one just served. With sharing active, this proves one load per distinct requested key. No future requests need to be known. Final answers come back in the order the jobs were supplied.

The jobs must be available together. Keys and stops are plain nonnegative integers below 2⁶³. Each key must map to an immutable value on a fixed snapshot. Steps must be independent and deterministic. All calls must succeed and each job must terminate. Observable side effects or reliance on the identity of a loaded object can make sharing incorrect.

## Work and overhead

The demonstration compares complete answers and each job's visit order across six methods starting cold. In the dispatch example, direct loops made 48 searches and 3,888 edge visits. The merge made 27 searches and 2,187 edge visits. All 48 scoring steps still ran. Keeping the eight most recently used vectors in the direct loops still took 48 searches. Full memoization needed 27 searches and retained 27 vectors.

Three manual editions required 99 JSON decodes in direct loops and 45 with the merge. Three previews required 87 tile scans directly and 43 with the merge. These are observations on generated inputs. The guarantee concerns distinct keys, so the amount of work saved depends on how much the requests overlap.

There is no warm-up or cache between calls. The scheduler considers batches of two to four jobs. It uses at most 12 key comparisons to check for overlapping ranges. Other batch sizes and failed checks take the direct path. Sharing needs two short lists for keys and states, a minimum search and a pass over the jobs each round. The scheduler holds one loaded value at a time. Job state, loader workspace and outputs still need memory.

Merging the dispatch jobs raised the number of key comparisons from 51 to 266. Saved loads must cover those checks, state updates and any cost of converting loops to callbacks. Overlapping ranges can hide disjoint requests. Three jobs starting at 0, 1 and 2 and advancing by three shared none of their 36 loads. Key comparisons rose from 39 to 296. For 32 visits in opposite directions, the merge needed 31 loads and a full cache needed 16.

## From keys to ranges

The programs in `trial.py` ask about overlapping intervals. When summaries of adjacent pieces can be joined in order, two scans can extend outward from a shared interval, stopping at each requested boundary. The programs compute busy and finish times for a machine, measure line lengths around text edits and find the largest pressure drop from an earlier peak. The adverse case uses short, disjoint excerpts to test the cost of finding out that there is no overlap to exploit.
