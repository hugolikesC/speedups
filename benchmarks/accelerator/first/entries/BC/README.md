# Track changing field reads with dictionary insertion order

The complete job is available at the start. A job with at most two frames
of fewer than 16 positions each goes straight to direct evaluation. Otherwise
the first three frames supply a set of requested keys. If fewer than a
quarter of those positions are repeats, or the sample is empty, the job
also runs directly. This choice affects cost only. No callback runs to
estimate reuse.

An unchanged sequence of identical requests with distinct keys needs just
one reply. For other jobs with fixed fields, the sample set expands to cover
all requested keys. The program evaluates the composition once per key
and gathers the answers in order.

## Watched jobs

The first edits go into a private field dictionary. A pass over later edits
records the last assignment to each name. Fields with future assignments
move to a separate table holding their current value and a list of users.
All other reads are ordinary dictionary hits.

On a result miss, the first read of a changing field inserts it at the end
of the field dictionary. Repeated reads find the value there. After the
score returns, successive calls to popitem remove just these additions in
reverse insertion order and register the item once per name. This avoids
allocating a read set for each score. The reader itself lasts one call.

Each effective replacement drops the listed results before any items are
evaluated. After a field's last assignment it stays permanently in the
dictionary. A conditional branch cannot change without a change to an
earlier read. Recalculation registers the new reads even when the final
value stays equal. An old subscription on another field can cause an
unnecessary eviction, which is safe.

An identical request can reuse the previous reply if no result was
evicted. A changed request with the same ordered scores can reuse the
previous ranking. Otherwise the first maximum wins for one position, and
a stable descending sort preserves position order for ties.

## Costs and limits

With ordinary hash costs, bookkeeping is linear in initial fields, edits,
positions and recorded reads. Each subscription can trigger at most one
removal attempt. Ranking n positions costs O(n log n) for multiple winners.
Beyond answers and a frame of scratch space, storage scales with the fields,
distinct requested keys and outstanding subscriptions.

The sample can miss late repetition. A single shared selector changing
every frame can invalidate everything. Cheap callbacks, very large integer
keys and many short-lived dependencies can make direct evaluation preferable.
