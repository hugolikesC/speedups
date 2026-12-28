# Finding reuse between two stages on the first batch

`run(score, post, k, payload)` takes initial field pairs and a sequence of
frames. Each frame supplies replacement pairs followed by integer items.
With fields, the first stage calls `score(item, read)`. Otherwise it calls
`score(item)`. Both stages must be pure and total. The reply contains every
frame in order, with all final values for zero k or the k best positions
for positive k.

## A second opportunity to share work

New inputs may have the same score. The planner examines the actual scores
before calling `post`, independently of the decision for the input keys.
Every score computed for this decision contributes to the answer. No trial
calls or previous jobs are needed.

For example, one check sends 512 distinct integers starting at zero through
a remainder modulo 64 followed by subtraction from 9. The first 32 scores
are distinct. The next sample, starting at position 256, repeats 16 of them.
The first frame therefore needs 512 score calls and 64 post calls. Moving
all inputs up by 512 leaves the entire score sequence unchanged, so the next
frame can use those same conversions.

## When a dictionary is worth trying

Batches shorter than 16 use the direct path unless an entire answer can be
replayed. For each larger input or score sequence the planner examines up
to 32 leading keys. On sequences of 128 or more it checks 16 middle keys
too if the prefix had fewer than four repeats. Four repeats suffice for
these longer sequences. Shorter ones need a higher fraction of repeats
because there are fewer remaining calls to save.

Across frames, a match for at least half the distinct leading keys can
justify using a retained dictionary or indexing the preceding results.
The comparison uses the existing dictionary when small enough, otherwise
the preceding prefix. A retained dictionary can start with at most three
times the current sequence length. Building one from saved results requires
a previous sequence at most twice as long.

These tests only decide whether to build or use an index. A hit requires
exact integer equality. Each missing key is evaluated once on the indexed
path and its result is copied back to every matching position. Every real
field change discards input reuse before any scores are computed. The
conversion dictionary depends only on raw integers and survives edits.
Mutable tables and intermediate lists stay inside one call.

## Ranking and costs

For small k on a large frame, the kth best value in a regular sample is a
lower bound for the full kth value. The stride never exceeds the integer
quotient of frame length by k, so at least k samples exist. Positions
strictly above the bound start in ascending order and are stably sorted by
decreasing value. If needed, successive searches for ties resume after the
last match and fill the remaining places in position order. A single winner
uses the first maximum. Other rankings use a stable full sort.

With ordinary hash costs and bounded integers, work outside callbacks and
ranking is linear in total input size. Ranking n positions costs at most
O(n log n). Apart from saved replies and fields, storage is linear in the
largest frame. Large integers and hash collisions can add work.

The probes can miss repetition. In the same 512-item example, a remainder
modulo 96 gives disjoint samples despite repeated scores. A repetitive
prefix can also lead to indexing a mostly unique tail. Cheap callbacks can
make both probes and intermediate storage costly. Unrelated field edits
discard useful input work, and a poor ranking sample can leave nearly all
positions to sort.

Run `python3 -B -bb check.py` for hand cases and seeded comparisons against
fresh evaluation and a full sort of the positions.
