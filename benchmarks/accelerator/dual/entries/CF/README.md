# Choosing where to reuse results during one batch

A print list contains a job ID and a label quantity. Parsing gives the quantity. Rounding up by twelve gives the number of sheets. Jobs A, B and C requesting 25, 12 and 25 labels need 3, 1 and 3 sheets. Even with distinct IDs, a recurring quantity lets the program reuse the sheet calculation.

## Choosing a route

Below 64 positions the implementation uses two lazy maps. For a longer job it processes a prefix of 8 to 64 positions, recording completed answers by input and by intermediate value. A hit on the input skips both calls. A hit after parsing skips only the second. The prefix produces actual output in order.

With no hits, the rest normally runs directly. If at least 32 prefix lengths fit in the job, the direct pass pauses halfway through and tries another half-prefix of lookups. This gives a later group of repeated values a chance even after a unique start.

When there are hits the implementation keeps the table with more observed hits, favoring the input on a tie. The allowance for misses starts at the prefix length. Each hit adds seven credits if the balance is below that starting level. After H hits on this route, the table can spend at most the initial allowance plus 7H misses. One hit every twenty positions therefore leads back to direct evaluation. A miss on a full 4096-key table also ends reuse.

## Correctness and costs

Each dictionary accepts one exact type chosen from int, str and bytes. A type check precedes every lookup, so unrelated objects never undergo hashing or comparison, and equal numeric values of different types stay separate. Dictionary membership works for false or unhashable results. A change of key type during the selected route completes the current position and switches to direct evaluation.

The lazy maps share the input iterator. Each position finishes before preparation of the next. Callback errors propagate. Explicit StopIteration becomes RuntimeError, and length checks catch premature exhaustion of a map before more work can begin or a partial result can escape.

The two initial tables hold at most 96 keys apiece. Only one can grow. Apart from those tables, long jobs accumulate output references before making the tuple. Mostly new keys pay for the initial lookups. Late repetition can go undetected, and a hit count cannot tell which callback is more expensive.
