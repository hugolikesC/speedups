# Total observed trip time

Given position logs in trip order, how many seconds elapsed between the first and last observation of each trip, summed over all trips? Every pair of integer trip ID and second is distinct. A trip with one observation contributes zero. Gaps within a trip count toward its span.

The input is an existing tuple ordered by trip ID and then second, as in a trip history export. All methods share the same records. No separate index, group boundaries or answers are supplied. If the records arrive unordered, sorting them would be an additional cost.

## Methods

The plain **stream** control reads every row and keeps the current trip's first and last seconds. **Scan** carries the same state across blocks of 256 rows and yields once per block.

**Seek** divides the input into pages of 4,096 rows. For trip `g`, the tuple `(g + 1,)` sorts after every record of that trip and before any record of a larger trip. Binary search for this tuple locates the end of the current run within the page. Each advance makes at most 16 searches of at most 4,095 candidate positions each, then yields.

The **direct** baseline uses the ordering to choose locally. It checks up to eight evenly spaced windows for 32 consecutive rows from one trip. If it finds none, it streams the whole tuple. Otherwise it tests each new position. Matching IDs 31 rows apart certify that the entire window belongs to one trip, so it jumps to that trip's end. If the IDs differ, it scans the next 256 rows. All probes are timed.

For either method that divides a trip, add the gap between the last second of one piece and the first second of the next. These gaps and the within-piece spans telescope to the whole trip's last second minus its first. Missing a long run in the initial probes only affects cost. For example, eight repetitions of a singleton followed by a 511-row trip fool every probe.

## Check and measure

Run with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
python3 -B check.py --time --seed 417
```

The checks compute group minima and maxima independently. They test split trips, sparse IDs, short tails, early closure and independent generators. Instrumented sequences verify at most 257 row reads per scan advance and 228 per seek advance.

Each case supplies 18,000 rows. In A, trips have 2–6 samples. In B, trips have 120–480. C begins with 3,000 rows of 2–5 samples per trip and switches to longer trips as in B. A section's last trip can be truncated.

One run gave these median microseconds over five shuffled rounds. Each method ran alone from invocation through its final result, including generator creation where applicable.

| Case | Stream | Direct | Scan | Seek |
|---|---:|---:|---:|---:|
| A | 361.2 | 364.1 | 410.0 | 1444.2 |
| B | 236.1 | 32.3 | 281.2 | 28.7 |
| C | 251.6 | 97.0 | 298.6 | 300.2 |

Short trips favored scanning. Long trips rewarded jumping. In C, local decisions beat both fixed procedures. These measurements exclude input generation and vary with workload and system load.
