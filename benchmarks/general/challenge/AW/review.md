# Competing cutoff search

The reusable idea is to classify each row only as finely as the remaining
budgets require. It applies to ordered offers, feasible routes and line
limits when a batch is available and the same scalar score governs all
requests. Equal budgets share the largest requested prefix.

The competitor binary-searches a sorted list of unfilled budgets and emits
the qualifying suffix in reverse rank order. Row order is preserved within
each reply. It removes filled groups by index, which can shift other entries.
For large text quotas it scores once and filters with `compress`.

The strongest challenge comes from reducing the cost of ambiguous rows.
For pack purchases, enumerate reachable positive remainders after using
larger sizes, keeping only the cheapest cost per remainder. An equal or
cheaper state can use the same continuation. Fill each remainder with the
smallest size by rounding up. A feasible whole-pack cost or one above the
largest budget caps the search. In both generated seeds five of 30 rows
needed refinement. The submitted recurrence tried 240 and 489 pack choices.
The alternative entered 19 and 47 candidate steps including final fills.
These units exclude sorting, dictionary work, bounds and result assembly.
Many small pack sizes can make almost every remainder reachable.

**Limits.** At least one budget stayed open through the final row of every
generated job. Discovery can therefore visit the entire input. Route scoring
also illustrates the cost of swapping bounds. Charging mandatory endpoints
and adjacent diagonals before rolling path search yielded 856 versus 948
grid cells in exact searches for seed 1, but 382 versus 354 for seed 2.
These counts exclude the different costs of constructing the bounds.
Neither comparison establishes a runtime advantage.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
