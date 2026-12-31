# Jumping across archive rotations

The seven counters hold feeds, pending records, three snapshots newest first, retained records and cumulative writes. Full copies run on Monday, Wednesday and Friday. Feeds change after Sunday’s intake.

Let L be the initial newest size plus pending records. Each arrival enlarges this sum, and saving leaves it unchanged. Write I for first-week intake, R for the sum of daily rates per feed and g for Sunday’s feed change. Week j starts with L + jI + C(j, 2)gR records, where C denotes a binomial coefficient.

Monday’s intake enters three copies. Tuesday and Wednesday enter two, Thursday and Friday one, and the weekend none. Using these weights gives the rate H per feed. If first-week writes are W, week j writes W + j(3I + gH) + 3C(j, 2)gR. Summing uses C(weeks, 2) and C(weeks, 3).

Subtracting recent intakes recovers surviving copies. The unfinished week uses its save dates directly. Retained volume minus the three sizes stays invariant, even for signed starting states. The calculation uses a fixed number of integer operations.
