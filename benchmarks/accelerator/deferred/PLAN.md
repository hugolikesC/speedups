# Should delayed admission become the portable default?

## Decision fixed before measurement

Compare the proposed portable backend with the released portable integer engine at API commit `092902708e788fbc608a4e945f7914eee6a18569`. The default choice concerns the checked **auto** policy only. Keep the existing default unless **all** conditions below hold on **each** Python build.

1. All 18 applications and 42 comparisons complete with matching input, answer, schedule and work evidence across builds. Any exception, changed workload, missing member or disagreement blocks adoption.
2. Across the 18 ordinary streams at capacity 4,096, the sum of Deferred medians is at most 95% of the Eager sum. Across the 18 adverse streams at that capacity the Deferred sum is at most the Eager sum.
3. Deferred is strictly faster on more than half of the 36 ordinary and adverse comparisons at capacity 4,096.
4. On every comparison, including all six pressure repeats, the Deferred median is at most twice the paired Eager median.

Use exact integer comparisons of doubled medians, without rounding or outlier removal. The five percent margin is a practical hurdle and the factor of two is an explicit tolerance for individual losses. Neither is a statistical significance test. The two direct controls provide context. They do not change the decision. Passing would support a default on this panel, subject to further release review.

## Inputs

Use the application source, original oracle, ordinary direct control and Python package from that commit. Read the named files through `git archive` of the exact commit. The working package and application files play no part. Pin these archived bytes, the adjacent candidate and the local driver, report, test and plan files before execution. Keep the candidate byte-identical to the submitted checked backend.

Select fixed positions 3, 9, 14, 20, 25 and 31 within each 33-member family, counting from one in spreadsheet order. Use **708173521** for every generator. Run ordinary then adverse in each application, at capacity 4,096. Each marked slot subsequently repeats its exact ordinary payload with capacity 16 and its exact adverse payload with capacity 1.

| Family | Slots | Pressure slot |
|---|---|---|
| PLAIN | G, Y, AN, BF, BU, CM | G |
| WATCH | H, Z, AO, BG, BV, CN | AO |
| RANK | I, AA, AP, BH, BW, CO | BW |

Visit applications in the original spreadsheet order. The pressure repeats diagnose low budgets. They receive no extra weight in the primary sums or majority. Both the family designs and the AX idea are known. A new generator seed checks another draw from those designs. The comparison cannot establish transfer to independently designed programs. Traffic and capacity differ between the two pressure repeats, so compare each only with its own matched normal-budget stream.

Regenerate every input twice at admission. Apply the archived oracle’s original limits and checks, including 8–48 frames and 1,024–24,000 positions per stream. It recalculates both stages for every position and explicitly orders ranks by descending final score then ascending position. Record full payload and answer digests, counts, labels and widths. Require the same evidence at measurement. Preserve every failed slot and stage. A failure discards the affected application's partial times. Do not substitute other applications, seeds or methods.

## Complete methods

| Digit | Method | Work |
|---|---|---|
| 0 | Direct | Archived `controls.direct` operating on the validated payload |
| 1 | Checked | Released `Accelerator(strategy="direct", capacity=0)` integer program |
| 2 | Eager | Released `Accelerator(strategy="auto", capacity=C)` integer program |
| 3 | Deferred | The same auto configuration and checked public wrapper with the adjacent backend bound to the portable factory |

Each checked method runs a distinct in-memory copy of the identical archived Python sources. The candidate copy changes only the factory binding, before stream setup. No native engine or optional verification. Every pass constructs a new configuration, initial dictionary for watched tasks, ranking width where applicable and program. Each frame converts absolute replacements to a dictionary and returns every position or every requested rank. The comparison includes the candidate’s post-cache policy and small-k heap choice. It cannot isolate a single cause of observed differences.

## Recording and checking

Run one serial process per build on the same quiet arm64 Mac, regular GIL CPython 3.13 and 3.15 with automatic garbage collection and hash seed 280173. One full run has 42 jobs, 840 timed stream calls including warm-up, and at most 20,160,000 timed input positions. Actual cost depends on callback work.

For each job, permute the four labels and order of the rows 0132, 1203, 2310 and 3021 using fixed digests of the job and purpose. Use an independently permuted initial warm-up quartet. The four scored rows place each method in every position once and each ordered pair of distinct methods in neighboring positions once. Use the same orders on both builds.

Before each call reconstruct the tuple containers with the archived helper, preserving sharing and immutable leaves, then collect generation zero. Measure wall nanoseconds from method dispatch through full stream setup, all requests and changes, scoring, postprocessing, ranking, assembly of the complete reply and synchronous release of the program. Keep the answer live to the stop. Exclude archive access, module and method binding, generation, reference calculation, the caller’s input copy, explicit collection, checks and final reply disposal. Cycles may outlive a call. Automatic collection may run inside it.

Validate exact tuple and integer types, every ordered reply and unchanged inputs after each pass. In separate unclocked calls count both callbacks independently, compare every checked frame with reported work and verify the actual backend. Retain work totals and trace digests. These counts do not stand in for elapsed time. Replay recomputes deterministic evidence including all five orders without clocks. It cannot authenticate recorded durations.

Omit only the warm-up row from analysis. The two middle measured values sum to twice the median. Report the decision, both traffic categories on each build, each family, all low-capacity timings, individual medians and overheads. Ratios divide the named control median by the paired Deferred median. Values above one favor Deferred. Report cumulative times and individual comparisons separately.
