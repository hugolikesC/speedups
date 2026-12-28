# Checking interval repairs and repeated operations

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
trusted files. The script checks each evaluator against a separate model,
including the type and order of every reply. It also checks that updates
and clears return `None`. An assertion failure or an exception stops the
check with a nonzero exit status.

## What the model checks

A production plan contains job slots, with zero denoting a blank. A job
takes its stored duration plus its absolute slot number and any current
machine phase adjustment. The result contains the job count, elapsed work
and sum of completion times. The oracle weights each duration by how many
jobs finish at or after it. Repetition always uses the original slot.
An empty plan segment contributes `None`.

A second view returns the last active override. Later settings can mask
an earlier edit, allowing the same summary object to survive at a parent
node. Removing the mask must reveal the latest hidden edit. The trace
changes one position repeatedly in a clipped final block, then changes
its neighbors before another long query. A short query in between
checks visibility while repair is pending.

The stateful example has a ten-phase cycle and two paths entering it at
different phases. The trace first discovers the cycle at phase 15. Later
requests stop just before, at and just after reaching that phase. At
large counts up to 2⁶³−1 the oracle sums ten arithmetic progressions
for jobs starting inside the cycle. The trace also changes a repeated
item into a blank, restores work there and crosses both repetition cache
limits.

## Scope

The run checked 101 range queries, 320 repetitions, 40 replacements and
three clears per evaluator. All 842 saved replies across the two
evaluators matched after the instances were released. Inputs and
contributions include immutable objects that reject hashing, comparison
and truth tests.

These finite traces do not establish correctness for every callback.
Storage also depends on summary size. For a cycle of m steps emitting one
byte per step, retaining every concatenated prefix can hold m(m+1)/2
logical bytes even though the prefix table has only m nonempty entries.
The audit uses compact summaries and does not measure memory usage.
