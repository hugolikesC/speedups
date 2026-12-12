# Tab labels, monthly visits and carton quotes

`cases(seed)` takes an integer and yields three tuples of `(name, fn, make_items, key)`. Call `make_items()` before each run for the same values in fresh objects. The functions return immutable results. A missing key function means the item itself is the lookup key.

| Case | Items | Lookup key | What to watch |
|---|---:|---|---|
| `m-tabs` | 24 | Full title | Every title is unique. Hashing and building a dictionary can cost more than formatting a label. |
| `m-visits` | 960 | Year, month, weekday and occurrence | Requests arrive by site. The first 240 keys are distinct, then each repeats three times. A missing date is a valid cached result. |
| `m-cartons` | 256 | Dimensions, unit mass and quantity | Popular products recur, but changing even just the quantity can change the winning quote. |

**Tabs.** Keep an ASCII title if it fits 20 columns. Otherwise keep its first 11 characters, three dots and the six-character record number. Four titles fit exactly.

**Visits.** Forty sites need two years of monthly visits. Each uses the fourth or fifth occurrence of one weekday from Monday to Friday. Return an ISO date or `None` if that occurrence falls outside the month. The site label has no influence on the date. The mutable list records need the supplied key projection.

**Cartons.** Each order takes one of four carton types. Evaluate all six uniform axis-aligned orientations of identical products, with both grid capacity and a weight limit. Return the minimum tuple of total cents, carton count and zero-based carton index. The price model excludes mixing orientations or carton types. The 32 products and six quantities give at most 192 keys. A fair coin selects either the eight popular products or the full catalog, then the order draws a product uniformly from that list.

## Check locally

Run with Python 3.10 or newer and the standard library.

~~~sh
python3 -B check.py
python3 -B check.py 17
~~~

The checker verifies fresh allocations, input preservation and ordered answers against separate calculations. For example, it enumerates matching days in each month and tests increasing carton counts with balanced loads. It reports a conservative Python object size estimate and five-trial median wall times in microseconds for a direct loop and a dictionary built anew on each trial. Input generation and answer checks are outside the timers. Timings have no pass threshold.
