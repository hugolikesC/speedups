# When row 146 settles a ranking of 2,048 awards

A Python function selected 16 game awards in 2.6045 microseconds on CPython 3.15.3. Native, the general compiled method, took 140.812 microseconds. That 54.06× gain saved about 0.138 milliseconds. The largest time saving for a request of the same size came from a pottery studio, where a smaller ratio saved 1.400 milliseconds.

## Why a game can stop early

The [game log](../ties/cases/confirmation/BS.py) contains only bronze awards. Within that tier, an earlier round comes first. Awards from the same round stay in input order. The gallery wants the first 16.

The [specialist](entries/BS.py) knows that round one is the earliest possible round. It reads the round field directly. As soon as it sees sixteen awards from round one, the answer is final. No later entry can precede them. In this input, 169 of the 2,048 awards came from round one. The sixteenth appeared at row 146. When fewer than sixteen exist, that first scan can cost an extra pass.

Native gets two functions that supply ordering values. All rows share the first value, so Native asks for all 2,048 second values. On CPython 3.13.18, the same shortcut took 3.9165 microseconds against 127.521 for Native, a ratio of 32.56×.

## When reading every row still pays

The [glaze inventory](../ties/cases/development/BQ.py) sorts batches by recipe and remaining mass. All batches share a recipe in this example. A scale ticket records the total weight and the weight of its container in JSON. Subtracting the latter gives the mass of the glaze.

The [glaze specialist](entries/BQ.py) reads every row. It decodes each of 160 distinct tickets once and remembers where to put later copies. Different tickets can give the same mass. Appending those rows to one list in arrival order preserves ties. Native requested 2,048 decodings. For the first 16 batches on 3.15, the medians were 0.275521 ms for the specialist and 1.6756255 ms for Native. The extra tables could cost more if most tickets differed.

## How often the advantage held

One Native method faced 99 portable specialists, one per application. The [plan](PLAN.md) used familiar synthetic generators with new seeds. Every application supplied 2,048 rows for a complete ordering and a request for the first 16. The [results](RESULTS.md) include all 99. Times are sums of job medians in milliseconds. Each ratio divides Native time by Specialist time. Wins count jobs with a lower specialist median. No medians tied in these comparisons.

| CPython | Rows returned | Native | Specialist | Ratio | Wins |
| --- | --- | --- | --- | --- | --- |
| 3.13.18 | All | 49.337937 | 31.744123 | 1.55424× | 64 |
| 3.13.18 | 16 | 20.247519 | 12.197980 | 1.65991× | 72 |
| 3.15.3 | All | 51.744063 | 31.607690 | 1.63707× | 68 |
| 3.15.3 | 16 | 21.915306 | 12.466086 | 1.75799× | 73 |

Specialists won all four comparisons for 48 applications and lost all four for eight. The [farm stand](entries/AP.py) illustrates a reversal. For the complete listing it builds a pair of ticket number and product name for every bin. Native needed product names for only 256 bins. The specialist took 2.03 and 2.21 times as long. For the first 16, a sample helped narrow the search and the specialist won on both builds.

At the [art gallery](entries/O.py), only requests below 12 rows qualified for a shortcut. Asking for 16 triggered a full sort, which took 2.96 and 2.83 times as long as Native.

Each job had ten rounds on one Apple Silicon Mac. Each method occupied each position twice. We timed one call including setup inside the method and creation of the result tuple. The first call had no pilot run. Inputs and modules were ready in memory. We checked object identity and order after each run. No ranking was reused. The interpreter and hardware could warm up. Startup, installation, preparation of inputs and writing 99 separate implementations were outside the clock. Different data formats and distributions can change which shortcuts apply.
