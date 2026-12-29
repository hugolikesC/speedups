# Reusing results before and after preparation

A shelf label maker gets `17/elm`, `18/ash` and `19/elm` as byte strings.
Preparation extracts the wood name. Formatting produces `SHELF ELM`,
`SHELF ASH` and `SHELF ELM`. A repeated row can skip both operations.
Even if every row number is unique, repeated names can skip formatting.

## Choosing which lookups to keep

Jobs shorter than 24 positions use nested maps directly. Longer jobs
start each interval by processing 24 positions with both lookups enabled,
or as many as remain. This work supplies actual output. A lookup stays
enabled for the rest of the interval if at least a quarter of the
positions reaching it were hits. When neither qualifies, the remainder
uses nested maps. Tables can retain evidence across intervals, so repeats
need not occur together in one sample.

Intervals start at 63 positions. With a stable choice they grow to 127
and then 255. Longer intervals cycle from 511 down to 488 positions to
shift the sample across periodic traffic. A change resets the length
to 63. After the sample, an enabled scan ends at 24 consecutive misses
and the next position starts a fresh sample. This limits work after
a misleading burst. Direct processing can skip at most 487 positions
between samples.
A short repeated region can still fall in that gap. Varying the spacing
cannot guarantee that samples will catch every recurring pattern.

## Exact answers and errors

Each stage has separate dictionaries for exact integers, strings and
bytes. Each lookup checks the key's exact type. A run of one type can
use the same dictionary method until the type changes. Other objects
bypass that lookup entirely. A new key gets the current output position
and a hit points to an earlier completed answer. This works for unhashable
answers, false values and `None`. Each position can add at most one key
per stage. A stage clears its tables if adding the whole interval could
take it past 4,096 keys in total. All state belongs to one call.

Both paths resolve the current answer before preparing the next item.
The code catches no lookup exceptions. Callback `KeyError` passes through.
An explicit scan translates `StopIteration` to `RuntimeError`. Nested
maps can silently stop on that exception, so the direct path checks the
exact output length before doing more work. In that case the map has
already consumed the original exception.

Cheap functions, frequent type changes, hash collisions or little reuse
can leave the checking and insertion costs higher than the saved work.
The hit test reflects repetition alone and cannot estimate callback cost.
