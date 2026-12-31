# Freight margins over repeated round trips

The rail generator numbers each round trip consecutively, with at most
12 outbound and 12 return legs. The final return points back to the
loading yard. A repair feeder also points backwards, but its preceding
code never points to it. This distinction lets the solver follow only
the initial transfers, stopping early if necessary. Each corridor has at
most 14 feeders. A single recurring shunt is handled separately.

On a regular leg, the solver finds the closing edge and records cumulative
margins from the yard. Add the current offset to the remaining step count.
Division by the trip length gives completed laps and the final offset.
Charge those laps, add the final prefix and subtract the starting prefix.
This counts exactly the departures.

Walks through four steps need no index. Sparse requests store prefixes
by entry leg. Larger batches share each trip across its contiguous block.
Work and storage are linear in query count under these layout bounds.

Run `python3 -IBS -bb check.py path/to/workload.py`.
