# Pen plotter travel for a sheet of patterned tiles

This application uses the `trail` operation of target E. A drawing file
stores strokes as runs of integer points in a flat array. A plan names
each stroke by its two endpoint indices, both included. A decreasing pair
draws the stroke backwards. A single point can park the carriage at home.

For every plan pair, return the new travel distance minus the old distance
in request order. Each move contributes the floor of its Euclidean length.
Moving directly between strokes with the pen raised counts too. This is an
integer distance budget. It omits lifting time, acceleration and ink use.

## Generated jobs

- **Ordinary** compares six proofs of one sheet. Each of six tiles has
  three possible open curves. The original draws two bands across the
  sheet, one band at a time. Each proof adds a third band to a different
  tile, groups the strokes by tile, traverses alternate rows in opposite
  directions and reverses the second stroke of each tile. Most strokes
  recur in full. Their connecting moves can change even if their lengths
  stay fixed.
- **Adverse** compares two hatch densities independently for each tile.
  Lines run back and forth between the two sides. Each density has its
  own endpoints. Each stroke is just one edge, so there is little work
  inside a stroke to offset the cost of indexing it.

Both jobs start and finish each plan at the origin. The drawing uses
separate curves and short lines, with no implied motion between adjacent
strokes in storage. The requested drawing order determines the moves.
The original route example shifts the endpoints of long stretches along
one surveyed path. Here the edits add whole strokes, reconnect them or
replace an entire hatch pattern.

## Specialist

`special(payload)` accepts any valid immutable `trail` batch. It measures
connectors and single edges directly. For longer strokes it counts old
uses negatively and new uses positively, sorting only the two endpoint
indices of each stroke. Reversal preserves every internal edge length.
A zero count therefore cancels the whole stroke, while the connector
calculation still uses its original direction.

Consecutive equal old plans share a summary. The method copies its counts
for each comparison and measures each remaining distinct long stroke at
most once per call. The dictionaries start empty. Partially overlapping spans with
different endpoints may repeat work, and a large number of distinct spans
can increase storage. No later batch or prebuilt distance index is needed.

Run `python3 -B check.py path/to/trial.py` with a trusted copy of the target
and Python 3.10 or later. The check expands each path into all carriage moves
and compares exact integer tuples for both seeds, plus empty paths, repeated
strokes, splits, reversals, shared endpoints and rounding boundaries.
