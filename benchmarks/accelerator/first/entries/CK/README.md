# Reuse repeated items or repeated scores on the first job

The direct path feeds scores straight into the second stage. On a direct
batch of at least 96 items it keeps the first 16 scores. If they contain
at most ten distinct integers, a temporary dictionary computes the second
stage once per distinct score. The loop consumes those first scores and
then the rest of the stream. It never scores the sample twice.

For example, scoring the integers 0 through 159 modulo five gives five
different scores even though every item is distinct. On that first frame
the direct loop calls the scoring function 160 times and the second
function five times. Computing each position independently requires 160
calls to each function.

## When items repeat

A sample of at most 32 items checks for duplicates and overlap with an
existing index or the previous sample. Enough repetition triggers a
dictionary mapping items to final values. A lookup computes both stages
on a miss. When the previous values are still valid, the loop can build
the dictionary from them without calling either function. Little sampled
reuse sends the loop back to direct evaluation. More than half a frame
of misses usually drops the index, with an exception for a watched index
showing substantial overlap.

A watched index can record each field read during a miss. Changing a field
evicts every item registered against it. With all previously read values
unchanged, a pure scorer follows the same branches and returns the same
value. A recomputation registers any new dependencies even if its result
stays equal. Old registrations can cause extra evictions. An index built
without read records is discarded on any actual field change.

## Ordering and costs

Equal ordered values preserve the previous ranking. For small requests
with an index, the loop can return the first k occurrences of the maximum
if enough exist. Searches resume after each match. Otherwise heap selection
or a stable descending sort preserves increasing position among ties.

Sampling costs work even when callbacks are cheap. A repetitive sample
followed by unique items can waste a dictionary. Frequent edits can erase
reuse. An unsuccessful maximum search adds a linear scan before selection.
With ordinary hashing, frame processing takes expected linear work in
items, field edits and registrations visited, plus callback work, any
previous frame copied into the index and ranking. Heap selection costs
up to O(n log k) for k above one and sorting costs O(n log n). Storage
includes replies, adjacent value vectors, fields, temporary scores and
indexed items with their field registrations. Those registrations can
accumulate across frames until invalidation or reset.
