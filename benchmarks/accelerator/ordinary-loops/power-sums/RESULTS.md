# Exact sums far from zero

**All 24 targeted programs used a shortcut at size 200,000. In a running interpreter, the original functions took 37.76 to 62.62 times as long as creating an engine and calling it once.** Starting a new process with prepared bytecode reduced that to 1.34–1.40×. With an empty bytecode directory, none of the four passes reached the planned 1.10× threshold against ordinary Python. The independent specialists were faster overall at every boundary.

[Plan](PLAN.md) · [How the sums work](DERIVATION.md) · [Short account](SUMMARY.md) · [Timing tables](TABLES.md) · [Raw measurements](measurements) · [User guide](../../../../docs/loops.md)

## What changed

The previous [large examples](../small-calls/witnesses) include 22 that both 0.39 and 0.40 declined. A loop can start at a billion and take steps of one. Squaring the position then produces a constant of a billion squared when expressed relative to the first position. That exceeded the formula reader's coefficient limit. The program is still adding a polynomial.

In 0.41 a separate calculation handles some sums that the earlier reader cannot accept. It expands the charge over one or two independent ranges, limits the degree to twelve and the magnitude of each stored coefficient to 2,048 bits, then sums powers of the indices. Signed integer arithmetic is exact. The regular formula interface keeps its previous limits. The new calculation deliberately excludes filters, floor divisions, arbitrary functions of the index and dependencies on earlier terms.

The new method matched the known answers for **all 22** previous misses. The other 156 kept their original calculation and answer. These 178 examples were known before development. The 24 [additional applications](applications) deliberately fit the arithmetic being tested. Neither set estimates how often an arbitrary program will benefit.

## What the timer includes

Each job compares an ordinary loop, 0.40 and 0.41 through `Accelerator().run_loop`, and a separately written specialist. The in-memory timer charges for constructing the engine, reading the source, deciding which calculation to use, performing it and returning the answer. Imports are ready. The timer restarts for each independent call. Verification runs outside the timed samples.

In the two process comparisons the timer starts before launching Python and stops after reading the printed answer and waiting for exit. Module imports, reading integer arguments from standard input and printing the result count. Installation, bytecode preparation, generating and encoding the arguments and checking the result do not. For prepared code another seed and a different size prime the bytecode directory. The empty directory stays empty. File pages can remain in memory in either experiment.

The comparison uses two passes per interpreter on one Apple Silicon Mac. Each job has three shuffled measurements per method. Pass two changes input seeds and reverses job and method order. Ratios divide sums of per-job medians within each pass. A win requires a ratio above 1.10 before rounding on both passes for that interpreter. The table shows the range across all four measurements of a given boundary. Ratios above one favour the new engine.

| Input size 200,000 | Plain / 0.41 | 0.40 / 0.41 | Specialist / 0.41 | Faster jobs vs plain |
| --- | ---: | ---: | ---: | ---: |
| After imports | 37.76–62.62× | 39.82–62.36× | 0.0040–0.0048× | 24 of 24 |
| Launch with empty bytecode | 0.99–1.08× | 1.19–1.23× | 0.76–0.80× | 9–20 of 24 |
| Launch with prepared bytecode | 1.34–1.40× | 1.43–1.45× | 0.85–0.87× | 24 of 24 |

A job is faster in the last column when its median is lower, even by less than 10%. On the second 3.13 pass with empty bytecode, the original functions won 15 of 24 jobs and took slightly less time in total. The worst individual ratio against ordinary Python was 0.831×, for [timing offsets](applications/D/workload.py). The fastest alternative overall at size 200,000 was the specialist, which already knows the formula. Its design time is unknown. All four tests compare the code as supplied.

**At size eight every function ran its original loop.** Ordinary calls averaged 1.2–1.3 µs after imports. The 0.41 engine averaged 157–190 µs. A large origin gives no assurance of a long loop, and the general analysis costs much more than eight additions. Running an ordinary short loop directly is the simplest way to avoid that cost.

## The very large inputs

For each of the 24 programs, generate a job at size 1,000,000,000,017. A grid uses approximately that many cells. With imports ready, the new engine averaged 403–445 µs per job across the four passes. The specialist averaged 1.68–1.98 µs. No ordinary loop or 0.40 fallback was run at this size. There is no measured speed ratio against either one. A separate correctness check also reaches size ten trillion.

For comparison, the maximum individual job median on any of those four passes was 975 µs for the general engine. A small number of expensive polynomial terms, and work to establish that the calculation is permitted, can matter more than the number of positions being summed.

## Checks and reproduction

Each program has an ordinary implementation, a separate small check and an independent specialist. [The application checker](check_powers.py) tests 1,560 small calls and 240 large calls in addition to the 178 older examples. It inspects both the wrapper and single-call decision before accepting a giant job. The optional verification path uses forward differences, independently of the monomial coefficients.

[The compatibility checker](check_cases.py) compares result types, values, changes to arguments and exception classes on 4,732 more calls. These include 474 [new boundary cases](cases), with cancellation, high degrees, invalid arguments, shifted coordinates and signed strides. The engine retained 620 earlier shortcuts, chose the new calculation 149 times and preserved 910 exceptions. Checks ran on CPython 3.10 through 3.15.

To verify the committed evidence run the first command after setting the directory below. For a separate timing run, use the last two commands with a fresh destination on each interpreter. Use 0.41.0 to compare the source checksums directly. The [0.40 planner and engine](../release040) and [0.41 arithmetic](../release041) share unchanged modules.

~~~sh
dir=benchmarks/accelerator/ordinary-loops/power-sums
python3 -IBS -bb "$dir/audit.py" verify
python3 -IBS -bb "$dir/measure.py" --turn 1 --dest /tmp/power-results
python3 -IBS -bb "$dir/measure.py" --turn 2 --dest /tmp/power-results
~~~

The archived runs use CPython 3.13.18 and 3.15.3. The audit checks source fingerprints, workloads, arguments, arithmetic choices, expected results and the 2,304 ordinary-size calls, 4,608 launches and 576 giant calls. It rebuilds [the tables](TABLES.md) from the archived samples. Elapsed time depends on the machine and its load.
