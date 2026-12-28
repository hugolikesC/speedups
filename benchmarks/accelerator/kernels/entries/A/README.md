# Choosing between direct evaluation and reuse per batch

Create a stream with `make(score, post, initial, k, capacity)` and call
`apply(items, changes)` in order. Pass `initial=None` for a plain score or
a field dictionary for a watched score. With `k=None` the reply contains
all final values. A positive k requests the best k positions.

## Deciding what to run

A direct pass maps the score over every position. It makes a separate
decision for the resulting scores, since many different inputs can have
the same score. A memoized pass gathers completed answers in input order
with `operator.itemgetter`. A dictionary miss runs the score once and looks
up the projection in a second dictionary. Hits skip both callbacks.

The planner observes up to 64 positions, combining a contiguous prefix
and a regular sample of the remainder. Direct work can seed the same
positions for the next decision using spare capacity. For watched scores
these samples retain only keys as evidence of overlap. Their untraced
values cannot serve as answers to later lookups.

For a sample of m positions, the planner counts repeated positions and
distinct keys already seen. It gives repetitions more weight when the
batch is much larger than m, with a cap on extrapolation. Each table learns
separate thresholds from its last measured hit fractions for batches of up
to 64 and larger batches. After at least 75% reuse in a short batch, the
next batch of two to eight inputs can skip sampling.

**Count misses by dictionary growth.** During a gather each distinct miss
inserts one entry. Evict only after measuring the size increase. Subtract
that increase from the batch length to count reused positions without a
counter on the lookup path. A runtime can use this with any insertion-only
pass that retains all new entries through the measurement. The check presents
the same 12 known and 52 new keys to two tables. The table with 64 preceding
hits chooses reuse and evaluates 52 scores. The other evaluates all 64.

## Exactness and costs

Changed fields invalidate their registered readers before evaluation.
Removing a key unlinks all its reads. If none of its previous reads changed,
determinism gives the same first read, the same reply and inductively the
same branches and result. New evaluations rebuild their dependencies.
Temporary entries beyond capacity need no trace because they are the first
discarded. A saved ordered reply requires equal items and either unchanged
fields or a fully traced frame with no invalidations.

Uniformity requires checking the full input. Ranking takes earliest positions
when enough scores share the maximum. Otherwise it uses stable largest-k
selection or stable sorting of positions in descending score order.

With expected constant-time integer lookups, mapping takes linear work in
batch size plus callbacks, changed fields and removed dependency edges.
Ranking adds up to O(n log n) work. Temporary storage is O(n). For F fields
and capacity C each table retains at most C distinct keys, including probes.
A gather saves a frame only if its length fits C and all its keys remain.
A direct pass requires the old key count plus the frame length to fit C.
The fields need O(F) space
and dependency edges can occupy O(F × C). Clearing a table can also cost
its retained size including edges. Zero capacity keeps only field data
between calls.

Periodic order can mislead the sample, and small batches can spend more on
planning than on cheap callbacks. A full table can favor older keys over
new ones. Neither sampled overlap nor hit frequency measures callback cost.

Run `python3 -B check.py` for hand checks, randomized differential tests,
alternating batch sizes, changing dependencies and retention checks.
