# Skipping overwritten calculations in ordered updates

A quote sheet updates in rounds. Each round publishes an offer, calculates tax and freight on the preceding offer and updates the lowest price so far. Any offer could determine the minimum. Only the latest tax and freight columns matter. Each round overwrites those columns without reading them.

## Finding the work that matters

Treat each column as a slot holding an immutable value. Each stage lists assignments with a destination, an ordered list of source slots and a calculation. All calculations read the snapshot entering that stage. Writes take effect in order, with the last write to each slot winning. A formula that needs a new value belongs in a later stage.

Mark every final slot in a bit mask. Walk the stages backwards. Within each stage, scan from right to left. For each marked destination, keep the first writer encountered, clear its bit and mark its sources in a second mask. Combine the masks only at the stage boundary. This lets two assignments swap columns without either reading the other’s new value.

This is backward slicing. Two incoming snapshots that agree on the marked slots give each retained calculation identical inputs. Required slots without a writer pass through unchanged. By induction, every final slot has the same value as in full replay. If the mask becomes empty, the entire earlier history can be skipped without inspection.

Replay in forward order, preserving duplicate sources, repeated operations and current stage positions. For example, set a value to its stage’s zero-based index plus two, add one, double it and add one again. The result is 7. Inserting an unused stage at the front changes it to 9. Swapping the last two stages then gives 10.

## Conditions and costs

Calculations must be deterministic, free of side effects and defined for all valid inputs. Only the declared sources, current position and immutable constants may affect a result. A conditional update must read the old value explicitly if it can keep it. Logging, visible intermediate states, exceptions and mutable aliases invalidate these assumptions.

The original version builds a fresh plan each call. It tests destinations, visits selected sources and stores one reference per retained assignment. Wider masks cost more to manipulate. For cheap formulas, the scan alone can cost more than direct evaluation.

## Observed work

In `experiment.py`, direct replay evaluates every assignment. Each comparison covers the initial program, a duplicate insertion, a three-stage deletion and a final swap. Planned and direct outputs matched in every version.

The planner kept all 253 quote stages and evaluated 514 of the baseline’s 1,012 column formulas. At 48 rows per column, that meant 24,672 of 48,576 row calculations. Planning added 1,012 destination tests and 1,024 source visits. Tile painting evaluated 117 of 1,524 callbacks. Document editing evaluated 43 of 381. These counts describe the examples. Individual callbacks have different costs.

After eight consecutive stages with no discarded assignments and unchanged demand, the planner runs the remaining prefix directly. On a dense chain, it made all 192 baseline calls and added 16 destination tests. A reset just beyond the cutoff exposed the risk. The guard still ran all 192 calls, while scanning one stage further uncovered a plan needing only 18.

## Reusing work after edits

The editable programs in `trial.py` blend raster tiles, project stock from deliveries and sales, and revise handbook sections with cross-references. The adverse case composes rigid poses in an assembly where every parent remains necessary.

Each job starts with the initial state. Edits invalidate later snapshots. Reuse an earlier snapshot only if its mask covers every required slot. A suffix independent of incoming slot values can keep its plan through earlier edits if replay adjusts shifted positions. For N stages and K slots, snapshots can hold N × K references.
