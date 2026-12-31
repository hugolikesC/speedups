# Durations of library loan totals

Three terms cover 180 lending days. Each day permits three hour-long checkout windows at minute resolution, twelve class slots and three return scans. Even before accounting for overlap, these give at most 35,100 distinct boundaries. Rounding can only merge them.

For a grid no longer than that bound or twice the event count, whichever is smaller, the solver stores changes in a list. Longer grids use a dictionary and sort only distinct times. Each checkout adds copies and each return subtracts them. The preceding balance owns the gap before each change. Simultaneous changes combine before any duration is counted.

On Python builds with a narrow integer hash, very large timestamps can collide. The solver recovers calendar minutes when the grid reaches the hash modulus. At that resolution rounding loses less than half a minute. This shortcut assumes the generator's calendar and rounding rule.
