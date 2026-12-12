# Can one policy speed up many kinds of work?

[Short report](SUMMARY.md) · [All comparisons and times](RESULTS.md) · [Resampling results](intervals.json)

**Later stress tests** found [slowdowns above 50×](../map-stress/SUMMARY.md) with deliberately difficult keys. These two candidates are experimental. The original observations below are unchanged.

This experiment asks whether a single policy can choose when to share work across **unfamiliar batches of pure functions**. The answer has to include what that policy costs on tiny, unique and changing inputs. This is a narrower test than accelerating arbitrary programs. The [previous sealed test](../holdout2/REPORT.md) motivated the design.

## Plan fixed before measuring the entries

Eight independent implementations compete with the existing [version 0.6 selector](../../speedups/adaptive.py). Nine separate contributors each supply three generated workloads. They have the interfaces and broad application areas, with no access to the competing implementations during design. Contributors use the same project, local hardware and model family. This is an internal blind comparison, not external replication. Participants work in separate directories. Hashes pin the submitted source before joint testing. The algorithm authors can use the already public tests for development.

* **Selection set.** Six sets of three cases, 18 total. Select the automatic method with the highest geometric mean of the ratio below. Break exact ties by method name.
* **Final set.** Three sets of three additional cases, nine total. Record the selected name before opening this set. No retuning or substitutions from the final results. Report all competitors so the cost of selecting the wrong one is visible.
* **Baselines.** Direct mapping, full dictionary grouping, a cache, and a fixed one-pass dictionary. Every call starts empty. For a projected key the cache baseline memoizes the first representative of each key inside the batch. This allows unhashable items.
* **Primary ratio.** For each case take the lowest median time of the four fixed policies and divide by the automatic policy's median time. Higher is better. Choosing the best baseline separately on each case gives it hindsight. Use equal weight per case in the geometric mean.
* **Other views.** Compare with plain mapping, show every case, large wins and losses, worst slowdown, actual calls and the sum of the case medians. This last value represents one particular mix. It is not a jointly timed program. Report a second run on a different seed separately, without changing the original selection.
* **Timing.** Use two warmup rounds and one complete randomized rotation of the methods per case. The number of measured rounds equals four fixed controls plus the number of eligible automatic methods, up to 13 rounds. Each method occupies each position once. Use fresh inputs, a monotonic nanosecond clock, and include per-batch setup, calls, result materialization and work counters. Exclude generating the data, importing modules and checking results. Compare numbers from the same run. Small differences can reflect timing noise.
* **Correctness.** Compare against direct results and independently count calls on a separate audit pass. Run an additional correctness suite with adversarial inputs. A failing method is ineligible. Identify failures and keep their original source. A later correction must be reported separately. Never rank a wrong answer on speed.

## What a candidate may do

The interface is `run(fn, items, key=None) -> (answers, calls)`. Input is a finite list. The result is an ordered list, and the count is the number of actual evaluations. The operation must be deterministic, with immutable or safely shareable answers. An equal dictionary key must guarantee interchangeable results. A key function must be pure, stable and defined for all inputs. By default the item is the key.

A candidate must evaluate the first occurrence of each key, use original inputs in order and evaluate at most once per position. It may inspect keys without computing answers. It cannot mutate inputs, keep state across calls, use multiple threads, inspect the function implementation or dispatch on the benchmark identity. A failed call must propagate an error, including protection against silently truncating a batch on `StopIteration`. All code uses the Python standard library.

These constraints deliberately exclude side effects and workloads where correctness depends on fresh object identities. Even a method that wins every case here could lose elsewhere.

The [independent contract audit](S/README.md) checks output identity requirements, order of actual evaluations and error handling. Its self-test includes deliberately broken policies. Run `python3 -B benchmarks/universal/S/check.py` from the repository root.

## Sealed workloads

The [source digests](seals.json) fix all nine sets of generated workloads and the independent statistical analysis before any joint execution. The random seeds and hash seed are recorded there too. The automatic reference uses the [preserved 0.6 implementation](../holdout2/frozen/speedups/adaptive.py). Later versions of the installable package can change without altering the reference.

