# Order windows

`workload.cases(seed)["order-windows"]` returns a tuple of daily minimum order
values in cents and a list of reports. The synthetic store has six to eight
52-week years starting on Monday. Each year's last two Saturdays share a sale
price of 299–499 cents. Other daily minima range from 500 to 2499 cents. Sampling uses
only the local generator's `Random(seed).random()` sequence.

Each report is a tuple of half-open day ranges. For each range the answer
gives the minimum and its first zero-based index in the original history.
Empty ranges give `(None, None)`. Order and duplicates matter.

The first report has no fields. The second shows the new period so far,
the previous four-week period, the trailing week and the trailing four weeks.
At rollover the first field is empty and two fields coincide. The remaining
reports select one of the last three four-week closes and compare it with
one or two prior years at 364-day offsets. Each includes trailing one- and
two-year windows and a selection of 1, 7, 28, 91 and 182 days. This gives
at most 64 distinct ranges across changing layouts.

## Specialist

`special(days)` starts with an empty dictionary keyed by range. On a miss,
it takes the minimum of a tuple slice and searches the original tuple within
the same bounds for the first match. It clears the dictionary before adding
a 129th entry. Reports share individual results without retaining requests.

For a report of size *q*, expected time is O(q + s), where *s* sums the
lengths of missed ranges. A stream of unrelated windows can force repeated
scans. Beyond the input and O(q) reply, storage is at most 128 entries plus
a temporary slice as long as the largest missed range.

```python
from workload import special

orders = special((300, 700, 300, 300))
assert orders.apply(((1, 4), (4, 4), (0, 3))) == ((300, 2), (None, None), (300, 0))
```

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks compare both seeds and additional requests with a direct scan.
