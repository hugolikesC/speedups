# Expire a score on its first relevant field change

`run(score, post, k, payload)` processes a complete job. With no initial
fields it calls `score(item)`. Otherwise it passes a field reader as the
second argument. Zero k returns all final values. Positive k returns the
best positions, with earlier positions winning ties.

## Two ways to reduce tracking

The field updates for this job are already available. One pass over the
replacements builds a history only for fields that actually change after
the first frame. Each version stores its value and the frame where that
value ends. Replacing a value with itself leaves the version intact.
No callbacks run during this pass.

Stable fields live in a dictionary. The first read of a changing field
during a score calculation fetches its current version and installs the
value temporarily. Further reads of that name use ordinary dictionary
lookups. Once the field has no future changes, it stays in the dictionary.
Each score call receives a fresh bound lookup method.

A calculation needs just one expiration date, the earliest end of any
version it observed. Until then, determinism forces each read to get the
same answer and therefore forces the same next choice of field. The
implementation schedules the key once and discards its temporary reads.
At expiration an absent key is dropped. A requested key gets a fresh
calculation with a new date, even if the final value stays equal. This
covers a selector switching between two fields with equal values.

## Sharing answers

Distinct items share the result of postprocessing an equal raw score.
A repeated input sequence with no expirations can reuse the last reply.
For an unchanged sequence with expirations, only affected keys need
attention. If a changed final value stays strictly below the previous
last winning score, none of its positions can enter the ranking. Equality
at the cutoff can change a tie, so it triggers a fresh comparison.
A complete vector equal to the previous ranked vector also permits reuse.

The repeated-read example in `check.py` has eight frames of 64 positions,
32 distinct keys and 16 fields. Seven changes each affect two keys. The
loop therefore needs 32 initial scores and 14 repairs, compared with
512 independent position evaluations. These counts exclude setup,
lookups, tuple assembly and selection.

## Costs and escape hatch

A single frame or replacements averaging at least half the fields per
transition bypass history construction. This path can still group duplicate
items within a frame. The threshold is a heuristic. One frequently changed
selector used by every item can defeat sparse tracking. Many no-op writes
can also cause unnecessary fallback.

With ordinary dictionary costs, preparation is linear in fields, frames
and replacements. The tracked path retains field histories, one pending
date per expiring key, distinct live item results and distinct raw scores
within this job. Input equality and rebuilding a value vector can each
scan a frame. A fresh ranking of n positions takes O(n log n) work, or
O(n) for a single winner. Large integers increase arithmetic and hashing
costs. Short calculations on distinct inputs may favour direct evaluation.
An open-ended stream would need a different invalidation mechanism since
future change dates would be unknown.
