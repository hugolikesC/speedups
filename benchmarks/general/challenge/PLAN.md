# A fresh four-way challenge

## Scope and selection

Use all 99 target positions from [the original screen](../PLAN.md). One separately written rival challenges the original Direct, Strong and Optimized methods at each available position. Authors of the proposals designed the applications and adverse conditions. Rival authors knew the program they challenged. The **implementation** is independent. The underlying applications are shared. This design tests whether a proposal survives a stronger comparison and a change of input. It cannot show that a method generalizes to unseen programs.

Visible development uses seeds 1 and 2. The earlier screen used 361091 and 724763. Use **582461 and 917533** only after freezing this challenge. Each seed gives three ordinary jobs and one adverse job per target. No selection by earlier performance. No dropping or replacing hard applications.

Freeze the executable sources and this plan together before recording. Include every target slot, even when one or both submissions are missing. A code always identifies the target program. The generator and the first three functions live in `../programs/CODE/trial.py`. The rival at `CODE/competitor.py` exports `competitor(payload)`. No rival may carry state across invocations or use prior answers, seed recognition or properties derived solely from test generators. Disclosure of an application-specific shortcut matters when judging transfer. Conformance beyond the executable checks requires source review.

## Cost boundary and correctness

Reuse the original value contract, generation interface, literal size limits and fresh-copy procedure in [trial.py](../trial.py). Each method receives its own fresh immutable input with explicit sharing preserved within the call. Content and exact types matter. Object identity is outside the contract. Time one entire function call, including detection, construction, data-dependent preparation, computation, output construction and release of local scratch. Keep the full answer live when stopping the clock. Imports, generator execution, input copying, collection of generation zero before each call, validation and releasing the returned objects are outside. Ordinary interpreter and cyclic GC effects during the call remain. Release of unreachable cycles before the clock stops is not guaranteed.

Direct on the warm pass supplies the reference. Compare strict full literals of all returned values, including every position and type. Check the argument after each call, the original payload and all retained replies at the end of each job. Equal answers establish agreement on these inputs. An error shared by all implementations can remain undetected.

Start one process per target and interpreter. Use regular GIL-enabled CPython 3.13 and 3.15 on one arm64 Mac with PYTHONHASHSEED=280173 and GC enabled. The unscored pass runs Direct, Strong, Rival and Optimized. Then use two independently relabeled four-row Williams squares, each with shuffled row order derived from the job name. In each square, every method occupies each position once and each ordered pair occurs once in adjacent positions within a row. Use eight observations per method. Record the order and raw nanoseconds. Very short calls and system load can obscure effects.

## What counts

For each job, take the median nanoseconds for each method. The principal ratio divides the smallest of the Direct, Strong and Rival medians by the Optimized median on the same job. Above one favors Optimized. Compute the geometric mean of the six ordinary ratios separately for each interpreter. Keep both adverse ratios separate. Repeat the calculations using only Direct and Strong as references **on these same new jobs** to isolate the effect of adding Rival.

Apply all of the following gates on both interpreters.

* The ordinary geometric mean is at least 2.
* Each ordinary ratio exceeds 1.
* Each adverse ratio is at least 0.5.
* The median of the six ordinary fastest-reference medians is at least 50 microseconds.

Use twice-medians and exact rational products. Test the product against 64 before extracting any sixth root. Rank by the lower of the two ordinary geometric means, then by target label. Retain all qualifying results. No rounding affects qualification. With many comparisons this is exploratory screening. Independent applications remain necessary for any broader interpretation.

## Failure register

A disagreement or exception invalidates that job immediately. Keep the input identity and a bounded diagnostic, discard partial clock readings and continue with remaining jobs. A failure loading a submission or preparing the target is recorded at target level. Missing recordings, unsubmitted pairs, any failed job or a discrepancy in labels, inputs or outputs between versions excludes the entire target from ranking. Show all such targets in the report. Never fall back to the smaller comparison for an incomplete target. A killed process can leave a missing record. Investigate it separately.

Reject malformed or duplicate evidence and changes to frozen sources. A checksum detects ordinary file drift. It cannot certify the execution environment or authenticate timestamps. No independent speed claim follows from a rank alone.
