# Reversible groups for watched scores

A source key maps to its final integer. A second table shares postprocessing across equal raw scores. Watched keys with the same nonempty set of field reads share one reverse index entry per field. A deterministic callback repeats its path whenever all those field values match, including any repeated reads. Keys with no reads need no invalidation.

## Reusing an edit

Apply all effective edits before evaluating any callback. For each affected group, collect the old values of just its changed fields. On a new state, detach expired groups before retracing active members. Drop expired dormant entries. Branches may now split or merge groups even when their final scores stay equal.

When the same members still read exactly the same field set, keep that field patch and the old **final scores only for members whose answers changed**. An exact inverse edit must change precisely the patched fields in this group and restore all their recorded values. Every other dependency still matches. Swap the sparse scores and reverse the patch, making the next forward edit reusable too. Adding a member or rebuilding the index cancels the history. No inference about an unknown threshold is needed.

In the hand check, six distinct keys occupy eight positions. Increasing gain from zero to one changes all six raw scores and leaves all threshold results fixed. That first step requires six score calls. Restoring zero checks one field and swaps zero scores, skipping both callbacks and ranking. Increasing gain to two moves key 4 across the threshold at two positions. Its inverse needs one score swap and a new ranking.

## Keeping replies exact

Identical ordered inputs can reuse a full tuple when no active final score changes. For ranking, every changed key must lose under **both** its old and new scores against the old last winner. A tie loses only if every occurrence is later. A lazily built prefix set tests that condition. All winners then keep their scores and order. Otherwise rebuild, ranking positions stably in input order. When enough positions share the maximum for a small request, taking the first such positions suffices.

## Costs and limits

With ordinary hash costs, dispatch visits submitted changes and affected field-to-group links. An inverse costs work proportional to those links and the number of stored score differences. A fresh edit also visits affected members, removes old links and pays for actual scoring, read collection, group insertion and uncached post calls. Comparing equal frames, building active or prefix sets, and assembling a reply can each cost linear work in frame length n. Ranking uses a linear maximum scan, a small heap in O(n log k), or a stable sort in O(n log n).

For capacity C and F fields, retained entries take O(F + C + E) space, with E distinct group-to-field links bounded by C times F. Integer storage depends on bit lengths. Temporary storage can add O(n + nF). Overflow keeps the first C distinct current keys, scanning cached memberships and rebuilding links. The post table shrinks to half capacity rounded up on overflow. Oversized orders are discarded. Zero capacity disables tracing and clears both tables after each frame.

Cheap callbacks, unique read sets, large one-way edits and frequent overflow can make bookkeeping dominate. A production runtime could attach this one reversible patch to stable dependency groups and discard dense patches when memory is tight.

Run `python3 -B check.py` for focused cases and 96 seeded streams against direct evaluation and independently sorted positions.
