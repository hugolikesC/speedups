# Update positional rankings with occurrence masks

`kernel.make(score, post, initial, k, capacity)` creates a processor. Call
`apply(items, changes)` once per frame. With `initial=None` it uses
`score(key)`. A field dictionary, even an empty one, selects
`score(key, read)`. The processor privately copies the fields and applies
absolute replacements before scoring. Callbacks must be pure and total.
With `k=None` the result is a tuple of projected values. A positive `k`
returns that many positions, highest projected value first and earliest
position first on ties. Each returned tuple remains valid across edits.

## What changes

The processor caches the result for each key and separately caches
`post(raw)`. It records which fields each evaluation actually read. If all
those values are unchanged, a deterministic callback follows the same
branches. Changed fields invalidate the union of their readers. A live
invalidated key gets fresh dependencies even when its final value stays
equal. Repeated occurrences share that evaluation.

One integer per active key marks its positions with set bits. For rankings
another mask per final value groups tied positions. A moved or rescored key
toggles its old positions out of the old group and its new positions into
the new group. XOR cancels coincident departures and arrivals, including
swaps between equally valued keys. For full replies a changed position
needs a write only for its arriving value.

The last winner defines a score and a position. If no group changes above
that score and the tied group keeps the same bits through that position,
the entire ordered answer is still correct. Otherwise the processor visits
scores in descending order and extracts low bits first. It reuses ordered
prefixes of large ties until the corresponding mask changes. In the
192-position check, a field update moves one key's 24 occurrences between
two losing groups. Raising it again creates a tie that changes which 12
positions win. The cutoff test accounts for both cases.

## Costs and limits

For a retained frame of length n, initial construction visits n sites.
With d keys and g scores, each mask operation can touch up to the number
of machine digits in n bits. Ranking may sort g scores and emit k positions.
Inserting or removing a score in a sorted list can shift O(g) references.
Broad changes defer a fresh sort until selection needs it.

On a stable order, invalidation visits the supplied changes, affected
reader lists and old dependencies, then records fresh reads. Mask updates
visit affected keys and values. Comparing equal tuples can still take O(n).
For equal-length edits, tuple slices skip unchanged blocks of 32. Interior
insertions and deletions can shift a common suffix with one mask translation
per key. Dense edits rebuild. A changed full tuple costs O(n) reference
copies, and dense writes use a full lookup pass. Cheap callbacks, mostly
distinct scores and frequent reorders can make these indexes costly.

The two caches each retain at most `capacity` entries. Fields and dependency
edges use O(F + E) records for F fields and E distinct cached key-field
pairs, with E at most F times capacity. Ordered storage uses O(n) references
plus at most d + g position masks and one cutoff mask, each at most n bits.
Frames longer than capacity or 4,096 skip ordered storage and use a stable
sort for rankings. Within-frame tables may grow to the full input size.
Zero capacity keeps only field data between calls.

A runtime with trusted position edits can feed them straight to the mask
update and cutoff test, avoiding tuple comparison and block discovery.
Run `python3 -B check.py` for direct comparisons, retained answers, cache
invariants and all ordered transitions among 24 tiny tied states. The
check exits silently on success.
