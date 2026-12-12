# Filtering streams whose rejection rates change

`cases(seed)` builds three synthetic batches with a local random generator. Each triple holds a name, three Boolean predicates and a list of distinct rows. Keep the original row objects in order when all three predicates pass. The two dictionary-based batches contain mutable lists. Every check leaves its input untouched.

```python
from cases import cases

for name, (a, b, c), rows in cases(11):
    matches = [row for row in rows if a(row) and b(row) and c(row)]
```

## Three kinds of change

**o-rover** contains 144 one-second survey fixes. A checks whether the position lies in a half-open 50 by 25 metre plot. B checks horizontal speed at most 80 mm/s. C requires a fixed solution with reported horizontal error at most 40 mm. The rover starts outside the plot, walks with short stops, then waits under trees.

The 48-row phases have a useful check on ordering. A, B and C respectively pass at most nine rows in their corresponding phases. Each alternative passes at least 41. Leading with the most selective test therefore costs at most 66 predicate calls in that phase, against at least 89 for either alternative. Time can differ from call counts, particularly on such a small batch.

**o-parcels** contains 4,608 orders in three equal runs of dense goods, bulky goods and limited stock. A checks a 25 kg content limit. B checks an 80 litre aggregate volume limit. C checks available units for each distinct product line. The volume calculation adds rectangular package volumes and leaves actual carton placement open. Each order has its own stock snapshot and consumes no inventory.

**o-spindle** contains 8,192 independent one-revolution captures. Four equal periods alternate timing interference and speed changes. A checks two fault bits and a 40 μs jitter limit. B checks initial speed from 1,760 to 1,840 rpm and drift of at most 12 rpm. C checks that the centred root mean square of 16 readings falls between 70 and 420 counts inclusive. It uses integer sums and squares. All thresholds are synthetic examples.

## Checks

Run with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 11 --timings
```

The checks compare each predicate with an independent calculation, including unit-by-unit parcel totals and pairwise squared signal differences. They test exact boundaries, Boolean types, fresh inputs and original object identity under all six fixed orders. The optional timing report gives median CPU time over five shuffled trials after a warm-up. Each timed scan includes selecting a fixed order and constructing its result list. Generation and verification are measured separately or excluded.
