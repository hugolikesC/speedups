# Does the packaged ranking rule beat one fixed choice?

The [earlier ranking experiment](../frontier/RESULTS.md) motivated a size and prefix rule. Fix the rule and this protocol before commissioning the applications. Use the installed Apple Silicon wheels of Speedups Lab 0.23.0 on CPython 3.13.18 and 3.15.3. **Automatic must reach 1.10× against the fastest fixed control on the natural requests on each build.** A result on another panel cannot rescue a miss. Keep losses and do not retune the cutoff.

## What the caller asks for

Obtain 99 new synthetic applications labelled A through CU in spreadsheet order. Each exposes `TITLE`, `make(n, seed)`, `primary(row)`, `secondary(row)` and `limit(n)`. The application supplies an exact tuple of 4,096 exact tuple rows. The keys are deterministic, pure, total, safe to skip and homogeneous exact built-in integers, strings or bytes per key. An application must expose at least one plain field. A function consisting of a bare `return row[i]` with an undecorated single parameter and a literal nonnegative integer index declares such a field. Use the [previous syntax check](../frontier/driver.py) only when preparing the input. The accelerator never examines callback source.

Return a plain tuple of the original objects ordered by the primary key, then secondary key, then input position. A positive limit selects that many rows, including the earliest rows on complete ties. None requests all rows. Prepare three separate panels with zero-based application number `j`.

| Panel | Seed | Requested rows | Purpose |
| --- | ---: | --- | --- |
| Natural | 618021 + j | Application limit from 1 through 4,096, or None | Primary |
| First 16 | 618121 + j | 16 | Descriptive |
| Full | 618221 + j | All | Descriptive |

The last two panels use different generated rows in the same domains. They are neither new applications nor paired changes of limit on identical rows. All panels test one size. The study cannot establish the best size threshold for smaller inputs.

## Seven methods

- **Automatic** is the bound `Accelerator.from_bundled().rank_columns` method. It takes declared column numbers where possible. For at least 256 rows and either no limit or a limit strictly above one quarter of the input, it constructs any field getters and calls the bundled grouping engine. Otherwise it uses the bundled column engine. Routing and internal getter construction count.
- **Columns** calls `speedups.columns.rank_columns_bundled` with the same numbers and callbacks. It always uses the column engine.
- **Getters** calls `speedups.order.rank_bundled` with `operator.itemgetter` in place of declared fields, prepared outside the timer. This gives the fixed grouping method the benefit of already having the getters.
- **Chains** calls `rank_bundled` with the two original callbacks.
- **Simple** uses a ready combined `itemgetter(i, j)` if both fields are plain. Otherwise a ready function combines the getter and computed key. Use `heapq.nsmallest` for a proper prefix and `sorted` for a full request, returning a tuple.
- **Buckets** uses the [Python dictionary control](../ties/controls.py) with the two original callbacks and resolves only relevant ties.
- **Pairs** uses the [eager Python control](../ties/controls.py) with the original callbacks, then truncates.

All six controls are eligible. The fastest fixed control has the smallest sum of 99 within-job medians on that panel and build. Also show the zero-cost hindsight choice of the quicker of Columns and Getters independently per job. It uses timings unavailable before that call.

## Lock and verification

Check installed Python and C sources against the checkout. Register the three loaded extension images and interpreter before timing. Check the grouping and fused modules against their 0.22.0 fingerprints. The column engine uses the [same C source](../frontier/engine/frontier.c) as the earlier experiment, built for distribution with a macOS 11 minimum. Register that wheel binary separately.

Freeze sources, application seeds, limits, column declarations, row and key fingerprints, the complete reference positions and the method schedule. Positions are packed as little-endian unsigned 16-bit integers and encoded in base64. The reference orders positions by both original keys and input position. In separate untimed rehearsals, compare every returned object by identity, verify field values against the original callbacks and count callback use. Every nonempty request here needs one primary key per row. Selective methods need one secondary key per member of each tied primary group intersecting the result, including contenders past the cutoff. Check counts on callbacks, with a second callback-only pass for direct field access. No claim about the number of machine loads is implied.

## Timing and reporting

Use one dedicated timing process per build with ordinary garbage collection enabled. Load the methods, modules and accelerator in advance. Visit applications in label order, Natural first, then First 16, then Full. Run no pilot calls in that process. Number the jobs from zero across the three panels. Shuffle the seven names in the order above with `random.Random(417030 + job_number)`. Use all seven cyclic rotations followed by all seven rotations of the reversed order. Each method occupies each position twice per job. Keep all 14 observations.

Measure one invocation with `perf_counter_ns` immediately before and after the call. Include method-specific work and the complete tuple. Exclude interpreter and module startup, installation, instance creation, generating input, binding methods, declaring fields, preparing control getters, checking the output and releasing it. Check tuple type, multiplicity, length and exact identity in order on every invocation. This gives 29,106 measured calls per build. Disclose interruptions. No trimming or replacement of slow observations.

Compare sums of unrounded job medians, dividing each baseline by Automatic. Report per-job medians, wins, ties, losses and the weakest ratio in each comparison. A ratio above one favors Automatic. The thresholds are descriptive and must hold before rounding. These designed tasks on a single Mac cannot establish a universal speedup or measure full process launch.
