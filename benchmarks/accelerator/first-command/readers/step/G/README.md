# Sizing a numeric schedule before decoding it

The reader checks the 128 KiB limit and parses up to sixteen state entries into a local array. After the schedule opens, each matrix contributes one opening bracket plus one per row. Dividing the remaining opening count by the row width gives the proposed period. Both dimensions and the minimum possible encoded length must fit before allocation.

A forward scan checks every separator, row length and numeric token. The compact path consumes a single digit together with its delimiter. Longer numbers are range checked at each digit, so even the largest permitted prefix can safely be multiplied by ten. Negative zero is valid. Only JSON whitespace may follow the last bracket.

State and rows share at most 4,368 integer slots. Two arrays of slice headers are allocated after validation. Capacities keep adjacent slices independent. The extra bracket scan trades a second read of the suffix for exact sizing.
