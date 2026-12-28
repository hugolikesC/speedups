# Checking ordered ranges and repeated carousel commands

Run `python3 -B audit.py interval.py candidate.py` with paths to the two reviewed modules. Loading these files executes Python, so use trusted sources only. The script applies each operation to an independent model, the original engine and the candidate. It checks the exact types of the results recursively, including integer states, Boolean fields and the return values of edits and clears. It checks saved replies again after both engines are released. Opaque wrappers reject hashing, comparisons, indexing, truth tests and iteration.

## Picking manifest

The ordinary trace requests overlapping sections of a 51-row pick list. Each reply records the absolute row, product, quantity and an out-of-stock flag in order. The model constructs every row directly. Repeating a row keeps its original number. The trace revisits the short last block, edits the same position twice in a batch and changes four then five of the thirteen blocks. These batches straddle the candidate's index reset threshold. Subsequent requests check whether stale summaries survive and whether clearing retains edits.

## Packing carousel

The adverse trace extends partial runs just past a loop boundary, enters a seven-station cycle from two startup paths and switches starting phases. It changes a previously repeated command to an idle step, clears the engine, restores the command and visits 137 different positions. This exceeds the candidate's 128-position action cache. The workload also exceeds its limits of 32 recent repeat answers per action and 16 whole-cycle counts per loop.

A tick contributes a load based on the absolute position, incoming station and command. Replies give the final state, tick count, total load and sum of cumulative loads. Joining two blocks adds the left load once per right tick. A single idle tick has the value `None`, distinct from the empty summary.

The model weights each load by the number of ticks remaining, including that tick. For repeats above 512 ticks it uses the known station sequence and sums the arithmetic progression of weights for each station. This covers counts through 2⁶³−1 without expanding the stream. The script cross-checks that formula against direct stepping at two smaller counts for every starting state and three commands.

## Results and limits

Both engines matched on 110 manifest and 487 carousel operations per engine. All 1,176 saved replies across the two engines matched on recheck. These traces cover two specific transition systems. Different load sequences can share weighted totals. Repeatedly cycling through more than 128 positions can discard learned paths before reuse. The checks measure neither cache occupancy nor elapsed time.
