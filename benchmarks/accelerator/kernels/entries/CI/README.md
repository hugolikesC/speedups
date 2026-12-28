# Shared read signatures for online calculations

The processor returns either a complete ordered map or the positions of its top k values. It applies all field replacements first. Each distinct input key needs at most one score evaluation per frame. A separate dictionary shares the second calculation across identical score values, including values from different keys.

## One check for a group

A watched score records the distinct field names and integer values it actually read. Entries with equal sets of these pairs share a guard even when they read the fields in different orders or with different multiplicities. Each entry keeps its own final result. Scores that read nothing need no guard.

A real field change creates a fresh epoch token. The first use of a guard in that epoch compares its saved pairs with the current fields. Both success and failure are remembered for the epoch. Unvisited guards cost no checks. A field that changes and then returns to its saved value while a key is absent permits reuse.

For a fixed key, agreement on every saved read forces the same first observation. Inductively, the same observations force the same next read or return, including branch choices. A failed check requires a fresh score for each requested member. Its new trace can move it into a different group. The last departing member releases the guard.

## Short detours and ordered replies

Up to half the source slots protect returning keys. A small first visit can fill vacant protected slots. Other new keys enter a trial queue. Hits promote trial entries, and excess protected entries return to the queue in recency order. The processor resolves old keys before eviction, so a long prefix of new items cannot evict a later hit within the frame. Overflow keys still share results within that frame.

One fully resident ordered frame of length at most the capacity can keep its answer and a list of keys per guard. An uncacheable detour can leave this layout intact if all its keys remain protected and the detour touched none of them. For example, the checker places four distinct keys in eight slots, then processes four disjoint sweeps of 23 new keys. The four original keys survive. On return, restoring the changed field makes one shared signature sufficient to validate them.

On the same layout, only failed groups need new scores. A changed final value forces a new map. For ranking, if all changes have both old and new values strictly below the old kth value, all prior winners are unchanged and no new position can enter. Changes touching the cutoff trigger ranking again. The stored values are updated either way. Ranking operates on positions, so duplicates remain distinct and ties favor earlier positions.

## Costs and limits

With ordinary dictionary costs, a fresh frame of n items takes linear grouping and assembly work plus callbacks, read tracking and validation. Per epoch, validation inspects at most the sum of the sizes of visited signatures. Layout equality itself can inspect n items. Ranking uses a linear maximum search for one winner, a stable heap selection for small k or a stable full sort otherwise. The latter two take at most O(n log(k + 1)) and O(n log n) work respectively.

For capacity C and F fields, persistent storage includes F current fields, at most C source keys, C post inputs, one bounded layout and the distinct live signatures. The signatures can hold up to C times F pairs. Temporary storage can also include one entry per distinct key and score in a frame. These bounds count references and omit integer magnitude costs. Zero capacity retains only the field values and fixed configuration between frames.

Frequent branch changes and mostly unique signatures can make tracing more costly than fresh evaluation. Protecting older keys reduces admission space for new ones. A useful independent addition to a production runtime is the shared epoch check alone. It can validate a batch of keys without maintaining a reverse list of every key for every field.
