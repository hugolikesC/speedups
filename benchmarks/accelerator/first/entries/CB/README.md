# Record field reads as needed and keep ties in position order

A single frame needs no subscriptions. An insertion-ordered dictionary
collects distinct items, then another collects distinct raw scores. The
calculation can share each stage and still restore every position. If all
raw scores agree, a ranking consists of the first k positions, regardless
of the common transformed value.

Across frames, one dictionary holds final values by item and another holds
post results by raw score. The latter stays valid across field edits because
post depends only on its integer argument. A new order of cached keys can
often be gathered in one operation. All dictionaries belong to this job.

## Field changes

The job checks the trailing frames for the last replacement batch. Before
that batch, reading a field during scoring adds the current item to a set
for that field. Sets are created on the first actual read. No dependency
index is built in advance, and the reader passed to a callback is temporary.
From the last edit onward, the callback reads the field dictionary directly.

An effective change consumes the field's set and removes the corresponding
cached values. A removed item is evaluated again only on demand. If a cached
item survives, all replies along its previous execution path are unchanged.
Determinism then forces the same reads and result, including conditional
branches. An old branch can leave subscriptions to other fields behind.
These may trigger unnecessary recomputation. This trade avoids a second
index for unlinking old dependencies.

## Keeping a previous reply

For an unchanged request, only invalidated members need scoring. A new raw
score may still map to the same final value. Even a changed final value can
leave the top k intact. Suppose the last winner scores 8 at position 5.
An item that rises from 7 to 8 stays outside if all occurrences follow
position 5. An occurrence at position 2 could displace a winner.

The code builds the set of keys through the last winning position only
when a changed value touches the cutoff. It keeps a ranking when every
changed occurrence stays outside the winning boundary both before and
after the edits. Otherwise it rebuilds. A single winner uses the first
maximum. For small k, a tie at the maximum can fill every slot with
disjoint forward searches. A stable descending sort handles other cases.

## Costs and limits

With ordinary hashing, work outside callbacks and ranking is linear in
initial fields, frames, positions, replacement pairs and recorded reads.
Each removed subscription was previously inserted. A rebuilt ranking for
n positions costs at most O(n log n) comparisons. Large integers and hash
collisions can increase operation costs.

Storage beyond the replies includes fields, distinct cached keys and raw
scores, outstanding field and item pairs, and linear space for the current
frame. Many unrelated keys or changing branches can grow these tables.
Cheap callbacks with unique inputs, broad edits and frequent changes among
winners can leave little work to share.

The checks compare complete answers with direct evaluation, including all
729 transitions between three keys with three possible scores each at
three different ranking depths.
