# How 16 wins paid for 83 losses

On CPython 3.15.3, Automatic lost to Columns on 83 of 99 ranking jobs. It cut the total from 20.66 to 14.95 milliseconds. Job counts ignore the size of each gain or loss. The time saved on a single print studio’s list covered every loss combined.

## Choosing an engine before seeing the data

Speedups Lab 0.23.0 offers two ways to order records by two keys. The column engine can read fields directly and keep just the contenders for a short list, including ties at the cutoff. The grouping engine collects records with the same first key, then uses the second key to resolve ties. Both keep the original order on a complete tie.

The [rule](../../../speedups/columns.py) and [test plan](PLAN.md) were fixed before commissioning [99 new synthetic applications](jobs.json). For inputs of at least 256 rows, Automatic chooses grouping for a full list or a request above one quarter of the input. Otherwise it uses the column engine. Every job here had 4,096 rows and at least one key available as a tuple field.

Each application chose its output length. On each build, Automatic had to reach 1.10× against the fastest of six fixed methods on these natural requests alone. Columns, which always uses the column engine, had the lowest total among the six on both builds.

| Natural requests | CPython 3.13.18 | CPython 3.15.3 |
| --- | --- | --- |
| Automatic | 15.28148 ms | 14.94706 ms |
| Columns | 21.04558 ms | 20.65635 ms |
| Columns divided by Automatic | 1.3772× | 1.3820× |
| Automatic wins against Columns | 21 | 16 |
| Simple divided by Automatic | 3.4607× | 3.7062× |

Automatic passed. Simple uses Python’s `heapq.nsmallest` for a short list and `sorted` for a full one. It lost all 99 comparisons on both builds. Its larger ratios show how much the choice of comparison matters.

## Where the time went

The 80 short requests asked for just 3 to 25 rows. Together they cost Automatic an extra 0.077 and 0.113 ms against Columns. Switching engines for the 19 complete lists saved 5.841 and 5.822 ms. That left 5.764 and 5.709 ms in net savings.

The [print studio](new/BM.py) files stencils by drawer code, largest area first in each drawer. On 3.15, routing that list to the grouping engine cut the median from 1.382854 to 0.377375 ms. The saving of 1.005479 ms exceeded the 0.7446 ms cost of all 83 losses. On both builds, the five biggest contributors, BM, [BZ](new/BZ.py), [BA](new/BA.py), [BN](new/BN.py) and [BC](new/BC.py), accounted for about 71% of net savings. All five group by text. Tie frequency and the work to resolve ties vary too.

One full list shows the risk. The [city walk](new/BP.py) orders every audio clip by trail section and distance, both integers. Automatic took 0.23048 and 0.22169 ms against 0.07719 and 0.07417 ms for Columns. That was the largest relative penalty on both builds, nearly three times as long.

## What to use

For a similar mix, try Automatic. If requests always look alike, compare the direct methods. Two additional tests forced the same 99 applications to return either the first 16 or every row. For 16, Columns took 0.9863× and 0.9861× the time of Automatic. For full lists, Getters, the grouping method with field readers prepared in advance, took 0.9926× and 0.9944×. Each test used different generated inputs. These comparisons cannot isolate the effect of changing only the limit.

The [results](RESULTS.md) sum one median of 14 calls per job and method, counting each job once. Every method ran twice in every position. Ratios use unrounded totals. All 58,212 calls returned the expected objects in order on one Apple Silicon Mac. Timing includes routing, internal setup and the output tuple. Installation, startup, loading the accelerator, preparing inputs and control getters, declaring fields and checking answers are outside the clock. No job came near the rule’s 1,024-row cutoff. Any cutoff from 25 through 4,095 would have made the same choices. The results establish no universal speedup.
