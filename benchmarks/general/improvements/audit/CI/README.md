# A dense refresh can discard enough evidence for the next decision

A dashboard asks whether at least two devices qualify. Both leading traces qualify, so the answer is yes. One trace changes and the dashboard now asks whether at least one device qualifies. Even without knowing the edited index, a single replacement can remove at most one success. The earlier answer settles the new question.

The deferred-write implementation already uses this principle for saved scores. Its binary full-refresh path returns a Boolean without retaining the constraint implied by that Boolean. When every position is unresolved, the internal interval remains zero through the row count. A later query can send the search back through the same rows in a different order.

## A family with an unbounded cost per missed deduction

Use N rows with N at least five. Each cycle begins with a complete replacement in increasing index order. Only the first two rows qualify. Both are short. The other N − 2 are long. Ask for two successes, then replace the second qualifying row with a long failure and ask for one. The mirror case exchanges successes and failures and asks for N − 1 and then N successes. Both answers in the mirror case are false.

The dense scan inspects the two short leading rows. The next decision is one witness away from an endpoint. The unresolved dictionary still contains all N positions. Replacing index one leaves its insertion position unchanged. Taking entries from the end now visits every long row before the short, decisive row at index zero. All entries have been removed by then, so another cycle behaves the same way.

In dispatch, the long rows have L jobs. A failing row misses only the final deadline. In sensor data, the long traces have L consecutive differences, all exactly 79 or 80. Each short row has one job or difference. The row count alone understates the cost.

| Per cycle | Row probes | Jobs or adjacent differences |
| --- | --- | --- |
| Direct scan | 3 | 3 |
| Submitted decision routine | N + 2 | 3 + (N − 1)L |
| With the earlier proof available | 2 | 2 |

All paths still receive N + 1 replacement pairs per cycle. The sensor scorer also slices each probed trace. The counts exclude copying, dictionary management and all work outside scoring. The gap in scoring can grow with L even at fixed N. It does not imply an elapsed-time ratio.

## Keep the constraint without saving individual scores

Keep two scalar bounds A and B in addition to the implementation's existing state. Start with the global minimum and maximum. Before each decision, widen the interval by the number of writes times the maximum change of one contribution, then clip to the global range. This is valid even if all writes hit one position. If the target is at most A, return true. If it exceeds B, return false. In either case keep the edits for the existing deferred replay path.

After any answer to an integer target t, raise A to at least t on success or lower B to at most t − 1 on failure. These inequalities follow from the Boolean answer itself. They remain valid when the scorer keeps no individual contributions. The extra interval takes constant space and a constant number of integer operations per frame. It cannot identify a witness or avoid all rescans, and unnecessary bound updates can cost more than scoring cheap rows.

The audit models this change with a second pass. Using only replies from strictly earlier frames, it substitutes the global minimum or one above the global maximum for an already proved threshold. This forces the existing routine to defer those writes. It keeps the same edit batches and checks the entire resulting answer tuple. This is an offline validation of the guard. No implementation under review was edited.

The same argument applies to a count of stocked warehouses when each event updates one warehouse. A single event that reallocates inventory across several warehouses requires a bound covering all affected contributions.

## Verification

Run audit.py with Python 3.10 or later and pass the original trial.py followed by improved.py. The independent reference recomputes every total. It minimizes line counts over possible final breaks, checks a cumulative release-time bound for schedules, and sums neighboring differences for traces. With positive widths, extending the first line as far as possible leaves a suffix that needs no more lines than an earlier cut would. This makes the minimum line count a reference for greedy wrapping. For dispatch, each release imposes a lower bound on the accumulated delay relative to running continuously from zero. The maximum of those bounds so far and zero gives exactly the delay under earliest starts.

The checks passed on 31,083 histories with 68,003 decisions, including 51 saved answer tuples checked again after later calls. They require a plain tuple of plain Booleans in frame order. The suite exhausts 28,224 two-frame histories on two binary rows, including repeated writes, and every binary dense outcome vector through seven positions across all distinct threshold regions. Other cases cover short paragraph fits, empty collections, very large integers, deferred overwrites, incomplete coverage by dense batches and changes on either side of the saved prefix.

For N = 32 and L = 512 over four cycles, each direction of both applications gave 136 submitted probes covering 63,500 jobs or adjacent differences. Direct scanning gave 12 probes covering 12 units. Replaying the additional proof gave eight probes covering eight units. These counts use the original scan and the submitted decision routine with counters around their own scoring callbacks. They count actual adjacent differences, excluding the direct sensor loop's initial comparison of a sample with itself.
