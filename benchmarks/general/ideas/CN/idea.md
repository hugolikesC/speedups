# Sharing a calculation across nonadjacent queued edits

A queue can revisit the same calculation even when **every complete state is
different**. Use the reads of one execution to identify *all* later requests
in a small batch that would follow that execution. Each request keeps its
own reply slot. The caller supplies the view and data without a dependency
list, cache key, inverse update or cost estimate.

## Contract

`coalesce(initial, queue, view)` returns `(tuple_of_replies, final_dict)`,
as does `direct`. Start with a plain integer dictionary. Each entry in the
already available list or tuple of requests is a dictionary of assignments
to existing keys. Apply a whole patch, then observe the result of the same
`view(m)` on that version. Encode any changing arguments in the patch.

The view must terminate, be deterministic and have no effects. It can branch
and compute keys dynamically, but accesses state only through successful
`m[key]` reads. Use exact built-in integers for keys and values. No iteration
over the mapping, identity tests, hidden changing inputs or retaining the
mapping. Replies are immutable and observed by value. Inputs stay fixed.
The consumer receives all answers in order after processing. If callbacks
must run for their effects or an answer determines the next edit, this
batch contract does not apply.

```python
from experiment import coalesce

edits = [{0: i % 2, 1: i} for i in range(8)]
answers, final = coalesce({0: 0, 1: 0}, edits, lambda m: m[0])
assert answers == (0, 1) * 4 and final == {0: 1, 1: 7}
```

Keeping only the final edit would lose the zeros. This batch uses two
executions even though all eight whole states differ.

## How it works

1. In each block of at most 64 patches, log their positions by edited key.
   Keep a bit per unanswered position. Replay **every** patch in order,
   including those with a reply already assigned.
2. For the earliest unanswered position, run the view through a read proxy.
   Start with all later unanswered positions as candidates. At each read,
   intersect them with the positions having the observed value for that
   key. Unedited keys require no intersection. Stop tracking once empty.
3. On the first tracked read of an edited key, start from the current value
   and use its later edit positions to partition the remaining block into
   constant spans. OR the spans for equal values into one mask, including
   returns to a value after intervening edits. Replace the position list
   with this table. No later representative needs an earlier bit.
4. Scatter the immutable reply into every surviving slot and clear its bit.
   Subsequent representatives cannot overwrite it.

After each read, every surviving version agrees on the entire ordered
sequence of keys and values so far. Determinism forces the same next key
or the same return. Conversely, no version with that full sequence can be
filtered out. Thus with `guard=False` the method executes the view once per
distinct read sequence within a block. Different sequences may still
produce equal replies. The sequential updates also give the exact final
state.

The default guard declines blocks shorter than eight or averaging over
four writes per patch. After each four representative calls, it stops
grouping if those four filled fewer than four extra slots. It evaluates
only still-unanswered positions directly. These fixed heuristics use no
timing or application hints and can miss later reuse.

## Costs and replay

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. The demo compares all replies and final states to direct
replay. The checks also enumerate 1,296 short queues, verify distinct read
sequence counts independently, and exercise fallback across prefilled slots
and block boundaries.

All methods copy the initial S fields, apply Q patches containing W writes
and produce Q output references plus the final dictionary. Direct calls
the view Q times. The adjacent cache checks edits against just the latest
read set, recording every read on a miss. Its `checks` count includes
unchanged writes inspected before a mismatch. Clearing the set costs at
most the number of recorded entries.

For grouping, slicing and the size guard cost O(Q). Each enabled block
appends one index per write, grouped by key. Each materialized key costs
one current span plus its later writes, at most one early stopping check
and one stored mask per distinct suffix value. At most W + K spans are
combined for K indexed keys summed over blocks. Each tracked read probes
the index while candidates remain, with at most one mask intersection.
There are Q position checks at most and exactly Q minus actual calls extra
reply scatters. The demo reports direct fallback calls as `bypass`.

With fixed-width masks, bounded integers and expected constant dictionary
operations, total cost is O(S + W + Q + R + C), with R reads and C other
work inside executed views. Extra temporary storage beyond state, replies
and view scratch is O(64 + writes in the current indexed block). Counters
are for the demonstration. Break-even requires the **actual work of the
skipped calls** to exceed the index, mask, proxy, guard and scatter costs.
A read and a mask construction need not have the same cost.

## Deterministic evidence

Every row returns 64 replies. Each full state is distinct in the first
four rows. Visits count basket lines, words or inspected calendar slots.
The last two columns count work of the guarded method alone.

| Case | Writes | Calls direct / adjacent / guarded / unguarded | Visits direct / guarded | Spans / masks | Probes / intersections |
|---|---:|---:|---:|---:|---:|
| Rotating basket quotes | 128 | 64 / 64 / 32 / 22 | 1024 / 512 | 180 / 120 | 144 / 144 |
| Page reflow at two widths | 192 | 64 / 64 / 34 / 29 | 7680 / 4080 | 194 / 71 | 60 / 60 |
| First three free slots, dispersed edits | 128 | 64 / 64 / 18 / 18 | 418 / 151 | 95 / 35 | 142 / 94 |
| Same calendar, edits in scan order | 128 | 64 / 64 / 55 / 55 | 1663 / 1629 | 100 / 40 | 55 / 55 |
| Unique scalar | 64 | 64 / 64 / 64 / 64 | – | 64 / 64 | 4 / 4 |
| Four unique scalars then a constant | 64 | 64 / 5 / 64 / 5 | – | 64 / 5 | 4 / 4 |
| Irrelevant price changes | 128 | 64 / 1 / 1 / 1 | 1024 / 16 | 64 / 1 | 17 / 1 |
| Eight writes per patch | 512 | 64 / 64 / 64 / 64 | – | 0 / 0 | 0 / 0 |

The calendar in scan order saves only 34 visits and still indexes 128
writes. The unique scalar adds work without skipping any calls. The late
constant defeats the guard, while the adjacent cache handles it with five
calls. A cheap view or heavy edit traffic can favor plain replay. These
are work counts, with no elapsed-time conclusion.

## Related techniques

Memoization, dynamic dependency tracking in incremental computation,
run-length encoding, bitmap indexes and shared query execution are existing
techniques. Here the combination uses a single execution's actual reads to
select a possibly disjoint set of queued versions, then discards its index
at the block boundary. No claim of novelty.
