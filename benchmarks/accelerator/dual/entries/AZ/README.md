# Reuse completed positions at two stages

Seat numbers 203 and 222 can both prepare to section 2. The first seat supplies the finished text `Section 2` for the other seat. A later repeat of 203 can skip both steps. Each call starts with empty dictionaries.

## Ordered lookup

The two stages each have separate dictionaries for exact integers, text and bytes. A change of type selects the appropriate dictionary by type identity. All other types bypass that stage's lookup. This avoids comparing text with bytes or invoking custom comparisons and hashes.

A dictionary stores the first indexed output position for a key. At position i, `setdefault` returns either i on insertion or a smaller position whose answer is complete. The smaller position can be reused because the callbacks are pure and interchangeable on equal eligible values. This also works for unhashable results, `None` and `False`. No output is inspected.

Each input is resolved before processing the next one. Callback exceptions escape immediately. The direct route uses nested maps in the same order and checks for a short result because a callback raising `StopIteration` can terminate a map early. Both routes turn that exception into `RuntimeError`.

## Switching during a batch

Jobs shorter than 16 items map directly. The first indexed group covers up to 128 positions. Initially the first 16 source keys are candidates for reuse. A hit extends that check through the group. When at least one in eight positions hits the source table, the next group starts with full source lookup. A repeated intermediate can also expose a longer input period when the two corresponding eligible source values agree. Intermediate lookup continues even with distinct inputs.

After a group without hits, direct mapping handles a gap of 16 positions. The tables survive this gap. The next 16 positions check for reuse again. Each unsuccessful check doubles the gap up to 240 positions. A hit restores groups of up to 256 and resets the gap. Skipping a repeat only requires another calculation. Sampling can miss a short repetitive region or systematically miss a period.

Each stage admits keys only when all positions in the group could miss without exceeding 4096 keys in total across its three dictionaries. Otherwise lookup switches to read-only mode. A read-only stage clears its tables if it resolves fewer than a quarter of the positions reaching that stage.

The output list and returned tuple grow with the batch, and direct gaps need only bounded temporary space. For cheap callbacks, costly key comparisons or frequent type changes, the dispatch and bookkeeping can outweigh the work saved.
