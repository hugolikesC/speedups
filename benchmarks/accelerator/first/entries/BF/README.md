# Record field reads when a request returns after an edit

The first frame needs only a copy of the initial fields and a look at up to 24 item keys. If at least a quarter of that prefix consists of repeat occurrences, a dictionary computes a final value on the first miss for each key. Otherwise the loop evaluates each position directly. Neither route builds a dependency index for the first frame.

An unchanged request with no effective edits reuses its reply. If both ends of a new request occurred in the previous one and no field changed, the loop can pair previous keys with their saved final values to seed a table. An effective edit discards any table built without tracking.

## Tracking changes

When requests overlap, at most half the fields changed and another frame remains, the loop can record dependencies during the needed recalculation. Each read adds the current item to a set for that field. A replacement that changes a value consumes that set and evicts its members. A key that survives has the same answers to every read on its previous path. Determinism therefore forces the same next read, branch and result. This includes calculations that read nothing.

For example, an item might use a selector to choose one of two equal offsets. A selector edit evicts the item. Computing it again records the newly chosen offset even when the output stays equal. A later change to that offset now reaches the item. Membership in the old offset's set may linger and cause an unnecessary eviction. This saves a second index for removing old links.

At each frame boundary any retained table covers the last request. During an edit the table can only shrink, so unchanged size proves that no resident was evicted. Equal requests can then reuse their entire answers. Otherwise a gather restores duplicate positions in order. Ranking uses the first maximum, stable heap selection or stable descending sort. Equal final vectors reuse the previous ranking.

## Costs and limits

With ordinary hash costs, work outside callbacks and ranking is linear in initial fields, replacements, input positions and recorded reads across the job. Each subscription removed was installed by a read. The two overlap probes can each scan the preceding row once. No position triggers more than one call to either callback. Ranking a row of n positions takes linear work for one winner, O(n log k) for small k or O(n log n) for sorting. Large integers and hash collisions can raise costs.

Beyond answers, storage covers fields, row-sized buffers, cached keys and distinct field-to-key links since the last rebuild. The loop retires tables after sufficient accumulated fills or a disjoint prefix. Losing over half a table also stops tracking for that update. A single field causing such a loss discourages tracking when it changes again.

These are heuristics. Two overlapping endpoints can hide a new interior. Rapid branch changes can leave many obsolete links, and a previously disruptive edit can become cheap. Brief jobs may end before tracking pays for itself.
