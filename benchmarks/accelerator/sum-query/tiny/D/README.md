# Direct column slots for small scalar sums

Use `solve(tables, edges, expr)` for up to 4,096 combinations before filtering and 128 rows per table. A single combination goes straight through its comparisons and formula. Unfiltered constants and single columns use table lengths to account for other choices.

Otherwise each table gets four slots. Singleton rows fill theirs immediately. Each arithmetic operation runs when its last required row becomes available. Later choices reuse that result. Recursive loops reject rows that fail a parent comparison before visiting descendants. A filtered leaf used only for matching contributes its match count, including duplicates.

The schedule and slots last one call. Dense matches can still require visiting every combination. For larger jobs, grouping by join key or factoring independent sums may save work.

Run `python3 -IBS -bb check.py` for independent Cartesian checks.
