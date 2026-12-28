# Gather projected values on demand

A repeated integer key often needs just one call to each stage. An empty
dictionary supplies missing entries by computing the score and applying
the projection. For batches with at least two positions, a single
`operator.itemgetter` gathers entries in request order. The first occurrence
of a missing key fills the entry. Later occurrences retrieve the final
integer directly. This avoids a separate pass to find unique keys or build
position lists. Negative and large keys work as ordinary dictionary keys.

For example, gathering keys 4, 7, 4 from an empty table computes two
entries. With identity callbacks the top two positions are 1 and 0.
For a large batch where the maximum occurs at least k times, successive
index searches stop after the first k occurrences and never overlap.
Otherwise a stable descending sort of positions breaks ties by earlier
position. Equal projected vectors can share the same ranked answer.

## Deciding whether to use the table

On a single frame, very short requests go straight through two lazy maps.
For longer requests a sample of up to 64 positions counts repeated keys.
If fewer than one eighth can reuse an answer, the direct path streams scores
into the projection without materializing a score vector.

For multiple frames the first gather fills the table as it goes. If more
than half the positions caused misses, the next eligible batch uses the
sample rule, now counting existing entries as hits too. Sampling continues
during direct evaluation. All decisions and stored values belong to one
job. Sampling only chooses how to compute an answer.

## Field edits

During a watched gather each read subscribes the key to the field. Changing
a field removes every subscribed entry before the next evaluation. If an
entry survives, all its prior reads still agree. Determinism therefore
preserves each branch and the result. A recomputation registers its new
reads. Old subscriptions on other fields can evict the key unnecessarily,
which saves maintaining a second index for removing them.

An unchanged request can replay its previous reply if no subscription was
triggered. A direct reply has no such record, so any effective field edit
prevents replay. Edits are processed even for empty requests.

## Costs and limits

For n positions, ordinary hashing gives linear gathering work plus callback
costs. Each tracked read adds at most one subscription, which can be drained
once. Storage beyond replies includes the fields, retained keys, live or
stale subscriptions and a linear temporary vector. Sorting can take
O(n log n) work. Integer size and hash collisions affect lookup costs.

Distinct cheap items, frequent changes to widely read fields and large
read sets can make tracing and lookup expensive. A sample can miss repeated
blocks or overrepresent a repeated prefix. Distinct keys that happen to
produce equal raw scores still invoke the projection separately.
