# Choosing a route for a complete stream

This study asks whether a tuned `Program.streams` plan repays its preparation cost against independently written Python. **The primary unit is one application, one interpreter and the first four held jobs together**, including plan setup and training sample generation. Keep all applications and outcomes. Compare against fixed package methods as a separate question. The inputs are synthetic and the complete job is available before dispatch.

## Work and contracts

Every job has eight frames. Each result is a tuple of eight complete answers. Map frames are tuples of items. Watched frames are pairs of items and an optional dictionary of absolute replacements. A new job always begins with the same fields. The portable engine is a default `Accelerator()`.

| Application | Positions per frame | Work and returned result | Explicit extra routes |
| --- | ---: | --- | --- |
| labels | 128 | Normalize store labels with NFKC, case fold and collapse whitespace | None |
| shipping | 192 | Read one of eight changing zone fees, add a weight charge and round tax in integer cents | Integers |
| restock | 192 | From stock, daily demand and eight changing coverage periods, rank pack deficits and return ten positions | Integers and Table 512 |
| events | 512 | Decode severity and event names from device codes | Table 64 |
| dashboard | 128 | Score capped load times priority, rank eight positions and emit each complete JSON object as UTF-8 bytes | Integers and Table 256 |

Stable descending ranks favor earlier positions. Integers requires a single integer transform after the score, integer inputs, fixed field names and integer states. Each declared table is total over every code from zero through size minus one, for every field state in the task. No eligibility depends on observed inputs.

Hand implements each task directly in Python. It inlines calculations, uses indexed rate tuples and stable `heapq.nlargest` where applicable, constructs the event and dashboard lookup tables once per job, and reuses a standard JSON encoder for the flat objects. It can assume valid input. The package performs its own runtime checks. A separate oracle evaluates the specified callbacks afresh, sorts by negative score and original index and uses `json.dumps` for complete objects.

## Inputs and grouping

Use seeds 8714319 and 62095817 for training and 32573461 and 97745083 for held jobs, each in local then churn order. The generator in [examples.py](examples.py) seeds each job separately by task, seed and load. Local jobs change about 4% of positions between frames. Local labels and shipping draw from 24 hot IDs. Restock uses distinct IDs and seven swaps with the outside pool on each local transition. Churn resamples the frame each time and can still have many repeated codes. Watched local jobs replace one field on odd frames indexed from zero. Churn replaces all fields after the initial frame.

One boolean rule applies to all jobs. Take the first and last item vectors and compare positions 0, floor(n/4), floor(n/2), floor(3n/4) and n−1. Group 1 requires equal widths and at least three equal positions. Only watched frames have width two at the outer level in this design. The rule uses no seed, task name, load label, callback evaluation or timing. It can mix workloads. In particular, a local restock training job falls in group 0. Keep that stream and the rule unchanged.

## Calibration and accounting

Time three operations separately with `perf_counter_ns` in a warmed process.

1. Bind the map or watched program, transform, optional rank and output, and stream specification.
2. Generate all four training jobs.
3. Call `jobs.tune(samples, group=group, min_gain=10, max_loss=20)`, including its own checking, comparisons, selection and warmup.

Candidate order is Reference, Configured, then enabled Integers and Table. Hand remains outside the learner. The pinned tuner uses one warm call per candidate on each sample and the default balanced 4, 6 or 4 scored rounds for two, three or four candidates. Within each group minimize summed sample medians. Alternatives need at least 10% aggregate gain and at most 20% loss on each sample, both relative to Reference. Equal totals keep the earlier method. Unknown groups fall back to Reference. Save all scored durations, internal elapsed time, decisions and the exact reusable profile. Internal elapsed time is already inside the outer tune cost.

Retain the live plan for the four held jobs. Compare Hand, `jobs.reference(job)`, `jobs(job)`, each enabled `jobs.run(name, job)`, and `plan.apply(job)`. Dispatch and the feature are included in Learned. All invocations own fresh job state. The public forced methods include route validation. The selector binds internal routes and can have different overhead.

Use a fresh deterministic recreation of the input for every call outside the held clock. Collect generation zero before each invocation and leave automatic garbage collection enabled. Include all frame processing, complete answers and immediate release of local program state. Hold the answer through the stop reading. Validate all answers and input fingerprints afterward. Exclude oracle work, receipt extraction, profile serialization, diagnostic route lookup and disposal of the returned answers. Source locking also computes held input and oracle hashes, which are never supplied to the learner.

Use one excluded warm call per arm, then a Williams square starting at offsets 0, 1, −1, 2, −2 and so on. Rotate over all arms and add the reversed square for odd widths. The resulting 4, 10 or 6 scored rounds for four, five or six arms balance positions and consecutive pairs. Deterministically permute labels, warm order and whole rows as specified in [protocol.py](protocol.py). Save every order and duration. No reruns for losing cases.

## Comparisons and limits

For a four-job cycle let H, L and F be sums of the per-job medians for Hand, Learned and Fixed. Fixed is the single package method with the lowest sum in hindsight, breaking ties in candidate order. Write B for bind cost and C for B plus generation and tuning.

- First-cycle ratios are H / (L + C) and (F + B) / (L + C). Ratios above one favor Learned.
- Project the first whole cycle count reaching parity as ceil(C / (H − L)) against Hand and ceil((C − B) / (F − L)) against Fixed. Report never when steady savings are nonpositive. A sensitivity column removes sample generation from C against Hand.
- Use doubled integer medians before rounding. Show every held median, route and loss, plus ratios of sums, equal-job geometric means, extremes and unrounded win, tie and loss counts separately by build, backend and load. Specialized comparisons use eligible jobs only.

Run portable first and optionally repeat the three integer-enabled tasks with only the native integer program extension. Separately report temporary compilation and engine loading, excluded from stream setup. Keep the two sections separate because execution order, prior imports and warming can differ. Exclude package loading, interpreter startup and configuring the shared accelerator. One setup observation and short repeated jobs give descriptive costs. Projected parity assumes unchanged future mixes and medians and gives no throughput guarantee.
