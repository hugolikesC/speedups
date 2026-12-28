# Repair the projected result before gathering a frame

Each stream owns its field values, a source dictionary mapping items directly to final integers, and a separate dictionary mapping raw scores to projected integers. For a new order, `operator.itemgetter` gathers two or more final values into one tuple, keeping duplicates. Dictionary misses run the missing stage. Hits require no Python callback per position.

## Field changes and hidden thresholds

A watched miss records the distinct field names read and indexes the item under each name. If none of these fields changed, the first read still gives the same value. Inductively every later read and branch agrees, so the final result remains valid. All replacements take effect before any evaluation. A changed control field can switch the dependency set even when the final integer stays constant. The refresh updates these edges before comparing results. Equal read sets need no index edits.

For a repeated order, refresh each affected requested key once. A full reply survives when every projected value is unchanged. A ranked reply can survive additional changes. Let the previous final winner have score t at position p. For each changed projected key, compare the larger of its old and new values with t. If that larger value is below t, or equal to t with the key's first occurrence after p, every copy lies strictly outside the page both times. If all changes pass, the winners and their order are intact. Otherwise gather again. A prior gathered vector remains a witness for its reply even after changes confined below the cutoff, so a new order producing exactly that vector can also reuse the reply.

The plateau check repeats 64 keys twice. Seven consecutive offset replacements change every raw score while integer division by 100 preserves every projected score. With capacity 128 each such frame requires 64 score evaluations and four new projections. It needs no new ordered gather or ranking. The next change moves one key from band zero to one, still below the eight winners in band three.

The transferable step is to separate dependency repair from result assembly. A production runtime can refresh a dirty set, compare at the last observable transformation, then decide whether to expand duplicates or rank. An unchanged output never excuses stale dependency tracking.

## Cost and limits

Order comparisons can scan the whole frame. A repeated order builds its membership or first-position index once on the first repair. Invalidation visits the reader lists for changed fields. Refresh costs include callbacks, distinct read sets and any changed edges. Gathering is linear in frame length. Stable sorting of positions costs O(n log n) comparisons. A small page entirely within the maximum score uses successive forward searches instead, linear in n.

For capacity C and F fields the stream retains at most C source keys, C raw score keys and one order of length at most C with its result data. Dependency links can reach C times F. On overflow the source cache keeps the first C distinct requested keys, and the projection cache keeps roughly half a cache of recent insertions. Frames with more than twice C distinct keys bypass these caches and use local dictionaries and bulk maps at both stages. Zero capacity always takes this path.

Scratch can grow with the current frame. These costs assume ordinary dictionary behavior. Large integer keys can add hashing and comparison work. Eviction, overlapping changes to widely read fields and mostly new items with cheap callbacks can make reuse costly.

Run `python3 -B check.py` to compare complete replies with direct evaluation and full position sorting.
