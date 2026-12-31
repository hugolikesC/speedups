# Counting railcar exchanges over a repeating roster

Each exchange swaps the port block with one elevator block. On three positions, an odd number of swaps gives a transposition. An even number gives the identity or a three-cycle. Two odd-length rosters or three even-length rosters therefore restore the starting blocks.

The solver follows the remainder of the requested run first, keeping the resulting positions and charges. When whole cycles are needed, it continues a copy to the end of one cycle. Each complete cycle adds identical charges. Loaded arrivals minus empty departures equal the change in port inventory, which determines empty trips. The opening ledger is added once.

A call visits at most 24 exchanges and uses constant scratch space. Consecutive loads use different blocks, as do consecutive returns. Each pair carries at most 138 cars per direction over at most 123 kilometres each. Through 10¹⁵ exchanges, each distance total fits signed 64-bit arithmetic before conversion to exact big integers. Larger blocks or longer routes require revisiting this bound.
