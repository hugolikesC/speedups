# Finding changed rows without a block grid

`competitor(payload)` returns every ordered report. Run `python3 -B check.py path/to/trial.py` with a trusted copy of the reference. The checks compare all outputs and exact types against a separate field decoder, then recheck saved replies after other jobs.

The method works for fixed-width records whose output depends only on the record and the current option. For each option, retain the last snapshot and report. Represent bytes as a little-endian integer. In an exclusive-or difference, the lowest set bit identifies the first changed row. Right-align unequal lengths and use the highest set bit to find the surviving suffix. Explicit row counts preserve trailing zero records. A resized table needs only its intervening span decoded.

For equal lengths, peel up to eight isolated changes from the high end until at most 16 rows remain between the bounds. Excess churn takes the full decoder. A signal changing only its zero point translates the previous extrema. On duplicate-heavy first-frame carton samples, score each distinct raw eight-byte word on its first use. The native word view and packing operation use the same byte order, so the field decoder receives the original big-endian bytes.

Across seeds 1 and 2, the direct reports cover 32,919 row occurrences. Applying the documented block rule gives 13,922 rows to decode. This competitor decoded 2,861 rows, including 42 distinct carton words. It also converted 235,800 bytes to integers, made 8,720 raw carton lookups and shifted 862 pairs of signal extrema.

The main risk is paying for both discovery and a full decode. Integer conversion and bit operations still traverse full buffers, and changed reports copy row references. Scattered changes can exhaust the sparse patch limit. A block comparison can reject such frames early. The alternative retains an integer per active option for compared snapshots and a table for recurring cartons, all local to one job. Fewer decoded rows alone cannot establish a timing advantage.
