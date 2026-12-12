# Booking and job utilization

The [interval index](../speedups/intervals.py) summarizes a fixed collection of bookings in windows you select later. Supply integer timestamps in the same unit throughout. A pair means that a booking starts at the first timestamp and ends just before the second. There is no need to allocate one cell per clock tick.

~~~python
from speedups import IntervalIndex, Utilization

jobs = IntervalIndex([(1, 5), (3, 7), (7, 10)])
assert len(jobs) == 3
assert jobs.active(3) == 2
assert jobs.active(7) == 1
assert jobs.query(2, 9) == Utilization(overlaps=3, total=9, covered=7, peak=2)
assert jobs.query(7, 7) == (0, 0, 0, 0)
~~~

In the window from 2 through 9, the clipped jobs last 3, 4 and 2 units. Their durations sum to 9. At least one job runs during all 7 units of the window. Two jobs run together from 3 up to 5. Handing off at exactly 7 never creates another overlap.

| Field | Meaning |
|---|---|
| `overlaps` | Number of nonempty input intervals intersecting the window |
| `total` | Sum of their durations inside the window, including simultaneous work |
| `covered` | Time during which at least one interval is active |
| `peak` | Largest number of simultaneous intervals anywhere in the window |

Subtract `covered` from the window length for idle time. Divide `total` by the window length for average concurrency, provided the window has positive length. `total - covered` measures extra concurrent work. With three or more active intervals it can exceed the time spent in conflict.

Input and query intervals are half-open. Repeated bookings count separately. Empty bookings are ignored. Reversed bounds raise `ValueError`. Negative timestamps work. The index does no calendar, time-zone or rounding conversions. Rebuild after changing the input.

## Try a file

[utilization.py](../examples/utilization.py) reads two CSV files without headers. Each row contains an integer start and stop. Output is CSV in the original query order.

~~~sh
printf '1,5\n3,7\n7,10\n' > bookings.csv
printf '2,9\n7,7\n' > windows.csv
python3 -B examples/utilization.py bookings.csv windows.csv
~~~

~~~text
start,stop,overlaps,total,covered,peak
2,9,3,9,7,2
7,7,0,0,0,0
~~~

See the [performance report](../reports/intervals.md) for the algorithm, setup costs and timing comparisons. Run `python3 -B benchmarks/intervals.py --time-direct` to time all four methods. Run `python3 -B benchmarks/interval_grid.py` to vary query counts. Both check answers against a separate sweep.
