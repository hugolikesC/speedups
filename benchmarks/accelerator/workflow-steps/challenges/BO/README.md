# When two walks have the same depth

Depth counts steps to a cycle. Different branches can share a depth and an accumulated cost while ending at different states. The permuted tree separates state numbers from depths. Staggered junctions test whether visiting one branch overwrites ancestors still needed by another.

Three paths reach different cycle entrances after 17 steps. The next step charges the entrance state. Other queries end just before and after full turns, cross long mirrored branches or reach separate cycles with different signed totals. One sparse batch needs only six moves across 4,096 states, making setup expensive relative to direct work.

The answers use hand calculations, telescoping odd numbers or a single walk up to its first repeated state. A separate check doubles transition lengths and costs together, compares every ordered reply and directly simulates short walks.
