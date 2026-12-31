# Counting days on hire

Fence rentals last at most 84 days. Their first and last charged days identify all occupied 128-day blocks. Distinct blocks guarantee disjoint rentals, so each duration goes straight into its panel count. Uncovered days count as idle.

A weekend addition or partial collection immediately follows its booking and fits inside it. The specialist reassigns those days to the adjusted panel count. It accepts one contained entry per booking.

When two independent bookings claim a common block, the specialist restarts and combines changes by date. Short busy reports use at most 4,097 date slots. Longer reports sort only recorded dates.

Separate rentals take expected linear work with integer hashing. A late collision can waste a pass. The fallback takes O(n log(n + 1)) expected time and O(n + 1) storage.

Run `python3 -IBS -bb check.py WORKLOAD_FILE` with the rental generator.
