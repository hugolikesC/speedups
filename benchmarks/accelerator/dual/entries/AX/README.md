# Finding reuse after a changing prefix

A shelf list can contain distinct codes such as `NORTH/2` and `North/4`.
The first function extracts the lowercase zone. The second turns `north`
into `North aisle`. Both shelf codes need parsing, but the second can share
the first heading. An exact repeat of the shelf code can skip both functions.

## Choosing where to look up answers

Batches shorter than 32 use a direct map. Longer batches use groups of up
to 128 records. The first 16 positions of a group try both lookups while
producing real answers. Groups of at most 32 use both throughout. A hit at
one stage keeps that lookup active for the rest of the group. If neither
stage has a hit, the remaining records go through two nested maps.

Tables survive group boundaries. Even a period longer than the sample can
produce a hit in a later sample. Alternating spans of 128 and 120 shift
the samples relative to regularly spaced headers. Shorter groups near the
end give new repetitions more chances to be noticed. A quiet start never
disables reuse for the entire batch.

## Exactness and costs

Each stage selects its first eligible type in a group. Only exact integers,
strings or bytes of that type enter its dictionary. A change of selected
type clears that dictionary before lookup. All other values pass through
without hashing or comparison at that stage.

Each entry records the position of a final answer. A hit reads a completed
earlier position, so even false, null and unhashable answers need no special
representation. A miss completes both required operations before the next
record starts. Callback errors propagate. A short map result detects a
callback raising StopIteration, which becomes RuntimeError.

Each table reserves room for the next group by clearing if it could exceed
4096 keys. Apart from the output and tables, temporary slices are bounded
by the group size. Cheap callbacks, sparse hits, changing key types and
hash collisions can make lookup overhead dominate. A repeated stretch can
fall between samples, and an isolated hit can enable unnecessary indexing.
These choices affect work without changing the result.