One additional contributor designed a separate test using the contents of an [earlier source tree](https://github.com/hugolikesC/speedups/commit/e28835cc2b0d0aa1d36b77d0e83bac28f60967a6). Its digest is also recorded in advance. It supplements the generated tests and does not affect method selection.

The [independent statistics implementation](R/README.md) distinguishes the best fixed method for the full mix from the best method for each individual case. It also estimates how much results can vary when resampling timing rounds within each case. This uncertainty measure describes this set of cases on one host.

## Frozen implementations

All eight submitted methods and the [earlier selector](../holdout2/frozen/speedups/adaptive.py) passed the [eligibility checks](eligibility.json). Each method saw 247 batches including 73 with exceptions. The [four controls](baselines.py) passed the same checks. Passing this suite is necessary for entry. It cannot prove correctness for arbitrary user functions.

* [A · Weigh the work a cache can save](A/README.md) · [Source](A/candidate.py)
* [B · Reusing answers in a fresh batch](B/README.md) · [Source](B/candidate.py)
* [C · Switching between direct calls and reuse within a batch](C/README.md) · [Source](C/candidate.py)
* [D · One-pass dictionary reuse](D/README.md) · [Source](D/candidate.py)
* [E · Adaptive reuse within a batch](E/README.md) · [Source](E/candidate.py)
* [F · Exact reuse in an ordered batch](F/README.md) · [Source](F/candidate.py)
* [G · Selective reuse in a fresh batch](G/README.md) · [Source](G/candidate.py)
* [H · Selective reuse in a fresh batch](H/README.md) · [Source](H/candidate.py)

## Selection workloads

* [I · Editing and search batches](I/README.md) · [Source](I/cases.py)
* [J · Numerical batches with partial reuse](J/README.md) · [Source](J/cases.py)
* [K · Reuse across fresh record batches](K/README.md) · [Source](K/cases.py)
* [L · Same repeat rate, different cost](L/README.md) · [Source](L/cases.py)
* [M · Tab labels, monthly visits and carton quotes](M/README.md) · [Source](M/cases.py)
* [N · Offline catalogue operations with shifting demand](N/README.md) · [Source](N/cases.py)

The [manifest](sources.json) pins implementations, cases, eligibility, statistics and measurement code. The selection runner uses only the six groups listed above. The [original commit](https://github.com/hugolikesC/speedups/commit/0b2d1527adc47cf147214b211e70ccd388e7fe55) records the decision before the final cases were opened.

~~~sh
python3 -B benchmarks/universal/check.py
PYTHONHASHSEED=280173 python3 -B benchmarks/universal/eligibility.py
PYTHONHASHSEED=280173 python3 -B benchmarks/universal/compare.py --split selection > local.json
python3 -B benchmarks/universal/compare.py --report local.json
python3 -B benchmarks/universal/analyze.py local.json
~~~

Use `--repeat` on the measurement command for the second seed. All timing comparisons are between methods from a single run. Recreating the timings requires no dependencies outside Python. To keep outputs separate, use a new local filename.

## Decision before the final cases

The [choice](selected.json) is **method E**. It had the largest product of case speed ratios in the [primary selection run](selection.json). Its geometric mean ratio was 0.9958× against the fastest fixed method for each case, and 1.6795× against direct execution. E beat direct execution on 14 of 18 cases and the fastest fixed method on four. F was close at 0.988× against the best method per case. These are the batches used to make the choice. Performance on further batches is a separate question.

~~~sh
python3 -B benchmarks/universal/analyze.py benchmarks/universal/selection.json
~~~

## Final cases and source operations

* [O · Geometry batches](O/README.md) · [Source](O/cases.py)
* [P · Three batches of local work](P/README.md) · [Source](P/cases.py)
* [Q · In-memory logs, icons and manifests](Q/README.md) · [Source](Q/cases.py)

On nine new batches, E won eight comparisons against direct execution on each seed. Six wins per run exceeded 10%. The sum of medians decreased from 9.386 to 4.146 ms, then from 9.542 to 4.075 ms. The strongest fixed policy across the entire mix was one-pass reuse on each seed, with totals of 4.711 and 4.692 ms. Choosing the best fixed method afresh for each case gave 4.027 and 3.995 ms. Against this last comparison, E won only twice per run.

The [extra source test](real_cases.py) used a consecutive 192-file span from a fixed [source revision](https://github.com/hugolikesC/speedups/commit/e28835cc2b0d0aa1d36b77d0e83bac28f60967a6) per seed. Windows can overlap. There is no artificial repetition. We check four operations on previously extracted records. The timed methods exclude reading, tokenizing, window selection and preparing inputs. Counting and digesting files and rendering lines both took longer with E. Splitting identifier words and parsing import statements were faster. On this set, always caching had a lower sum of medians than E in both runs.

| Set | First run | Second run |
|---|---|---|
| Selection | [18 batches](selection.json) | [18 batches](selection-repeat.json) |
| Final | [9 batches](final.json) | [9 batches](final-repeat.json) |
| Source | [4 operations](real.json) | [4 operations](real-repeat.json) |

Use Python 3.10 or newer at the repository root. Only repeating the source measurement needs Git and the named commit to be available locally. The scripts use the original recorded decision. Repeating a comparison on different hardware does not change that decision.

~~~sh
PYTHONHASHSEED=280173 python3 -B benchmarks/universal/compare.py --split final > final-local.json
python3 -B benchmarks/universal/analyze.py final-local.json
PYTHONHASHSEED=280173 python3 -B benchmarks/universal/real.py > source-local.json
python3 -B benchmarks/universal/real.py --report source-local.json
~~~

Rebuild the tables and the resampling statistics from all six saved runs without a Git checkout. The statistics command also compares every policy with a separate implementation.

~~~sh
python3 -B benchmarks/universal/evidence.py
python3 -B benchmarks/universal/evidence.py --intervals
~~~

## Subsequent audit of the fixed cache

A [later test](../confirmation/Q/README.md) found that a callback defining its own `cache_info` can interfere with the original fixed cache's bookkeeping. Two one-item examples give an incorrect call count or an exception. The original files are preserved here to reproduce the measurements. Use the [revised control](../confirmation/cached.py) to test callbacks whose attributes may collide. The earlier workload data do not establish any such collision.
