# Record field reads only for scores that will survive the frame

The source cache maps each resident key directly to its final integer. A second
cache maps raw scores to postprocessed values, so a new key can reuse an old
transformation. Each cache has its own capacity. With zero capacity, both
lookups are local to the call and the field copy alone survives.

## Admission before recording

Count requests in the current frame. Protect resident hits, then admit repeated
misses and just-invalidated keys that occur again, up to the remaining capacity.
New singletons use a trial queue. When every slot is protected, a sweep of
fresh singletons can displace one inactive protected entry to open a trial
slot. Further fresh singletons replace trial entries. A trial hit earns
protection, including on the first replay of a saved frame.

This decision uses only keys and the current edits. It can run before scoring.
For admitted misses, a small reader adds each requested field to a reusable
set. Each unique field gets a reverse subscription to the key. The key holds
references to those subscriber sets for removal. Other misses read the private
fields directly. All occurrences of one key share its result within the frame.

In the sweep check, three keys appear twice as a group, five batches each
introduce 40 distinct other keys, then the three return. Capacity is four.
The three stay protected. Of the 203 distinct keys scored in this example,
only eight require recording, the original three and one trial per batch.
The other 195 still run the score callback. This count follows from the
admission rule. A runtime can use the same split whenever it can decide which
results to keep before evaluating a pure callback.

## Exactness

Apply all replacements before scoring. For each changed field, remove its
subscribers and unlink each from every field it read. This also invalidates
absent keys. Unchanged replacements do nothing. If no recorded value changed,
a deterministic callback receives the same replies up to every branch and
therefore makes the same next read or returns the same value. On recomputation
the new trace replaces the old one even when postprocessing hides the change.

One ordered frame can be saved when its length fits and all keys are resident.
On replay, refresh just the invalidated members and reuse the answer if their
final scores agree. Otherwise gather scores in position order. Stable descending
sorting of positions preserves ties and duplicates. For one winner, take the
first maximum.

## Cost and limits

For n positions and m replacements, ordinary frame work uses expected
O(n + m + d) table operations plus callback work. Here d counts the subscription
edges removed by invalidation or eviction and installed for admissions.
Recording adds a set insertion per tracked read, including repeated reads.
Ranking multiple winners adds O(n log n) worst-case comparisons. A replay
can avoid gathering and sorting, though comparing separate equal tuples can
still visit every position. Large integers, collisions and sparse tables can
raise these costs.

Temporary storage is O(n + C + F) outside callback internals for capacity C and
F fields. Persistent live entries are O(C + F + E) with E at most C times F
subscription edges. Subscriber sets can retain space from earlier peaks.
Cheap callbacks may cost less than the bookkeeping. Frequent edits to shared
fields can invalidate every resident key. Repeated cold values can compete
for protection, and a recurring singleton evicted before its second appearance
never earns it.
