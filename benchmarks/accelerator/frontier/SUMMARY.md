# A fast first page and a costly delivery list

A stage crew needs 24 case labels. A book exchange network needs a complete delivery list. Both start with 4,096 records and two sorting rules. Columns ranked the crew’s cases over seven times as fast as Getters on both Python builds. For the exchanges, Columns took over three times as long.

## How a late arrival can still win

The [stage crew](new/DB.py) loads cases by setup time, then by delivery stop. Cases tied on both keep their scan order. Say the earliest 24 cases so far are due at 9 am. A scan for 10 am can safely drop out. Another 9 am case could go to the first stop. Dropping it just because the sheet is already full could leave off the right case.

For a request of at most a quarter of the input, the [engine](engine/README.md) keeps enough rows to fill the order and remembers every extra tie at the cutoff. It can drop the extras when that cutoff moves earlier. Columns lets the crew name the two tuple fields directly with `rank(rows, 0, 1, 24)`. Frontier uses the same compiled code with Python functions to read those fields. Both can compute more complex keys when needed.

## The test that counted

The [plan](PLAN.md) required Columns to reach 1.10× against the fastest of eight fixed general methods on each build. After the code and rules were fixed, the study commissioned 15 new synthetic applications. Each author chose how many rows to return and supplied at least one key that simply reads a field. We tested each at 64 and 4,096 rows. Getters led the controls on both builds. It uses the earlier Chains engine and builds Python’s `itemgetter` objects for those same fields during the timed call.

| All 30 new jobs | CPython 3.13.18 | CPython 3.15.3 |
| --- | --- | --- |
| Getters | 3.47419 ms | 3.87862 ms |
| Columns | 3.50810 ms | 3.52642 ms |
| Getters divided by Columns | 0.9903× | 1.0999× |

Columns missed the target on both builds. Even 1.0999× falls short. The tiny margin leaves the outcome of a repeat open. Columns beat Getters on 19 and 24 jobs respectively. A few expensive losses can outweigh many small wins.

An exploratory split after seeing the [results](RESULTS.md) shows how the workload mattered. At 4,096 rows, Columns beat Getters on all ten short requests on each build, at 2.3101× and 2.6191× overall. Against Radix, the fastest control for this subset, it won all ten at 1.9820× and 2.1369×.

On the five full lists, the ratios against Getters fell to 0.5922× and 0.6347×. The [book exchanges](new/DD.py) order every exchange by route, then by days of stock left. Columns took 1.2840 and 1.2845 ms against 0.3768 and 0.4056 ms for Getters. The applications differ in keys and input order too. This split cannot isolate the effect of list length.

## Which change helped?

On the new jobs, switching from Frontier to Columns yielded 1.4118× and 1.4516×. With Python key functions in both engines, Chains divided by Frontier came to 0.9577× and 1.0255×. Giving the engine field numbers accounted for much of the improvement. The [CY rule](../ties/updates/CY.json) picked Radix at 64 rows and Chains at 4,096. It lost to using Radix throughout on both builds.

A separate check asked for the first 16 of 4,096 on new inputs from 99 familiar generators. Columns beat Getters in all 99 jobs on both builds, at 1.2966× and 1.3620× overall. It beat the [dedicated Python specialists](../tie-specialists/README.md) in 76 and 74 cases. The specialists still won on total time at 23.20 and 24.11 ms against 24.84 and 25.58 ms. These times exclude writing 99 solutions.

All 59,916 calls returned the expected objects in order on one Apple Silicon Mac. Timing included setup and output with rows, modules and field declarations ready. Startup and checks were outside the timer. Runs could warm up. Every method occupied each position twice per job. Totals sum one median per job across 20 calls per method on new jobs and 22 on familiar ones. This in-memory test establishes no universal speedup.
