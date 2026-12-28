# Reuse where the values repeat

`candidate.run(score, post, k, payload)` starts with no results, training or
timers. A job can move between fresh items, repeated items and fresh items
that produce repeated scores. Each frame contributes its complete answer.

## Decisions inside a job

An equal batch under unchanged fields reuses the last reply. Below 24
positions a new batch goes straight through both callbacks. Otherwise the
processor samples up to 32 actual keys, including short runs at each end
and a spread of interior positions. The ends help detect sliding windows.
If enough keys repeat within the sample or overlap the last sample, it
tries a table of final values by item. A prior batch can seed the table
from answers already computed. A hit skips both calls.

When items look fresh, the processor maps the first callback without a
lookup per item. It tests the resulting scores for repetition using the
same rule. A small score vocabulary can justify caching just `post`.
An identical ordered score sequence reuses the entire previous reply.

For example, take 192 consecutive items starting at zero and then another
192 starting at 7000. With `score(x) = x % 7`, all 384 items are distinct.
The first score sample contains repeats, so the table needs seven calls
to `post`. The second score sequence matches the first exactly. This
gives 384 score calls and seven post calls by construction. Fresh evaluation
would call each stage 384 times. These are call counts only.

For a sample of m positions in a frame of n, the admission threshold
scales as m squared divided by n, rounded up and bounded between two
and a third of the sample rounded up. This is a heuristic. Once a table
exists, the processor can check sampled keys directly against it. If a
lookup pass adds more than half a frame of entries, fills the table or
grows past four frame lengths, the table is discarded. For the next
comparable frame at least a third of the sampled positions must repeat
within that sample before the processor tries another table.

## Why the answers agree

All cache hits require exact integer equality. Sampling never supplies a
value. An effective change to any field invalidates all item results before
scoring, even for a field used only on a conditional branch. Each watched
call receives a fresh reader over the current fields. Only the pure mapping
from raw scores to final values can cross a field change without rescoring.

Ranking operates on positions after projection. For one winner, the first
maximum wins. For up to four winners on longer frames, replacing each
selected value in a private list with one less than the minimum preserves
all remaining ties. Otherwise a stable descending sort keeps the original
index order among equals. Equal final vectors also give equal rankings.

## Costs and limits

The two stages can each use a table capped at 4096 entries. Working space
also includes the current fields and a constant number of frame-sized
vectors, plus returned answers. With ordinary hashing the mapping work
is linear in frame length plus edits and callback costs. General ranking
adds O(n log n) work. Large integers and hash collisions cost extra.

Repeated endpoints can hide a fresh interior. A stride can miss a repeated
pattern or overstate it. A changed unused field can discard useful work.
If both stages see new values, probing and storing the intermediate vector
can cost more than a direct nested map.

Run `python3 -B -bb check.py` for hand cases and differential checks
against independent per-position evaluation and a full sort.
