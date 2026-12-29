# Keeping one index into completed answers

A tile order line gives a quantity and a colour. The first operation
rounds the quantity up to whole cartons of twelve. The second produces
a packing label. Both 13 blue tiles and 24 red tiles need the label
"2 cartons". A repeated line can skip both operations. A different
line with the same carton count can skip the label calculation.

## First call

Batches below 16 items use direct composition without dictionaries.
For longer jobs the runner computes an initial portion in order, starting
with four positions plus one eighth of the batch, capped at 128 positions.
Two dictionaries map inputs and prepared values to positions in the
output list. These are real answers. A hit on the input skips preparation,
so the second dictionary counts only additional opportunities for reuse.

The runner keeps the dictionary with more hits, preferring the input on
a tie. The minimum hit count is the prefix length divided by eight,
rounded down, with a minimum of one. If neither qualifies, the rest of
the batch goes through two lazy maps. Otherwise the selected dictionary
holds up to 256 keys and clears on the next eligible miss. No history
survives the job.

## Correctness and limits

Each dictionary accepts just the first eligible exact type it sees among
int, str and bytes. All other types bypass that dictionary. This avoids
comparing text with bytes or treating True as 1. Dictionary lookups check
value equality even when hashes collide. Stored positions refer only to
earlier answers when read, so results such as None, False or unhashable
objects never have to be examined.

Every position is resolved before the next preparation. A callback
raising StopIteration becomes a RuntimeError. A lazy map can absorb
StopIteration, so the runner also checks the final length. Other errors
propagate directly.

The tables bound key counts, though a single string can occupy substantial
space. The output requires linear storage. The initial lookups can cost
more than cheap callbacks. A change in traffic can invalidate the choice
of stage, and a cycle just larger than capacity can cause repeated clears.
These choices affect how much work gets repeated, never the answer.
