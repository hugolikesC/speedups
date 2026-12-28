# Resume at the first decision invalidated by a new parameter

A stream varies one nonnegative integer below 2**256 over fixed data. A certificate can establish that a previous answer still holds. When the answer does change, much of the computation that produced it may still be valid. This implementation keeps enough state to resume the last evaluated traversal at its first failed decision. It consumes queries in order, with no knowledge of later values.

## From intervals to checkpoints

The two-slot certified interval policy saves complete answers. The independent ordered interval directory adds a hot interval, fused line bounds, an inner sensor window and discovery-edge fees. This implementation uses those ideas together with checkpointing, rollback and sorted runs. Its additional state describes the decisions *inside* a traversal.

During a solve, intersect the allowed half-open parameter intervals of successive decisions. Save a checkpoint only when the intersection shrinks. Store the new bounds along with the cursor and output length from immediately **before** that decision. Start with a permanent record covering the whole domain.

For example, readings `(0, 0, 0, 3, 9, 12)` at tolerance 3 keep indices `(0, 4)`. The first two zeros after the initial sample impose no new restriction. Skipping 3 requires at least 3. Keeping 9 requires less than 9. The final skip adds nothing. At tolerance 2 both restrictions together fail, and removing only the last record still leaves a failed lower bound. Removing the record at index 3 gives the first place to resume. The new answer is `(0, 3, 4, 5)`.

The intersections are nested. For a new parameter the invalid checkpoints therefore form a suffix. After popping that suffix, all tests preceding its earliest checkpoint still agree, including tests that imposed no further restriction. Induction on those tests gives the same state at its saved cursor. Truncating the mutable output and resuming there preserves every decision of a fresh traversal. A complete-answer cache hit leaves the working traversal untouched. Every saved answer is immutable.

## Specializations

* **Line wrapping.** Prefix sums give the occupied width of each greedy line. One token always fits by convention. Check the second token directly and use binary search for longer lines. A multi-token line must still fit and the following token must still overflow. Resuming needs the first token of the affected line and the earlier line ends.
* **Sensor filtering.** The largest skipped distance and smallest kept distance bound the tolerance. Values inside the largest known skip radius need no distance calculation. The last retained index supplies the reference after rollback.
* **Fee-limited routes.** Breadth-first search preserves input order, including parallel arcs. Only edges to undiscovered vertices need decisions. A checkpoint holds the queue head, offset within its adjacency row and queue length. Removing the queue tail clears precisely the discoveries being undone. Parent and fee data for the surviving prefix remain valid. Rediscovery overwrites the fee before it can affect a reply.
* **Revision counts.** The answer for sorted timestamps is the upper insertion index, including ties. Constant and single-valued logs admit constant work per query. For ordinary scattered timestamps the implementation keeps the rival's mapped binary search. There is no long traversal to resume.

A route has two distinct proofs. Resuming the search requires agreement on its entire saved prefix. Reusing the answer only requires the selected path to remain first. Tightening down to its maximum discovery fee preserves its particular edges. Deleting other edges cannot introduce a shorter path or an earlier equal-length path in adjacency order. Unreachability survives any tightening.

When relaxing the limit, keep all earlier discovery decisions fixed up to the final source row. In that row, a newly admitted edge to a different vertex would need at least one extra hop to reach the goal. It cannot displace the winning edge. Earlier rejected parallel edges to the goal still cap the interval to preserve edge identity. If resuming inside a row, the previously tested portion keeps its conservative bound. This distinction permits a wider answer interval than the traversal itself can use.

## Lookup and costs

A hot hit appends one reference. Older answers occupy sorted runs, with up to 32 insertions in a small run before merging equal-sized runs in pairs. Lookup checks the predecessor by lower bound in each run. Overlapping certificates must have the same lower bound. In wrapping and filtering the answer determines every decision. In routing the proof preserves the exact winning edges, which determine the floor, or preserves unreachability with floor zero. For equal floors the largest upper bound sorts last. Thus a single predecessor per run suffices.

With M learned certificates, the directory stores O(M) entries and cold lookup takes O(log²(M + 2)) comparisons. Queries outside all learned bounds bypass that search. Each merge sorts two sorted runs. With linear merging, an entry participates in O(log(M + 2)) merge work over its lifetime. Keeping the directory costs more space than a fixed 16-entry cache.

Each new checkpoint is popped at most once. Queue removal can be charged to the corresponding discovery. Setup builds linear prefix sums for wrapping or linear vertex arrays for routing. Filtering needs no index. Each miss pays for the revisited suffix plus the complete new reply, including copying preserved indices or reconstructing the path. In the worst case a miss still visits every sample, every reachable edge or every line with a binary search per multi-token line. History can grow linearly in decisions. All working state is local to one job.

## Differential checks

The checker takes the original module and the independent rival module as its two arguments. It compares the five complete ordered replies with exact types. Separate diagnostic runs count individual readings fetched or adjacency entries examined, including repeated reads. These counts exclude indexing arithmetic, checkpoint writes, directory maintenance, path reconstruction and output copies.

| Stream | Unit | Direct | Strong | Two slots | Ordered directory | Rollback |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Sensor seed 1, 144 queries | Readings | 14,112 | 9,016 | 873 | 873 | 491 |
| Sensor seed 2, 144 queries | Readings | 14,112 | 9,310 | 485 | 485 | 131 |
| Route seed 1, 112 queries | Edges | 13,448 | 5,644 | 1,617 | 1,436 | 1,151 |
| Route seed 2, 112 queries | Edges | 13,900 | 4,715 | 1,417 | 1,234 | 859 |
| Late jump, 288 queries | Readings | 194,112 | 97,056 | 194,076 | 193,824 | 11,254 |
| Hub, 82 queries | Edges | 19,104 | 9,824 | 21,440 | 19,104 | 1,092 |
| Distractors, 85 queries | Edges | 6,970 | 6,806 | 7,872 | 6,724 | 82 |

The late jump follows 384 zeros with readings 1 through 288 and sweeps tolerances 144 through 287 twice. The first pass reads 672 samples, then 145 down to 3 per miss including the restored center. It pushes 431 checkpoints in total and pops 143. The second pass uses saved answers. For a flat prefix of length P and a rising tail of length 2m, this pattern reduces sample reads from order m(P + m) to order P + m². The hub puts 40 alternative exits after a 192-edge feeder. The distractors precede a direct goal edge in a single row.

The narrow-lines test starts with 144 tokens of width 500 and varies the line width from 1 through 129 twice. All 144 tokens remain singleton lines. The 59 distinct layouts require at least 8,496 prefix line decisions for a solver restarting from the first token. Rollback makes 144 such decisions once. Materializing 59 tuples still copies those 8,496 prefix entries.

A single ramp from 0 to 511 at tolerance 511 costs 512 readings and **511 checkpoint writes** for one kept index. The ordered directory reads 513 values with no undo log. This is a likely loss. Frequent changes at the first few decisions also leave little to salvage. These are work counts and bounds, with no elapsed performance claim.

An additional use is a warehouse allocation simulation with a varying delivery budget. Each order can use express shipping if spending so far plus the quoted charge fits the budget. Earlier choices can affect which warehouses still have stock. A checkpoint can retain spending and the position in an undo log of stock changes. A small budget adjustment can then preserve earlier assignments. This requires fixed order processing and restoration of every state variable that affects later choices.
