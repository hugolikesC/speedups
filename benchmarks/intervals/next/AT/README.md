# Repairing interval summaries from both boundaries

`candidate.make` accepts the reference class and the usual interval
constructor arguments. It builds an independent evaluator for trusted,
sequential calls. The input items and contributions must be immutable.
Scans must split exactly at any position, passing the outgoing state to
the next scan. Joining the contributions in order must be associative
with the supplied two-sided identity. Callers observe values only.
Input validation and reentry checks are outside this implementation.

## How a query uses the index

Long queries peel aligned subtrees from both ends of the covered block
range. The right-hand list is reversed before evaluation. Scans therefore
still run in logical left-to-right order with absolute offsets, even when
composition is noncommutative. Each block can also retain a suffix and a
prefix with their exact bounds and incoming states. A changed interior
can change the state reaching an untouched right edge, so matching the
offsets alone would be insufficient. Short queries use the scanner
directly on a cache miss. Empty queries preserve state and identity.

The first nonempty edit batch copies the input tuple to a list. Edits
commit in order. Only writes of the identical object are skipped. A write
drops the item's repetition table and retires its block's two edges. A
byte flag queues each modified leaf once across consecutive batches.

On the next nonempty query, the evaluator processes queued nodes one level
at a time. Moving the left boundary up rounds inward to the next complete
parent. Moving the right boundary up excludes any incomplete parent.
Inside these boundaries a single-state summary can be recomputed immediately.
If it returns the identical immutable contribution, its ancestors receive
the same input from this child. Propagation along that path stops. Another
changed child can still schedule the parent once. Outside the boundaries
or with multiple possible states, the evaluator drops affected entries
and recomputes them only on demand. A cached parent requires all its
nonempty children, so an absent cell ends propagation too.

If every block has a write, the next query scans directly and defers
rebuilding the tree. A bounded cache of exact answers survives disjoint
edits, tested at block granularity. `clear()` drops all summaries and
pending work while retaining committed data.

## Costs and limitations

For B blocks, the lazy flat tree and flags take O(B) slots, including
padding. Each tree cell holds at most 16 state entries. For d changed
blocks, the union of their ancestor paths contains O(d(1 + log(B/d)))
nodes. The actual work also includes callback costs and filtering up to
128 exact replies. Filtering uses binary search over at most 128 sorted
dirty block numbers, or searches the byte flags for larger batches.
A warm indexed range needs O(log(B+1)) nodes and up to two partial scans.

Repetition uses binary lifting per position. A column stores powers of
two from one incoming state. The next power composes the previous power
with the same length from the resulting state, always at the original
index. For S states and count c, cold work is O(S log(c+1)) plus callback
costs. At most 128 positions retain columns of up to 63 entries per
reached state and 64 exact repetitions per position. Limits count entries.
Large contributions and cache eviction can be expensive.

The method can lose when joins always allocate fresh objects, when each
query starts in a different state or when narrow requests have little
reuse. Block invalidation can discard an edge even if the edit fell
outside that edge. Marks, array allocation, slicing and iteration over
queued nodes all cost work.

## Replay and operation counts

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later.
The checks include ordered opaque traces, partial last blocks, interleaved
edits, zero-length calls, huge repetitions, independent engines and
retained answers.

After warming a 4,096-item minimum reduction with width 16, the check
changes the leading item of 32 scattered blocks. Each new block winner
still loses to its left sibling. Both engines scan 512 items on the next
full query. The reference performs 127 joins and this evaluator performs
32. With new winners in every other block both perform 255 joins. When
every item changes both scan all 4,096 items without joining.

In the two-state example, two interior edits preserve the state reaching
the right boundary of a warmed range. The reference scans 510 items and
this evaluator scans 256. The difference is the two 127-item edges.
A subsequent edit changes that incoming state and forces a fresh right
edge scan. These are callback counts on the specified examples.
