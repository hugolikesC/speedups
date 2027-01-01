# Selecting a portable finite-event implementation

The previous [convergence experiment](../PLAN.md) tested whether a short suffix could determine the final state of an event history. This follow-up compares portable C implementations across the same operation. A strong general control interleaves independent histories, which can reduce the time spent waiting for a dependent lookup without proving convergence.

Fix the following protocol before timing. Separate development from confirmation. Do not choose an algorithm per application.

## Scope and freeze

* The 99 existing generators in `../CODE/workload.py` supply the entire development panel. Use seed **928637** once per program. Use none of the earlier recorded durations. All 99 are required.
* Positions T through AZ supply 33 candidate C sources under `kernels/CODE/kernel.c`. Positions A through S and BA through CU supply 66 new application sources under `applications/CODE/workload.py`. Confirmation seeds are **745777** and **590989**. Visible checks also use 1 and 2.
* Freeze common source identities, every development source, kernel identities, held application identities, explicit rejections and missing slots in `sources.json`. Open held sources as bytes only for SHA-256 at this step. The development runner and its report do not open those files. Document the decision in `selection.json` and publish it before opening any held application. Keep that same decision on both confirmation builds.
* Require a separate review and differential checks of native code before allowing execution. Exclude audited defects by `--reject CODE=reason` only at freeze. A rejected kernel is never linked. Preserve every reason. No exclusion by observed cost is permitted. A later native disagreement stops the run. Preserve any defect record, failing sources, manifest and audit evidence. A new freeze requires a documented reason and a separate fresh study directory. A change after unsealing compromises the held test and requires explicit disclosure.

## Operation and checks

Use the [original contract](../PLAN.md). Each row `table[event]` maps every state to its successor. A history is an initial state and an event byte string in chronological order. Return exactly one plain integer per history as an ordered tuple. Empty histories preserve their start. Require 1–256 states and event codes, at most 128 histories, 65,536 events per history and 262,144 total. Generated jobs have at least eight histories and 32,768 events.

Run a checked preflight before measurement, then regenerate and match it on the measuring build before any timing. Each generator must produce one repeatable case per seed. Require one fixed printable ASCII label of 1–80 characters, the same transition table across tested seeds and distinct histories on different seeds. Store all expected final states, the dimensions, constant-map counts and a length-delimited input hash.

For the oracle, start with the identity on all states. Traverse events backwards. Given the current suffix map F and preceding event e, replace F by the map taking s to F(table[e][s]). Python's `bytes.translate` carries out this composition. Pad to 256 entries with zero where needed. Valid state indices stay below the true state count, so the padding cannot affect the answer. The individual starting state first enters the calculation after the full composition. A history is constant when every valid input maps to the same output. The oracle makes no convergence shortcut.

Validate exact answer type, count, order and values for every method. For held applications check all four seeds plus alternate valid histories, including an empty batch, all starting states, every event code, repeated and reversed batches and a maximum-size batch. Register malformed or changing data as `changed input failure` and a failed application solver as `special failure` with its phase. Leave missing and rejected slots visible. Do not measure a failed slot. Any mismatch after the register is fixed stops recording.

## Methods

| Method | Work |
| --- | --- |
| Direct | [Parent C](../convergence.c) follows every event in chronological order |
| Reset | Parent C finds the last constant event if present, then follows its suffix |
| Converge | Parent C searches for a certified common suffix with bounded work and exact fallback |
| Plain4 | [C control](control.c) handles groups of four independent histories in lockstep to the shortest length, then finishes each remaining tail |
| Submitted codes | Eligible portable C sources, all in development and only the locked winner during confirmation |
| Special | The new application's own checked Python call on the same immutable inputs, in confirmation only |

Compile each candidate and Plain4 as a separate translation unit under the same ABI. Link all eligible objects in assignment order on each build. Use CPython's configured C compiler and `-O3 -std=c11 -DNDEBUG -fPIC -Wall -Wextra`. No profile training, generated algorithm variants, architecture flags or cross-call indexes. The first three controls retain the parent's direct access to the validated Python objects. Plain4 and submissions pay for the new pointer, start and length arrays and return buffer. The test includes this interface cost.

## Timing and selection

Use a single arm64 Darwin host, GIL CPython 3.13 for development and 3.13 and 3.15 for confirmation. Keep automatic GC enabled, `PYTHONHASHSEED=280173`, one process at a time. Run jobs in assignment order, and confirmation seeds in listed order per application. Use a fresh copy of immutable inputs for each call, preserving aliases among byte strings. Explicitly collect before a job and collect generation zero before a measured call. Both collections and copying occur outside the clock.

Each `perf_counter_ns` interval covers one complete batch. Create the original validator ticket, call the method including setup and output allocation, and release the ticket before stopping. Special receives the validated raw inputs. Keep every answer alive through the job and check it again at the end. Exclude imports, compilation, generator execution, oracle, explicit collections, input preparation, binding, answer checks, reporting and final answer release.

Warm once in method order and exclude that pass. For m active development methods including the four controls, score m rounds. Use the first m terms of 0, 1, −1, 2, −2, … modulo m, with every cyclic additive offset. Relabel methods and shuffle rounds separately by sorting SHA-256 keys derived from the job. Every method visits every position once. At odd m this does not balance every pair of neighbors. In confirmation use six methods and twelve rounds, adding a second square by exchanging labels 0 and 1 before the job shuffle. Each method occupies each position twice, every directed neighbor pair occurs twice and each relative order six times.

Compute twice the median as the sum of the two middle sorted observations, repeating the central one when m is odd. Minimize the exact product of these doubled medians over the 99 development jobs among eligible submissions. The product weights each job equally on a logarithmic scale. Break exact ties in assignment order. Keep the complete ranking, integer products and source, preflight and timing identities in the decision. There is no override for an individual build, workload or later outcome.

## Confirmation

For each seed and build separately divide control median by Locked median. **Best** takes the minimum of all five control medians on that job. Also report each control, **Prior** for the first three, and **Native** for all four compiled controls. A strict application win requires all four Best ratios above one. A large result also requires the two ratios on each build to multiply to at least four, equivalent to a geometric mean of at least 2×. Use exact integers or fractions before rounding.

Show the full assignment denominator and eligible count, matched sums, ratio of sums, equal-job geometric means, extremes, strict wins, ties and losses. Separate tables with and without a constant event as a descriptive split. Report all four Best ratios per application. The trials share a bounded finite-state model, one machine and synthetic inputs. They cannot establish speedups for arbitrary software, streaming intermediate outputs or other architectures.
