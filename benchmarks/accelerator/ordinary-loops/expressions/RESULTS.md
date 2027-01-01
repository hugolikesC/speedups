# First use of generator sums, changing quantities and remainders

[Guide](../../../../docs/loops.md) · [First plan](PLAN.md) · [Remainder plan](../remainders/PLAN.md) · [Wider check](BROADER.md) · [All timings and individual losses](TABLES.md) · [Raw measurements](measurements)

With 0.36 the wrapper can add some ordinary generator sums and a sequence of charges that depend on changing quantities. It can also use a remainder to choose when to add a charge or how much to add. The first call includes recognising the source and checking the arguments. No previous answer or translated expression is needed.

## Time from launch to exit

For the largest inputs the wrapper won each of 384 comparisons of per-job medians. They represent 48 intentionally suitable examples at two input seeds, on two Python versions, with and without saved bytecode. Each was compared with the original function. Even the smallest of those individual ratios was 1.245×. The same setup cost made the tiny examples slower overall in every environment.

| Workload | Plain / new, empty bytecode | Plain / new, saved bytecode | Plain / new, imports available |
| --- | ---: | ---: | ---: |
| Generators and counters, large | 1.69–1.81× | 2.46–2.76× | 131.38–204.58× |
| Remainders, large | 1.37–1.47× | 1.91–2.08× | 99.64–152.45× |
| Generators and counters, medium | 1.07–1.10× | 1.22–1.31× | 32.44–46.27× |
| Remainders, medium | 1.01–1.04× | 1.11–1.23× | 16.28–37.27× |

The ranges above cover both passes on CPython 3.13.18 and 3.15.3. Large means 1,000,000 terms, or a 1,600 × 1,200 grid. Medium means 200,000 terms or 640 × 480. The first group contains three grid questions. For small inputs we used eight terms or 3 × 4. The original loop ran inside the wrapper for all small jobs. Every medium and large job took a shortcut. We required a 1.10× ratio on both passes in an environment before calling a gain. Only the saved bytecode launches cleared that rule at medium size.

## What happened on a wider range of tasks?

Use the [previous 24 varied programs](../broader/RESULTS.md) as a check on what we missed. This comparison uses known examples in an existing interpreter. Only 3 of 24 functions at 100,000 positions qualified on the first inputs and 4 on the second. Version 0.35 had qualified 1 and 2 respectively. Two additional functions now take a shortcut on each input set.

The ordinary functions took 1.102× to 1.154× as long in total. With 64 positions the wrapper still had to run all the original functions. The extra time per first attempt fell from 167–185 µs to 54–59 µs. On the 20 or 21 longer applications neither version could shorten, the new wrapper was within 1.1% of the original functions in aggregate. The small difference changed sign between runs. One source of savings is the early check for names other than the built-in range and sum, which can avoid reading the file altogether.

## Measurement details

Each targeted job had three shuffled blocks of the original and a newly wrapped function. The second seed reversed job and method order. Launches included Python startup, input processing, importing the wrapper when needed, writing the answer and process exit. In-memory times include creating the wrapper before each call, with imports available. The varied set used seven blocks of three methods and had no process launches. Together we checked 6,912 process launches and 7,488 in-memory calls. Results were checked outside the clock. File pages could remain in memory. Installation, scenario creation and user time to add an opt-in decorator were excluded. These measurements describe one Apple Silicon Mac. Changes of a few percent can be noise.

The [compatibility checks](check_forms.py) cover 685 generator and counter cases and 1,111 remainder cases, including 308 expected exceptions between them. Repeating them with the small-input threshold set to zero exercises more of the translations. Separately, 1,344 application checks compare the direct result with independent code, the wrapper and the verifying accelerator. We ran the checks under CPython 3.10 through 3.15. [The package tests](../../../../tests/test_loop_forms.py) also use closed sums for very large inputs, check all six remainder comparisons and exercise fallback after changing a built-in or a generator's code.

## Reproduce

Use the checkout for [0.36.0](https://github.com/hugolikesC/speedups/releases/tag/v0.36.0) and start at the root. The audit reconstructs jobs, routes, ordering and answers, validates the source hashes and recomputes the tables. Re-running measurements writes separate files and requires a new destination. Numerical timings will differ.

~~~sh
study=benchmarks/accelerator/ordinary-loops/expressions
python3 -IBS -bb "$study/check_forms.py"
python3 -IBS -bb "$study/audit.py" verify
for pass in 1 2; do
  for py in python3.13 python3.15; do
    "$py" -IBS -bb "$study/measure.py" --turn "$pass" --dest new-loop-measurements
    "$py" -IBS -bb "$study/varied.py" --turn "$pass" --dest new-loop-measurements
  done
done
~~~
