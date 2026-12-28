# Using shared intervals to skip unchanged pipeline decisions

Consider a layout engine with 96 widgets. One widget changes its column count when the viewport reaches 800 pixels. The next breakpoint is at 808. Resizing from 801 to 805 leaves every column count unchanged. If width matters only through these comparisons and other inputs stay fixed, one interval check covers all 96 widgets. Any width from 800 through 807 qualifies.

## Recording the decisions

Each independent pipeline starts with a classifier. It reads integer inputs and produces a key for a fixed sequence of stages. The engine saves the key and the final result. It also records which classifiers read each input and which values would preserve their observations.

A successful test for a value below 808 permits integers through 807. A failed test for a value below 800 permits integers from 800 onward. Intersect the restrictions from repeated reads. Reading the exact integer permits only that value. Intersect the individual readers’ intervals again to get one interval for the input.

When all prior observations agree, deterministic code chooses the same next branch, input, and cutoff. Applying that argument in read order covers decisions whose thresholds depend on earlier observations.

## Repair after an edit

An edit inside the shared interval skips the reader list. Outside it, check individual intervals and rebuild the shared interval from readers that still pass. Queue classifiers whose tests fail. After applying the batch, rerun each queued classifier once in pipeline order. Install its new dependencies and tighten the intervals it touches. Only a changed key requires running the later stages.

Suppose a build rule switches from one configuration field to another. Both currently hold 2. The build plan can stay unchanged, but the engine must track the new field or it could miss the next edit. The old field can keep an unnecessarily narrow interval until a miss triggers repair. This can cause an extra check without allowing an incorrect answer.

## Costs in a synthetic pricing example

In `experiment.py`, 96 pipelines each have 16 stages. Setup required 96 classifier calls, 1,536 stage calls and 288 reader links. Across 64 subsequent updates, checking each reader separately took 6,144 visits. The shared interval accepted 60 of 64 edits, leaving 384 visits. Both methods made four classifier calls and 64 stage calls. Reusing equal keys accounts for the reduction from 98,304 stage calls with full recomputation.

The 5,760 avoided visits must pay for 64 shared checks, 288 extra interval intersections during setup and 392 extra intersections during updates. In a separate sweep, each of 64 edits crossed one threshold. The shared method needed 6,464 intersections against 192 for individual checks. These counts describe specific inputs. They assign no relative cost to a visit and an intersection.

## Conditions for reuse

Inputs occupy fixed slots. Each atomic batch identifies every changed slot once. Full snapshots require a separate comparison to find edits. Callbacks must be pure, deterministic and non-reentrant. Only classifiers can read changing inputs, using the tracked operations. Equal keys must be interchangeable downstream. Results are immutable. The index stores one interval per active dependency and one per input. Maintenance includes sorting affected pipelines and copying a reference per pipeline into a new ordered result tuple whenever a key changes.

## Other uses

The programs in `trial.py` cache whole answers for intervals of a single request value. They wrap controls into rows at a chosen width, admit jobs in priority order whenever they fit the remaining budget, and find minimum hop counts under a delay limit on each link. A fourth workload spreads budgets across a different queue’s full range to challenge reuse. On a miss, the program must run the solver and record its comparisons. Frequent misses can leave little opportunity to recover that cost.
