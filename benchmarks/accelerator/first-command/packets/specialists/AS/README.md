# A specialist for bakery dispatch sheets

This solver assumes the four fixed bakery calculations. It ignores source text and processes each request independently in input order.

Product codes are unique and consecutive in packing table order. Subtracting the first code gives the correct row for each order line, so calculating grams takes one lookup per line.

For stop i, the first i+1 legs take (i+1) times the initial drive time plus i(i+1)/2 times the drift. Multiplying by the tray load and summing the resulting cubic gives the integer formula for tray-seconds. Division by 24 is exact.

Only the latest one to four issues remain outstanding. Earlier slots come from the starting inventory until replaced. The conserved pool determines clean stock.

The depot cycle occupies the lowest site IDs. Every loading bay enters it in one hop. Cycle positions and cumulative departure costs resolve whole and partial laps, even with negative delays. A single short walk skips that setup.
