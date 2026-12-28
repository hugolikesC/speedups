# Direct evaluation with selective duplicate suppression

The job starts without a training pass. A plain batch normally uses two nested
maps. A watched batch evaluates both functions with the current fields. Two
small checks can avoid work before either path calls the functions.

## Repeated batches and bursts

The engine compares the complete ordered item tuple with the last two batches
it evaluated. A match reuses the whole reply and reserves it in another slot
until a different batch repeats or an observed field changes. For example, if
a dashboard requests the same report twice, runs several unrelated reports,
then returns to the original, those one-off reports leave its slot intact.
An exact hit also skips ranking. The comparison uses integer equality, including
every duplicate and its position.

For a different batch of at least eight items, the engine probes the first,
middle and last keys in any existing value table. Two hits suffice to use it.
Otherwise the engine samples up to 64 leading items. It starts a table if at
least a quarter of the sample positions are repeats or at least half its
distinct keys occurred in the preceding sampled direct batch. In the overlap
case it seeds the table from already computed results, taking at most the new
batch length from a previous batch of at most 2,048 items. Other direct batches
leave the table alone. This lets a run of unrelated keys pass without evicting
all previously useful items.

The table holds at most 2,048 exact item keys and their final values. A miss
evaluates the requested item even when the table is full. Later positions
still produce separate outputs. The sample only controls admission. It cannot
authorize a match by itself.

## Changing fields and order

With multiple watched frames, a dictionary records each field's value on its
first read. Each score call receives a bound lookup only for that call. Changes
update the live fields before evaluation. Changing a recorded value clears the
observations, item table and batch matches together. If all recorded values
stay equal, every prior computation sees the same answers to its first read
and each subsequent conditional read. A new branch can first appear after
a relevant change or on a new request. Previously unread fields always come
from the current state.

For positive k, equal final value tuples imply equal rankings even across
an invalidation. Otherwise the first maximum wins for k equal to one. Larger
requests use a stable descending sort of the original positions. All state
belongs to one call.

## Costs and limitations

For n items, comparisons and evaluation take linear work with ordinary hash
costs, plus the actual callback work and field updates. Sorting costs up to
O(n log n). A batch hit can still compare n integers. Beyond the input and
output, storage covers the current and previous value tuples, sorting space,
the live and observed fields, bounded samples and the item table.

A repeated prefix can hide an unrelated tail. A unique prefix can hide many
duplicates later on. A full table can miss a new working set and a change
to one observed field can discard many independent answers. Small, cheap,
unrelated requests may spend more on these checks than they save.
