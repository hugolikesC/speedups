# Reuse results before and after preparation

Consider two inventory rows, `401| Desk Lamps ` and `402|DESK LAMPS`.
Taking the field after the separator, trimming it and converting it to
lowercase gives the same bytes for both rows. A second operation changes
`desk lamps` into `desk-lamps`. When the second lookup is active, the
second row can reuse that final result despite its different stock code.

## Two independent lookups

Both tables start empty on every call. A repeated input can skip both
operations. On an input miss, the prepared value gets its own chance to
skip the second operation. Only successful results enter a table.

Each table has at most 1,024 slots, split across parallel lists of keys
and results. Low hash bits select one slot. A hit needs an exact type
match followed by value equality. Only plain integers, strings and bytes
can be keys. Other objects pass directly through the corresponding stage.
In particular, a boolean cannot hit an integer entry and text is never
compared with bytes. Empty slots contain no eligible key, so any result
including None or False can be stored. A collision replaces a prior entry
and may cause extra work.

## Limiting missed lookups

Batches shorter than 16 positions use nested maps. Otherwise each active
table counts hits over blocks of up to 64 positions. The second table
counts only positions that reached preparation. A hit fraction below
one in sixteen pauses that table for 128 positions. Consecutive poor
blocks extend the pause to 384, 896 and then 1,024 positions. A successful
block resets the delay. These choices are heuristics. A burst can pass
during a pause, and inexpensive callbacks may cost less than the lookups.

When both tables are paused, nested maps evaluate the intervening slice.
All paths resolve the current result before starting the next input.
A callback raising StopIteration can silently shorten a map, so each
mapped span checks its output count before proceeding. Short output and
explicit StopIteration both cause RuntimeError. Other errors propagate,
including a callback's KeyError.

The tables and temporary slices have bounded size. The output needs one
reference per input. Correct reuse assumes pure deterministic operations
on immutable values. No keys or answers carry over to another job.
