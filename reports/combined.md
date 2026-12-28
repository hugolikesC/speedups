# One accelerator for different kinds of repeated work

A shop gets four orders for products A, B, C and A. Three stock lookups suffice. The two orders for A have distinct positions in the ranking but share a calculation. When only C changes, the shop needs one new lookup. The two leading positions change from 0 and 3 to 2 and 0 on the next scan. If the same report comes in again, it needs none. Run `python3 -m speedups demo` with the [wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.19.0) to see the full replies and call counts. None of those counts tells us whether the shop saved time.

## How the pieces fit

The [accelerator](../docs/accelerator.md) lets a caller express a calculation with ordinary Python functions. A watched calculation records which fields it reads. Changing a field invalidates the answers that used it. A later step can share work again when different inputs give the same intermediate value. The program can return the results, rank the original positions or encode an entire reply. A failed call must leave the last committed fields intact.

Some savings need a promise from the caller. A translation table can replace a loop over bytes if the transformation works for every byte. A dense product table needs a known set of valid IDs. The integer engine needs specific types and a fixed set of editable fields. Supplying a few example orders cannot establish these facts. The [review of 99 specialists](../benchmarks/accelerator/transfer/README.md) found 21 proposals that might work with the original inputs alone, 33 needing another guarantee and 45 tied to particular problem structure.

The [planner](../docs/streams.md) compares ways to run a complete independent job, starting with the same fields each time. Give it your existing function as `baseline=` and it must beat that implementation on training examples to select an alternative. An unknown group uses your function. Save choices for later runs with the same contract. For a continuing stream of changes, keep one program alive so its previous work survives.

## Where the comparisons changed our decision

On ordinary inputs in the [integer test](../benchmarks/accelerator/integers/RESULTS.md), the native engine beat direct evaluation in 87 of 99 applications across both seeds and interpreters. Its total time was less than half the direct time. Only five applications consistently beat the strongest control including a specialist. On adverse inputs the native route took 13–14% longer in total than direct evaluation.

The [byte study](../benchmarks/accelerator/domains/RESULTS.md) tells a similar story. Translating whole blocks beat a Python loop by about 24 times in aggregate. Against the better of that loop and lazy reuse the advantage fell to about 3.3–3.6 times. The tailored code won all 14 comparisons. These ratios come from different programs and controls. Multiplying them would count the same work more than once.

In the [paired planner trial](../benchmarks/accelerator/baseline/SUMMARY.md), existing functions won every first four-job cycle when we included setup. Once trained, the planner saved 7.82–8.61% of total time over those functions on 20 portable jobs. Only label cleanup recovered its setup on its own workload. The three applications eligible for the native integer test saved 13.40–17.60% together after training. The experiments used generated inputs on one arm64 Mac. Both Python versions and training orders shared data.

## What to try on a new application

Start with the [two-job example](../examples/payback.md). Replace the original function, prepare a plan on representative jobs and check complete answers on other inputs. Include a case where most data changes. Decide how often this mix will repeat. If the savings cannot cover the cost of trying the plan, keep the original callable. The [evidence guide](../benchmarks/accelerator/INDEX.md) lists the other comparisons, including where a promising idea slowed down a real implementation.
