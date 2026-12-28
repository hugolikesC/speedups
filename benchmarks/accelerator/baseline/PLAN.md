# Paired test of a caller-supplied stream reference

The earlier [stream study](../streams/PLAN.md) motivates this follow-up. We already know its applications and results. This comparison uses fresh jobs from the same generators. It tests whether supplying a strong handwritten implementation changes whole-job choices and whether the caller does better than simply using that function. **The primary comparison is the first four held jobs including setup, Baseline against Hand**, separately by application, fit order, interpreter and backend. Keep all cases, ties and losses.

## Three live calls

- **Hand (H)** calls the unchanged application function directly on known valid inputs. It pays no framework, validation, training or dispatch costs.
- **Original (O)** calls a live tuned plan with the default stream reference. It recomputes scores and transforms at every requested position when the reference wins.
- **Baseline (B)** calls a separately tuned plan with `baseline=task.hand`. Its reference calls the exact Hand function on the complete job. The selector still pays for grouping and dispatch when it uses this function. This test assumes the caller has already written and checked that function.

Both planners use package commit `0702bf060d764d5d9f6bb4b10b764a713b09c354`. They offer the same other methods. The reference is replaced, without adding an extra candidate. Use the five [original tasks](../streams/examples.py) unchanged. Labels offers configured execution. Shipping adds integers. Restock adds integers and a 512-entry table. Events adds a 64-entry table. Dashboard adds integers and a 256-entry table. Keep complete tuples, eight frames, all edits, stable top positions and ranked UTF-8 JSON as applicable. The original integer and total-domain declarations still apply.

## Inputs and fits

Use training seeds 5194783 and 36229541, then held seeds 8434799 and 23067197, with local then churn for each seed. Freeze the generator, oracle, complete input and answer fingerprints, group values, protocol and package sources before measuring. The five-position first-to-last frame comparison is unchanged. Group 1 requires at least three matches. It needs the whole job, with no load label. In particular the first held local events job falls in group 0. Keep that assignment.

On each task run the following two pairs, always in the stated order.

1. **OB** fits Original then Baseline and compares both against Hand.
2. **BO** fits fresh Baseline then fresh Original and repeats the comparison against Hand.

Use identical data rebuilt separately for each fit and held invocation. Each plan pays once per pair for its own program binding, four calibration sample generations and complete `jobs.tune` call. Record those costs separately. Use one warmup inside calibration and the default balanced rounds of the pinned tuner, four rounds for two or four methods and six for three. In each group take the smallest sum of sample medians with at least 10% gain over that planner's reference and no individual sample over 20% slower. Keep earlier candidates on equal totals. Fall back to the reference if none qualify. Record both logs, choices, live routes and exact profiles. Check enabled methods against the independent per-position and full-sort oracle outside the setup clock. Only the calibration samples train either plan.

Two fit orders expose sensitivity to warming and order. They remain correlated repeats on the same inputs. Never select a preferred fit from these results. Report both, including all setup charges. This design cannot separate every cold import, interpreter specialization or background effect.

## Held execution

For each job and pair, run one excluded warm call per method followed by all six permutations of H, O and B. Deterministic SHA-256 ordering in [driver.py](driver.py) balances positions and ordered neighbors. Preserve raw warm and scored observations. With automatic garbage collection enabled, collect generation zero before each call. Time the bound call only with `perf_counter_ns`, retaining the complete return until the stop reading. Include live grouping, fresh job state, all frame computation, output and local state release. Exclude held input generation, diagnostic route lookup, receipt extraction, oracle comparisons and result disposal. Compare every result, exact type-sensitive fingerprint and input identity after stopping.

Run the portable section first, then optionally repeat shipping, restock and dashboard with only the native integer program enabled. Report build and load separately. Exclude both from the stream costs, together with interpreter startup and configuring the reused accelerator. Compare within sections. Use regular GIL CPython 3.13 and 3.15 on the same host with hash seed 591703.

## Reading the outcome

For each plan let C be its one-time charge and T its sum of four held medians. Hand has C = 0. The first-cycle cost is C + T. For projected repeated mixes the report gives **all** positive integer n for which C + nT is at most the corresponding comparator cost. A plan that starts cheaper can eventually lose if its steady work costs more. This projection assumes the same future costs and mix.

Use doubled integer medians for decisions, ties and break-even calculations. H/B, O/B and H/O divide the named costs, so a value above one favors the denominator. Show individual costs and all faster competitors to B, ratios of sums, equal-weight geometric means and unrounded win/tie/loss counts. First-use comparisons weight one four-job cycle per application. Steady comparisons weight individual jobs, also split by load. No statistical independence, production throughput or startup claim follows from these synthetic jobs.
