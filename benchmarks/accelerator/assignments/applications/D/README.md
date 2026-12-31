# Shirt folding station

Each tick advances one row of shirts through sleeve folding, hem folding
and paper banding. All three stages have the same number of parallel lanes.
Two feed trays alternate, each refilled to its own fixed shirt count.
The initial state includes partially occupied rows and counters from a
previous run.

The station counts shirts leaving banding and unused lane positions across
all three stages before moving any rows. For example, four lanes provide
twelve positions per tick. With four shirts at sleeves, one at hem and two
at banding, two shirts finish and five positions go unused.

After three ticks the initial rows have left. Every two ticks then restore
the row counts and tray order. Both counters grow linearly. After t ticks
each matrix coefficient has magnitude at most `1 + 3*t`, within 52 bits
through 10¹⁵ ticks.

The model excludes jams and rejected shirts. Run `python3 -IBS -bb check.py`.
