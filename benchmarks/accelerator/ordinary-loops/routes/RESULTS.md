# Four more ways to skip a long loop

**On 24 targeted functions with the size parameter set to a million, the original Python functions took 2.45× to 4.16× as long from launch as creating and using a wrapper.** In 24 differently written examples the range was 2.32× to 4.05×. A fresh launch includes interpreter startup, input and output. With imports already available, recognising the loop and calling it once could be much faster. For eight positions it was always cheaper in aggregate to call the original.

[Timing tables](TABLES.md) · [Method and reproduction steps](METHOD.md) · [Every timed sample](measurements) · [Using the wrapper](../../../../docs/loops.md) · [Original plan](PLAN.md)

## What changed

The wrapper recognises four families. Each collection contains six functions per family. Each new calculation uses the actual arguments, with no stored answer or training pass.

| Question | Calculation | Example |
| --- | --- | --- |
| When do two timetables meet? | Find the first common event and the spacing of subsequent matches. | [Telescope slots](applications/D/workload.py) |
| How much does a run of labels cost? | Count complete cycles and partial digits separately for each place. | [Digit weights](applications/BH/workload.py) |
| How far does a vehicle travel along a fixed route? | Find a repeating path and total the whole cycles. Inspect the tables every call. | [Departure charges](applications/BJ/workload.py) |
| When does a price change inside the calculation? | Sum the two possible polynomial charges over the intervals where each applies. | [Print commission](applications/BY/workload.py) |

## What the caller paid

Each cell gives the lowest and highest ratios over two input seeds and CPython 3.13 and 3.15 on one Apple Silicon Mac. Divide the sum of ordinary per-job medians by the sum for the wrapper. Values above one favor the wrapper. Empty and prepared describe the bytecode directory, with operating-system file pages potentially warm. In-memory timing includes reading the source and creating a wrapper each time.

| Collection | Size | Launch, empty | Launch, prepared | In memory |
| --- | ---: | ---: | ---: | ---: |
| Targeted | 8 | 0.938–0.949× | 0.910–0.956× | 0.0023–0.0025× |
| Targeted | 200,000 | 1.20–1.29× | 1.55–1.59× | 72.87–86.75× |
| Targeted | 1,000,000 | 2.45–2.85× | 4.02–4.16× | 327.21–401.59× |
| Alternatives | 8 | 0.927–0.939× | 0.931–0.969× | 0.0022–0.0026× |
| Alternatives | 200,000 | 1.18–1.21× | 1.40–1.53× | 35.01–39.47× |
| Alternatives | 1,000,000 | 2.32–2.66× | 3.65–4.05× | 59.19–68.60× |

At 200,000 and one million, both collections passed the 1.10× threshold on both passes in every setting. At 200,000, the number of alternative programs that won from launch with an empty bytecode directory ranged from 14 to 18 of 24. An aggregate win can conceal individual losses. At eight positions, on all four interpreter and seed combinations, the ordinary function won all 48 in-memory comparisons. Average time across the 48 medians was 0.68–0.71 µs for the plain call and 282–318 µs for wrapper creation and execution.

All 24 targeted functions and 23 of the alternatives took shortcuts at the larger sizes. The [exception](transfer/R/workload.py) counts events by traversing the second timetable. It still pays for recognition before running the ordinary loop. That single fallback helps explain the much smaller ratio for the second collection inside an existing process. Neither set is a random sample of Python programs.

## What transferred

In the [earlier varied programs](../broader/applications) at size 100,000 the previous release found shortcuts for three or four of 24 functions. The new one found seven or eight. It added one timetable, one digit calculation, one walk and one conditional price on both passes. The total time for plain functions was 1.30× to 1.38× as long as trying the new wrapper in a running process, with 13 to 18 individual wins. The worst individual ratio was 0.7084×. Both versions declined all 24 at size 64. The mean additional cost of trying the new version was 82–92 µs at that size, up from 56–63 µs. The new feature has a real cost.

Development drew on those older examples. A [new collection](../field/PLAN.md) asks a harder question. On both of its seeds at size 100,000 the [coverage check](../field/check.py) returned `original` for **all 24 programs** with both 0.36 and 0.37. For example, one route counts changes of rail, while the new shortcut expects a cost at a stop. The new programs include strings, lists, state changes and combinations of calculations. The wrapper is useful when the calculation matches. Check `loop_method` before expecting a benefit.

## Checks and limits

CPython 3.10 through 3.15 passed the [test suite for the new patterns](../../../../tests/test_loop_routes.py) and the [application checks](check_routes.py). There were 2,160 small checks across the two collections. Of 480 enormous inputs, 470 used a shortcut and agreed with a separate problem-specific reference and arithmetic verification. On the remaining ten, the wrapper reported a fallback. The enormous ordinary loops were never run.

The 48 sets of compatibility tests gave 1,364 calls including 297 exceptions. The normal cutoff used 328 shortcuts. With the cutoff reduced to zero for testing, 425 qualified. Result types, values, exception classes and input changes matched. These are finite checks. They cannot establish correctness on every possible Python function. Keep the original and compare against small inputs. A first call may still lose when setup outweighs the work.
