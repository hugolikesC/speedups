# Sharing one decoded page across independent reads

**Verdict — a niche optimization with a tight work bound.** When two to four jobs each request items in one direction, they can share a single live result even if their directions differ and are unknown. The scheduler needs at most five more loads than the best possible one-payload interleaving. On eight archive inputs, a fused scan given the directions matched or beat its load count seven times. The evidence measures work, with no claim about elapsed time.

## What changed

The earlier method always selects the least next key. If several jobs start on different pages and walk backwards, the lowest one can run to completion before the next one starts. This can lose every opportunity to share.

`together(load, jobs)` begins in ascending order. At each selected key it loads once and consumes all matching requests, including consecutive repeats. On each job's first move to a different live key, a decrease parks **only its next address**. Other jobs keep running. When the first pass empties, the scheduler drains the parked jobs by greatest next key. No trial call or history is needed. A later change of direction can hurt sharing, but cannot alter a reply.

Supply a fixed sequence of `(first, stop, initial_state, advance)` records. The reference loop performs `key, state = advance(key, load(key), state)` while `key < stop`. Keys and stops are plain integers in `[0, 2**63)`. A backwards loop can finish by returning its stop. Each loop must terminate without exceptions. Loading is pure on a fixed snapshot. Each advance has private state, treats the value as immutable and releases it after use. Intermediate identity and cross-job callback order must be irrelevant. Answers retain input order, including every visit within each job. Other batch sizes use direct execution.

```python
from independent import together

rows = (4, 7, 2)
forward = (0, 3, 0, lambda k, v, s: (k + 1, 10*s + v))
backward = (2, 3, 0, lambda k, v, s: (k - 1 if k else 3, 10*s + v))
assert together(rows.__getitem__, (forward, backward)) == (472, 274)
```

## Why five extra loads suffice

Compare schedules that must serve each visit in order from a single current opaque payload. Switching keys discards the previous result. Even a schedule with full knowledge of the future has to pay for each load. This comparison excludes stored answers to future visits, partial evaluation of unseen visits and caches of multiple payloads.

Collapse adjacent repeats for counting. Let `a` jobs ascend and `b` descend, assigning empty and constant streams to the ascending group. Let `A` and `B` be the respective sets of keys. Let `F` contain the descending jobs' first keys and `T` contain their remaining keys.

* The first pass loads exactly `|A ∪ F|` items and the second exactly `|T|`. Each pass advances in sorted order. If `b > 0` the largest key in `B` cannot occur in `T`. The total is at most `|A| + |B| + b − 1`. With no descending jobs it is exactly `|A|`.
* A schedule can save a load against `|A| + |B|` only by serving both groups at a shared key in one visit to that key. Charge each such saving to an ascending and a descending job needing that key. A pair cannot be charged for two distinct keys because it needs them in opposite orders. The optimum is at least `|A| + |B| − ab`.
* The excess is therefore at most `ab + max(0, b − 1)`. For at most four jobs this is at most five. The bound concerns load count. If a single page costs much more than all others, one extra load can be decisive.

For `(1,3) (2,4) (6,5,4,3) (5,2,1)` the two passes load `1 2 3 4 5 6` then `5 4 3 2 1`. An optimal schedule loads `6 5 2 1 4 3`. Six distinct keys force at least six loads. This establishes the gap of five for this policy only.

## Transfer to a compressed telemetry archive

Run `python3 -B independent.py` with Python 3.10 or later. The deterministic generator packs four channels of 64 samples into each 256-byte page. Independent readers scan a channel's history forward or backwards, taking smaller steps after a high reading. The test compares every returned page number, sum and peak with an independent uncompressed walk, then checks saved replies again after subsequent inputs. Seeds and compressed byte counts are printed. Compressed sizes may vary with the compression library.

`fixed` uses the original minimum rule. `reverse` starts with the maximum given a known descending traversal. `sweep` groups jobs by their declared direction, then scans each group in that order. It skips decoding unrequested pages. `memo` uses an initially empty full cache in ordinary job order. Each paired entry gives **loads / key tests**. The last column gives memo loads alone.

