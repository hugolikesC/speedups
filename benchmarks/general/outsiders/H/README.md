# Replaying a cleaning route on simulated floors

Target H provides a `picklist` operation that reads the same sequence of positions from each packed byte string. Here a simulation viewer replays a recorded robot route on 24 floor cost maps. It needs each individual reading in visit order, including every pause and return to an earlier cell.

## Inputs

Each job contains the operation, a tuple of cell addresses and a tuple of maps. A map has 96 columns and 40 rows, with one byte per cell in row order. A cell at column x and row y has address 96 times y plus x. The maps share an underlying floor pattern. Each scenario adds 12 rectangular patches of differing travel cost.

The ordinary recording covers a rectangle 64 to 96 columns wide and 16 to 24 rows tall. It traverses each row in the opposite direction to the previous one. This creates long runs of increasing and decreasing addresses.

The adverse recording starts at the same cell, covers the same number of ticks and uses the same maps. It models a controller making frequent steering corrections. At each tick it can pause, continue or turn through a right angle. At the boundary it reverses a step that would leave the rectangle. Adjacent grid cells on different rows can be far apart in the byte string.

Both jobs replay a fixed log. The cost readings do not change the recorded path. The answer is one byte string per scenario, with one reading per tick. No route search or cost aggregation is included.

## Specialist

`special` takes any tuple of valid nonnegative positions and equal-width byte strings under the `picklist` operation. It scans the position list for runs of constant nonzero stride. If every run contains at least eight entries, it builds an `itemgetter` over slices, applies it to each map and joins the resulting fragments in order. A slice can cross many 256-byte boundaries. A descending slice ending at zero needs an open stop.

Eight is a heuristic. A short fragment or zero stride discards the plan and uses a single `itemgetter` over individual positions. This preserves duplicates but a late interruption can waste most of the scan. Empty and single-position queries use direct construction. All planning and output construction occur on each call. The slice path holds intermediate byte fragments and the fallback creates a tuple of readings per map.

## Verification

Run `python3 -B check.py path/to/trial.py` with the trusted target H file. The checks compare all four implementations against a literal replay for seeds 1 and 2. Additional cases cover empty inputs, repeated positions, reversals, large strides, partial final runs and fields just above and below 256 bytes.
