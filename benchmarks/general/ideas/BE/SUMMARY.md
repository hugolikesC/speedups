# Reusing command blocks after edits with input guards

A warehouse has eight units in the primary bin. Filling two orders of three units leaves two. The backup stock can change without affecting either decision. Now insert an order for five units ahead of the pair. The first of the two orders empties the bin. The second must try the backup. To decide whether to reuse the earlier results, check the stock after processing the insertion.

## What makes replay exact

While executing a block, record the first value read from each state slot before the block writes to it. These values form an input guard. Keep all outputs in order and the last write to each slot, even if it left the original value unchanged. A reset that wrote zero over zero must still clear a later value of seven.

Given identical commands and a matching guard, every read returns the same value. A read gets either a checked input or the result of an earlier write in the block. Deterministic execution therefore takes the same branches, including those that select which slots to read next. Replay installs the saved writes and appends every output. Untouched slots retain their current values.

This guarantee requires a fixed step function and slot layout. Steps must always complete, run sequentially and access mutable state only through tracked reads and writes. Each slot uses one nonnegative integer index. External effects, hidden inputs and observers of intermediate writes invalidate replay. A position that affects a decision must appear in a command or a tracked slot.

## Finding a block

The cache in `experiment.py` holds 64 blocks of 32 commands. The first run traces blocks as they arrive. Each search tries up to 32 starting positions to find blocks shifted by edits. The first, middle and last commands select a candidate. The engine checks all 32 commands in order, including duplicates. It runs any intervening commands before testing the guard. A failed guard triggers fresh execution and tracing.

Each record holds the commands, outputs and at most 32 slot and value pairs across inputs and writes. The cache discards oversized traces, replaces records with the same lookup key and evicts the oldest insertion at capacity. Bounded integer widths and immutable outputs of bounded size keep storage independent of edit history. Four failed block comparisons end a search. Four consecutive misses on a warm run send the rest through ordinary execution.

## Work observed

Each test compared all outputs and final states with direct execution over eight runs, including the initial fill. In the vector editor, direct execution called the step function 8,186 times. Replay used 1,530 calls and reused 208 blocks. Requiring the entire state to match took 2,970 calls. Disabling the search for shifted starts took 4,410. Each step checks 16 snap guides, leaving 24,480 distance calculations out of the original 130,976.

Replay also needed 683 search probes, 210 block comparisons, 5,548 tracked accesses, 457 guard checks, 627 replay writes and 39 cache stores. Building the full output remains necessary. Cheap steps can cost less than the work of finding and validating a match.

Tab expansion tracked one column. Checking that slot or the entire state gave the same count of 1,562 calls against 8,186 direct calls. Changing the first term of a running sum affected every later block. Replay and direct execution each made 8,192 calls.

## Repairing independent histories

In `trial.py` each event reads and writes one independent slot and emits its new value. The programs track inventory by product, blend translucent brush marks by pixel and schedule jobs by workstation. A byte per event identifies the slot. After an edit, search backward for each affected slot's prior value and forward for its next events. Once a surviving event produces its old value, later events on that slot have identical inputs. A single backlogged queue tests the limit. An early change can shift every later finish time.
