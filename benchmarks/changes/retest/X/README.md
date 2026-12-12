# Replaying an ordered row after edits

`candidate.run(evaluate, initial, frames)` yields one fresh output list per
frame under the [changes protocol](../../PLAN.md). It needs Python 3.10+ and
only the standard library. The caller supplies complete edits. All indexes,
copies, learning and output materialization happen inside the run.

The method saves the last nonempty request list and a private result row.
For a tracked computation it records each key read, including missing keys,
in a reverse index from keys to request IDs. A type or value change
invalidates the subscribers. If the ordered requests match and nothing was
invalidated, one list copy serves the entire frame. When the count of dirty
IDs is below one seventh of the row length, a lazily built position index
lets one evaluation repair every occurrence of each affected ID. Larger
repairs gather the row from the cache and evaluate misses.

This works for data-dependent branches. The first different read would have
to be a key seen on the old path, since all earlier answers agreed. An old
subscription that outlives its branch can waste work, but every current
subscription survives until invalidation or a full cache clear. Empty
frames update a pending overlay. Only the final write per key can be
observed when requests resume.

A large burst of invalidations, repeated high fanout or a change to mostly
new IDs can switch execution to direct calls. With some overlap the method
can track only returning IDs. A row containing any untracked answers can
be replayed only when both the ordered IDs and the entire logical state
are unchanged. These fixed heuristics can miss reuse.

Comparing and copying a row still takes linear time. Memory includes the
state with deletion markers, pending or burst keys, cached answers,
historical key–ID pairs and one row with its positions. Long streams of
novel keys can grow the indexes. Cheap calls and frequent changes can make
direct evaluation faster.

Run `python3 -B check.py` in this directory. It compares with eager evaluation
and physical deletion, checking exact types, read values, order, list
ownership and one-frame consumption. Its seven-frame example needs 34
evaluations for 245 positions. This check measures call counts only.
