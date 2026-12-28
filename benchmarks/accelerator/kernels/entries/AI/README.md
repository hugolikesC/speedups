# Bulk gathering with shared field dependencies

Each stream maps a source key directly to its final integer. For two or more
positions, a single `operator.itemgetter` gathers the tuple in input order.
A dictionary miss computes the score, looks up the raw integer in a separate
post cache and stores the result. Duplicates hit the same entry even when the
frame exceeds capacity. This moves the per-position loop into the interpreter
and keeps Python callbacks off the hit path.

## Conditional reads

A tracked score receives a scratch dictionary's bound lookup method. The
first read of a name fetches its value from private state and inserts it into
the scratch dictionary. Repeated reads use ordinary dictionary hits. After
the call, the distinct names in first-read order identify a group of keys.
The scratch dictionary is cleared. Each field indexes groups that read it.
Keys with no reads need no group.

Apply every replacement before gathering, including on empty frames. Ignore
equal writes and take the union of groups touched by actual changes. Unlink
each affected group once and evict its keys. On a later miss the score can
choose a different path. This is exact because a deterministic score on a
fixed key sees the same first read and, inductively, the same next read
whenever all previously observed fields are unchanged. A change to an unread
field alone cannot redirect it. Different read orders can create extra groups.

In the six-frame hand check at capacity five, three keys read a selector
and then read the chosen field twice. One of those keys occurs twice. A
fourth key reads nothing. The score call counts follow from the misses
per frame, 4, 0, 3, 0, 3 and 3. That gives 13 calls for 30 positions per
run, compared with 30 calls for direct evaluation. This counts callbacks
only. It excludes the cost of tracing, indexing, gathering and ranking.

## Retention and ranking

On source overflow retain the first C distinct current keys, or all current
keys if fewer, where C is capacity. Every survivor was a valid hit or among
the first C misses. This lets later misses read state directly without
recording dependencies. On post overflow retain the last C distinct inputs
in insertion order. With zero capacity both caches clear after each frame.

A frame of length at most C can retain its order, gather operation, values
and reply. All its keys survive trimming. Equal items with no invalidation
can return that reply directly. Equal gathered values also preserve ranks.
Ranking uses the first maximum for one winner, a stable heap selection
when 32 times k is below the frame length, and stable descending sorting
otherwise. Positions enter in increasing order, so ties preserve that order.
The threshold is a heuristic.

## Costs and transfer

For n positions and m distinct misses, gathering takes O(n) expected
dictionary work plus m scores and at most m post calls. Tracking adds work
linear in distinct reads per tracked call. Updates visit the supplied
fields, affected group references, all names of invalidated groups and their
keys. Trimming can rescan the frame and retained groups. Ranking costs O(n)
for one winner, O(n log k) with the heap or O(n log n) with sorting. These
bounds assume ordinary hashing and unit-cost integer operations.

With F fields and L total names across live groups, retained entries and
references take O(F + C + L) space, with L at most F times C. Hash tables
can retain spare slots from earlier groups. Frame scratch adds O(n) entries
plus temporary dependency storage for up to C more tracked keys. Large
integers add their own storage and arithmetic costs.

A runtime can share the reverse field index across keys with identical
read sequences, even when their scores differ. This helps when many keys
follow a few routes and updates often miss those routes. A shared selector
change can still evict every key. Unique routes, cheap scores and repeated
overflow can make maintenance cost more than recomputation.
