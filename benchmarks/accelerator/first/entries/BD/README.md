# Decide what to reuse while producing answers

A repeated item can save both callbacks. Two different items can also
produce the same score and save just the second callback. For example,
many delivery routes could share a distance band, with one calculation
per band to estimate the number of stops. The runner considers those two
opportunities separately.

For fewer than 256 positions it composes two lazy maps and collects the
results directly. On longer batches it starts computing answers immediately.
The first 16 positions populate two small dictionaries, one mapping items
to final answers and one mapping scores to final answers. Only a new item
reaches the second dictionary. Repeated items therefore cannot inflate the
observed benefit of sharing the second stage.

A stage with hits on at least a quarter of its requests continues for the
next 64 positions. An item sequence can also qualify for this check if
its first item occurs among those next 64 positions. This bounded look
ahead catches cycles longer than the initial sample. No callback runs
ahead of its position. Each admitted stage with requests must again meet
the quarter threshold to continue. Dictionary growth counts misses exactly
through these checks. Each dictionary retains at most 512 entries, keeping
the earliest keys even during a long run of misses. The thresholds are
heuristics. Every answer produced during a check contributes to the reply.

## Correctness

All replacements take effect before scoring a frame. The reader passed
into each watched call observes that fixed field state. Within the frame,
equal items must give equal final answers, even through conditional reads.
Equal score values must give equal post results. A missing entry triggers
actual computation. Zero and negative answers are valid hits. Disabling a
dictionary changes only how often a callback runs.

The dictionaries belong to a single batch. The only reuse between frames
is an entire previous reply when the ordered items are equal and there are
no replacements. With one winner the first maximum wins. Otherwise a
stable descending sort of positions preserves the original order for equal
scores. Unranked replies include every occurrence.

## Costs and limits

Initial fields and replacements cost work proportional to their counts
under ordinary dictionary hashing. Comparing adjacent requests can inspect
the entire item tuple. Apart from callbacks and integer costs, per-frame
work is linear for all values or one winner, and at most O(n log n) for
multiple winners. Materialized results and sorting need O(n) space in
addition to the fields, saved replies and bounded dictionaries.

Cheap callbacks can cost less than sampling and hashing. A repetitive
opening followed by unrelated items can leave unnecessary lookups on the
entire tail. Cycles longer than the sample can be missed, and popular keys
arriving after the tables fill cannot enter. Even an irrelevant field edit
prevents replay. Short batches skip partial reuse altogether.

The checks compare all replies with separate per-position evaluation and
a full sort, including tied scores, branch changes, misleading samples,
integer hash collisions and randomized jobs.
