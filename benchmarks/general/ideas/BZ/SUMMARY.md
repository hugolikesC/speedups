# Validating cached results by alternating between writes and reads

A report checks a switch before summing 128 cells. Turn the switch off, then import 128 unrelated values. The report now needs just one read. Checking writes from newest to oldest takes 129 lookups to find the switch. Alternating between recent writes and previous reads takes one lookup, one value comparison and two counter inspections. If just one unrelated cell changed, one lookup confirms the result.

## Two ways to check a result

The store holds a fixed array of plain integers and a fixed set of queries. Calls run one at a time without reentry. Each query must terminate, be deterministic and have no side effects. It gets all changing inputs through a tracked reader, which it cannot retain. All writes go through the store. Results are immutable and callers observe their values and order. A clock, an untracked setting or a caller that relies on object identity can invalidate reuse.

Setup copies the cells and query references. The first request runs the query in full. Each read records the cell and its exact value in a dictionary. Repeated reads keep their original position. The cache keeps one such trace per query with its answer and the current write counter. Each write advances the counter and moves the cell to the newest end of a shared ordered map with its new counter value. Repeated writes to one cell share a single entry.

On the next request, consider only writes newer than the saved counter. Start by looking up the most recently written cell in the trace. If present, compare its current value with the recorded one. Restoring an old value also passes. Before looking up each further cell written since validation, compare one more trace entry in first-read order. A mismatch on either side causes a fresh evaluation and replaces the trace. Exhausting either side without a mismatch confirms the answer and updates its validation counter.

This works because every possible change appears among the recent writes. Agreement on the cells shared by both lists proves that all previous reads still agree. Each read then leads to the same next decision, even when a value determines the address of the next read. A floor plan traversal can ignore changes beyond a blocked doorway. A preview can ignore changes to pixels behind an opaque layer.

## Bounds and observed work

Count the distinct cells read last time and those written since validation. Take the smaller count as m. If a value differs, cap m at the first such position in the trace, counting from one. Each side visits at most m candidates. Validation inspects at most m + 1 map timestamps, including lookahead. A fresh execution must reach that first difference before it can diverge. This bounds validation work in logical probes. Dropping a large trace may still release every entry in one request.

For the invoice in `experiment.py`, direct evaluation made 8,448 cell reads over 33 requests including the first. With caching, 28 requests reused the result and five evaluations made 1,280 cell reads. The cache paid for 36 map updates, 59 counter inspections, 32 lookups, four value comparisons and 1,280 trace assignments. It discarded 1,024 entries before teardown. These counts describe one edit sequence.

In a separate test, each batch changed the last report input and then wrote 128 unrelated cells. Both methods made 4,257 query reads over 33 requests. Validation added 8,224 lookups and first-read comparisons combined. Cheap queries with frequent changes can favor direct execution.

## Maintaining a complete view

The programs in `trial.py` update sales order line totals, blend grayscale layers after brush strokes and list the next three stops on each shuttle sign. Each cell records its readers in a bit mask. Changes schedule those readers and clear the mask. Each reader renews its bit on access. The adverse case changes every discount band at once, testing how the index handles a change shared across the order.
