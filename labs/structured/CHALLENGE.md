# Which repeating column should drive a grouped sum?

The faster route can come from either column. In a synthetic parcel log, the new method cut a fresh indexed query from **1,532 to 76.33 µs**. Starting from dictionaries and building the index for one query took **15.54 ms**. A direct scan of those dictionaries took **0.719 ms**.

Run `python3 -B challenge.py` in this directory with Python 3.10 or later. The script generates every input locally and uses only the standard library and the adjacent lab modules. Numbers below are median CPU microseconds per call over five shuffled rounds after calibration on Python 3.15.0, Darwin arm64. Timings vary.

## Equal inputs at each starting point

A 113-slot schedule assigns parcels to 13 bays, two parcels per slot. Signed scale corrections in grams repeat every 127 parcels. A second adjustment column defaults to one with 19 exceptions in the larger batch. Both batches use the same bay and scale schedules.

| Rows and metric | Scan | Slices | Fresh lab | Fresh new | Warm lab | Warm new |
|---|---:|---:|---:|---:|---:|---:|
| 12,289 grams | 719.00 | 94.88 | 1,532 | 76.33 | 1,495 | 49.50 |
| 12,289 adjustment | 641.00 | 76.00 | 1,621 | 39.00 | 1,623 | 17.66 |
| 457 grams | 27.27 | 33.37 | 86.22 | 71.45 | 60.21 | 46.37 |

Scan groups existing dictionaries. Slices has a flat numeric column and the known bay schedule, using native sums over strided slices. Fresh calls open the same prebuilt frame and parse both selected columns. Warm calls reuse those parsed columns and recompute the answer. The new `query` function uses the lab's reader and leaves unrelated descriptor pairs to `grouped.sum_by`.

Given the larger schedules directly, the continued-fraction stride took 1,338 µs and the new arithmetic took 46.50 µs. The larger three-field frame took 577 bytes and 15.509 ms to build. Building and querying grams took 17.160 ms with the lab and 15.540 ms with the alternative. These are separate medians. At those rates the build needs about 25 comparable fresh reads to repay its cost against scanning. For a single fixed question, cache the answer. On the smaller batch even a warm query lost to a scan.

## Two ways to count

Let the labels occupy p slots of width a and the readings q slots of width b. A label block starts at the same offset in the readings after T = bq / gcd(a, bq) blocks. Two prefix lookups give its sum. Conversely, a reading block returns to the same label offset after U = ap / gcd(b, ap) blocks. Combine readings with equal offsets, then distribute their weights over label slots using range additions and partial endpoints.

Both routes use `fold`. To sum a repeating list of m scores into k slots, follow steps of k modulo m. Each of the gcd(k, m) cycles needs one initial window. Moving to the next slot on that cycle drops one score and adds one. Extra scores and the final partial block are counted separately. Duplicate names merge in order of first appearance, including zero totals.

For unequal widths the code tries U when it is shorter and fully covered, then tests T. The chosen path costs O(p + q + rotation length) work and space, counting integer operations. At most 65,536 derived phases are used. If no selected rotation fits in the data and budget, the lab dispatcher takes over. Equal widths fold directly. Sparse adjustments use a baseline per slot plus one correction per exception. All paths depend on the structure supplied.

## How far does it carry?

With 8,193 rows, 37 two-row label slots and 61 readings, doubling b from 1 to 128 raised T from 61 to 3,904. U stayed at 37 or 74. The new method took 14.42–26.11 µs across eight widths. Flat slices took 47.12–53.31 µs and the lab's optimized stride control took 219.75–671.00 µs.

A virtual test used 257 and 263 unit-width slots over 67,591,000,000,033,812 logical rows. Each full joint cycle pairs every slot once with every opposite slot. Only 33,812 residual rows need explicit checking. Folding took 87.40 µs, summing the expanded remainder by slices took 356 µs and the dispatcher took 9,586 µs. This measures arithmetic on given patterns, with no physical ingest.

The script checks ordered totals and integer types against direct counts for 320 periodic and 102 sparse cases, including huge counts, signed values and repeated names. It also verifies the timed query results.
