# Record dependencies only for scores worth keeping

Create a processor with `make(score, post, initial, k, capacity)` and call
`apply(items, changes)` once per frame. Use `None` for a plain score or
a dictionary for a score that reads fields. Each result is an immutable
tuple of final values, or the best k positions if k is supplied.

## Switching between small batches and scans

Two bounded tables hold source keys mapped directly to final values and
raw scores mapped to post results. Frames longer than the capacity count
key multiplicities. If all distinct keys fit, they can all be retained.
Otherwise, current hits have priority for space. Above twice the capacity
in distinct keys, only repeated misses qualify for new source entries.
A disjoint scan this wide skips admissions entirely if it has at most
one extra occurrence per eight distinct keys.

The transferable optimization is to make that decision **before calling
the score**. Transient misses use an ordinary dictionary accessor. They
create no dependency records to discard. Equal keys still share work
within the frame. A large scan can also reuse the separate post table
when many raw scores coincide. Capacity zero uses only temporary results.

## Exact conditional reads

A retained miss records the fields it reads. A mark on each field puts
it on a short list once, even for repeated reads. After evaluation the
marks clear, the list becomes the key’s forward links, and each field
records the key in a reverse set. Eviction unlinks both directions.

Each patch updates a private dictionary. The smaller of the patch and
the observed field directory supplies the names to check. Only genuinely
changed values invalidate subscribers. If a key survives, all previous
read replies are unchanged. Determinism forces the same next read or
return at every step, including branches. A recomputation records a new
path even if its final value is unchanged.

One order that fits the capacity can retain its answer. On a sparse edit
the processor checks the affected keys present in that order. For ranking,
a changed key is harmless if its best occurrence under both the old and
new scores loses to the previous last winner. At equal scores the earliest
position decides. The position index is built only when needed.

## Ranking and costs

When an oversized frame averages at least four occurrences per key, the
ranker finds the cutoff using key multiplicities. The best k distinct
keys already cover at least k positions if there are that many keys.
Scanning positions admits every higher score and just enough earliest
cutoff ties, including ties from other keys. It can stop as soon as those
places are filled. Other frames use stable position selection or sorting.

For F fields, capacity C and E live read links, logical storage is
O(F + C + E). Set allocation can reflect past occupancy, at worst O(FC)
additional slots. A frame of n positions can use O(n + C) temporary slots
besides links. With expected constant dictionary operations, ordinary
sparse updates cost the patch plus the links of invalidated keys. Clearing
a whole index can also touch the field directory. Eviction may scan O(C)
entries. Comparing equal orders and rebuilding output can each cost O(n).
For d distinct keys the weighted rank path takes O(n + d log(k + 1))
work apart from callbacks and cache maintenance. Large integers also
incur hashing, comparison and arithmetic costs.

Admission thresholds are heuristics. They can miss reuse on a recurring
large scan. Broad changes can rebuild most subscriptions, and cheap
callbacks can cost less than the bookkeeping.

Run `python3 -B check.py` for the hand examples, randomized direct
comparisons, retained replies, cache bounds and reverse-link checks.
The script exits silently on success.
