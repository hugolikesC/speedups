# Detect repeated regions in an ordered map

A batch may start with distinct records and end with many copies of a few byte strings. This mapper revisits the decision every 512 positions. Short batches run directly. Before any key operation, the reuse path checks that every element has the same exact built-in type, limited to bytes, strings and integers. Other batches call the function on every position in order.

Each block can replay an equal preceding block. If a new block starts with a key from the previous block and the lookup is empty, the mapper indexes those completed results. Otherwise it copies known answers up to the first missing key. An exactly uniform remainder needs one evaluation.

The mapper samples every eighth remaining key and all of the final eight keys. The adjacent keys help detect cycles that fall between the spaced samples. Repetition or a match with the lookup triggers ordered dictionary grouping. The sample only chooses a route. Actual reuse requires exact key equality, so hash collisions are harmless to correctness. First occurrences are evaluated in input order. The dictionary stores results directly, including false and null values.

A direct map checks its output length because a callback raising StopIteration can silently truncate a map. Both evaluation paths report that error as RuntimeError.

The lookup is local to one call. It clears before adding a region that could exceed 4096 keys. Scratch space covers a bounded number of blocks in addition to the output list and tuple. A short repeated stretch can escape the sample, and one coincidental match can trigger unnecessary grouping. Type checks, hashing and copying can outweigh savings on cheap operations.