| Case | Direct | Fixed | Split | Sweep | Memo |
|---|---:|---:|---:|---:|---:|
| tiny | 12 / 16 | 7 / 90 | 6 / 87 | 6 / 39 | 6 |
| forward | 241 / 245 | 126 / 1500 | 126 / 1502 | 126 / 792 | 126 |
| backfill | 241 / 245 | 241 / 2420 | 133 / 1562 | 131 / 792 | 131 |
| sparse | 34 / 38 | 17 / 214 | 17 / 216 | 17 / 3113 | 17 |
| interlaced | 128 / 132 | 128 / 1290 | 128 / 1292 | 128 / 643 | 128 |
| opposing | 128 / 130 | 127 / 770 | 127 / 772 | 128 / 130 | 64 |
| decoy | 185 / 189 | 64 / 892 | 64 / 898 | 64 / 374 | 64 |
| mixed | 191 / 195 | 190 / 1912 | 67 / 934 | 66 / 386 | 64 |

## What the counts mean

The mixed case uses an endpoint check and three overlapping reverse scans. Splitting reduced decoded bytes from 48,640 to 17,152 compared with the fixed rule. The best possible one-payload schedule takes 65 loads. One job needs 0 before 63 and another needs 63 before 0, so one endpoint has to repeat. Reading 0 then 63 through 0 suffices. Supplying direction metadata lets the fused sweep use 66 loads.

The decoy case starts with a two-page reverse job followed by three forward scans. On the all-reverse backfill, choosing the maximum from the start takes 131 loads and 1,540 key tests. The known-direction sweep takes the same 131 loads with 792 tests. In the sparse case the jobs jump 96 pages at a time. Sweeping empty positions raises key tests to 3,113 versus 216 for splitting.

Let `m` be the job count, `R` the total visits, `D` the sum of per-job counts of consecutive equal-key runs, `U` the loads and `P` the passes. Direct loops do `R + m` key tests. The split count is

`m + D + m(U + P) + mU + R + E`

These terms charge initial and subsequent stop tests, extreme-key selection including the last check in each pass, slot inspections, run checks, and `E ≤ m` direction tests. The fixed modes use one pass and pay two initial interval comparisons in these cases. Splitting omits that filter because downward moves can leave the initial range. The executable reports the extra comparisons beyond one pass, flags read, and parked jobs separately.

* Splitting initializes three length-`m` lists for heads, states and flags. A fourth is allocated only for the second pass. It writes `R` states, `D` heads, one flag per direction test and one saved address per parked job. For the mixed case, four flag reads classify all four jobs and three next addresses are saved.
* The sweep uses `m` supplied direction signs and groups job indices once. Mixed signs add a scatter back to input order. A group of `g > 1` jobs spanning `L` positions adds `g − 1 + gL` key tests to its visits. Singleton groups run directly. The sweep tests whether a load is needed at each visit.
* Memo makes `R` lookups, inserts one entry per distinct page and clears them all after the batch. It uses the direct loop's key tests plus the table operations. The mixed case needs 191 lookups and 64 resident payloads, or 16,384 decoded bytes. Other methods keep just one 256-byte payload. Weak references check that the previous page view is released before another load. Object headers, decompressor scratch, input data and required outputs are separate.
* Every method still advances `R` times, sums and finds the maximum of 64 samples per visit, and builds every reply. Diagnostic traces, checkers and input generation are outside the schedulers. Key comparisons exclude boolean branches, indexing, allocations and hash table internals. Reuse pays only when the skipped loads outweigh all extra dispatch, state and setup costs.

## Where the idea loses

On interlaced residues no two jobs need the same page. Direct execution avoids 1,160 extra key tests. Two opposite traversals over 64 pages require at least 127 loads with one payload, even though a full cache needs 64. Use direct execution for cheap or disjoint jobs, and consider a full memo when memory permits.

Changing direction within a job can defeat the guarantee. Let `T` run from `n−1` down through 2. Give the scheduler `(1,0)`, then a job reading 2 followed by `T`, then a job reading `T`. The second job's initial jump hides a reverse scan. Splitting loads `2n−2` times versus `n+1` for the original order. At `n=64` that is 126 versus 65. Both return the correct replies.

The executable checks 4,344 short batches with repeats and changes of direction, four sizes of this adverse family, and all 27,378 multisets of two to four nonempty strict monotone streams over four keys. A bounded offline search tries each exposed head and consumes every matching stream. That can only help, since serving an available visit now leaves fewer constraints later. It also checks every permutation of the six-key tight example. Sorted merging, loop fusion, memoization and the shortest common supersequence recurrence are established ideas. No novelty claim is intended.
