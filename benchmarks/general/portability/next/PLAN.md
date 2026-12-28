# Complete-batch callbacks after the portability study

The [original protocol](../PLAN.md) tested online reuse. This follow-up gives the same complete inputs to all methods and tests two different opportunities. READ can verify whether a proposed grouping is safe before sharing any results. FIND can index the requests and stream the rows once. Include separate fixed controls for the grouping gate, projection cost and native loop overhead. The original panel informed these choices and remains a known comparison. The fresh panel tests the frozen choices separately.

## Enrollment

Keep the original roster, code, eligibility, ordinary and adverse jobs and seeds 930311 and 149213 unchanged. Publish the new sources, this plan and a hash-only fresh enrollment before opening the new applications. The fresh panel has 99 slots A through CU with the original mapping, READ on odd one-based positions and FIND on even ones. Use seeds 80729981 and 632945381 in that order, ordinary then adverse per seed. Record every missing or rejected slot and every reason. After reviewing validity, any adjudicated enrollment changes must use a separate manifest, retaining the old one. Freeze the final roster before timing. Never replace a job or discard a valid loss. New and original panels must stay separate. No selection using either panel's new clocks.

Use the same exact integer tuple contract and size limits as the original protocol. Functions are deterministic and observe values. READ can observe a row only by valid plain integer indices, including negatives. FIND may use the whole row. All temporary state belongs to one call. Return one ordered plain tuple with the original exact scalar types, including the first position for a FIND hit and −1 for absence.

The only change in fresh inputs is the presence split. Ordinary FIND at one-based positions divisible by four must have every requested key present. Other ordinary FIND jobs and all adverse FIND jobs require at least one absent key, as in the original protocol. Keep duplicate projected keys and at least two distinct requests. Neither new main method relies on these promises. The [work analysis](BOUNDS.md) separates the effects of granting them.

## Eight fixed methods

Retain the original trial's Direct, Simple, General and Special implementations and bindings from the pinned parent trial. General still uses the unmodified CL and CE classes. Each of the four additions has one binding per interface.

| Method | READ | FIND |
|---|---|---|
| Direct | Map the supplied function | Scan afresh per request |
| Simple | Whole-row functools.cache | Eager earliest-position table |
| General | Original CL bounded read traces | Original CE TwoTouch |
| Special | Application's own full batch | Application's own full batch |
| Bulk | Always propose first-row groups | Build complete reverse-order index |
| Next | Python grouping with two cost gates | Only pending requested keys, stop on completion |
| FlatC | C loop calling the function on every tuple | C request table with full scan |
| Native | C grouping, gates and singleton bypass | C request table, stop on completion |

For READ, first trace the actual reads of one row. No fields means a constant answer. Bulk builds exact groups using those columns. Every other representative is evaluated through a proxy. Reuse only if that representative needed no further field. When the test fails, retain its answer for that row and directly evaluate the other members. Next abandons grouping when more than 24 signatures occur in the first 32 rows or when distinct signatures exceed one eighth of all rows. Native abandons it above 18 in the first 24 or as soon as the distinct count exceeds one third of all rows. Abandonment keeps the first reply. C evaluates singleton groups directly. The thresholds are fixed cost guesses. They offer no correctness shortcut.

For FIND, Bulk zips the reversed projections with descending indices, leaving the earliest position after each overwrite. Next tracks only unresolved requests in a set. Native and FlatC use a bounded open-addressed table for at most 96 requested integers, with a pointer per request preserving order and duplicates. Python integer hashes select a probe sequence. Only exact equality establishes a hit. No narrowing of the integer keys is needed. Native and Next stop only after the last distinct key was actually found, so a single absent request forces a full scan. No method uses the job label as a hint.

## Clock and validation

Use one machine, standard GIL CPython 3.13 and 3.15, PYTHONHASHSEED=280173 and sequential runs. For each job and method reset all data, count no imports or function binding, copy each row into a fresh tuple and copy the request tuple using the original harness. Collect generation zero before the clock. Start immediately before the bound batch call and stop immediately after return. Include construction, all projections, validation internal to an algorithm, output formation and synchronous release of disposable state. Retain the entire ordered output through the stop. Exclude generation, input copying, oracle comparisons, instrumentation and disposal of that returned tuple. Use perf_counter_ns and store every duration.

Exclude one warmup per method. Rotate offsets 0, 1, 7, 2, 6, 3, 5, 4 through the eight method indices in table order. Sort starts and warmup by separate hashes of the job key. Each method appears once per position and each ordered pair once as neighbors. Report the median using the exact sum of both middle durations as twice the median.

The direct READ oracle also checks indexed-proxy execution. FIND builds a reverse-order position map. Compare ASCII value literals with the parent's exact tuple and type checks after every call. Untimed instrumentation checks the new callback counts against a separate predictive model. The specialist can avoid the callback and has no generic count. Counts and full answer digests are recomputed on verification. Replay additionally executes every method with a supplied local build and checks all new call counts. A disagreement stops the run, including one from any optimizer on a valid job. Report such failures without changing algorithm or removing the job for that reason.

## Reporting

Report each panel, interpreter, family and profile separately. Show every paired median, including losses. For Best take the smaller of Direct and Simple on the given job, a comparison with hindsight. Divide control median by method median. Above one favors the method. Show geometric means, extrema, summed medians and strict wins, ties, losses and applications winning both seeds. Show the main methods against Special and Native against FlatC to distinguish the effect of the native loop. Callback floors and conditional savings are work diagnostics only. Seeds and profiles can be related and the two runtimes use the same jobs. The generated workloads do not establish a universal speedup or population win rate.
