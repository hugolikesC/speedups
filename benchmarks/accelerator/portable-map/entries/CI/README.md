# Carrying a map across adjacent blocks

A list of new item codes can turn into a run of repeated codes halfway
through a batch. This implementation revisits the decision to reuse work
every 1,024 positions. It keeps the preceding block available even if that
block was mapped directly.

Short inputs use direct mapping. For longer inputs, every element must have
the same exact type, either int, str or bytes, before any keys are compared
or hashed. All other inputs go through the function in order. An all-equal
eligible input needs only one call.

## When work carries forward

An exact repeat of the previous block copies its output. Otherwise the code
looks at up to 64 keys near the start, middle and end. Four repeats within
the sample or two keys shared with the previous sample trigger lookup.
These thresholds are heuristics. They cannot establish that individual
results match.

For example, a block of distinct codes followed by the same codes in
reverse order can trigger reuse through the shared sample. The algorithm
pairs the earlier codes with their existing answers. This creates an index
on demand without repeating any earlier calculation. A run of mostly new
blocks with disjoint samples can skip index construction entirely.

Lookups consume hits in order until a miss. The remaining keys are visited
in first-occurrence order using an insertion-ordered dictionary. Only
uncached keys need calls. Full key equality resolves hash collisions, and
a stored result can be None or False. The lookup handler encloses no user
calls, so a callback's own KeyError propagates. Direct mapping detects
StopIteration by checking the output length immediately. Explicit calls
translate it to RuntimeError as well.

## Costs and limits

Each call starts fresh. The lookup reserves space for a whole incoming
block and any preceding block that needs indexing. It clears before an
insertion could take it past 4,096 keys. Storage also includes the output
list and final tuple, plus bounded block slices, samples and temporary keys.

The type scan, probes and output copying add work for cheap functions.
A few recurring keys in the sampled positions can trigger needless indexing
of new keys. Repetition outside the samples can go unnoticed. Clearing a
full index can also discard useful keys. The method relies on pure functions
whose immutable results depend only on the input value.
