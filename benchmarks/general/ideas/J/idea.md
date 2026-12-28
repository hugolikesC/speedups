# Check the last answer at the edited records

A route planner changes the travel times at stop 8. A local trip of 4 + 28
minutes gives way to an express trip of 12 + 20 minutes. **Every shortest
travel time stays the same.** Checking four entries of the old distance tuple
and one edited record proves this on the second call. No route history is
needed.

The same method applies to a stable dispatch order and greedy text wrapping.
In each case the first call is the ordinary solver. The caller keeps its
immutable output. There is no extra pass to construct an index, record a
trace or learn which changes tend to matter.

```python
from experiment import RANK, ranking, revise

jobs = list(range(0, 1024, 4))
order = ranking(jobs)
order = revise(jobs, order, {6: 25}, *RANK)   # Still between 20 and 28
order = revise(jobs, order, {6: -1}, *RANK)   # Job 6 now comes first
assert order[0] == 6 and jobs[6] == -1
```

## Contract and proof

Use a fixed-length, exclusively owned list of immutable records and a
deterministic, side-effect-free solver. The previous answer must be current.
Supply all changes as a dictionary of indices to replacement records.
Each test sees the original list and complete batch. After checking, `revise`
commits the batch even on a hit. A failed or declined check runs the same
solver on the updated list. Negative list indices go directly to fallback
because they can alias other keys. Keys must be in range.

Each application supplies local tests sufficient to prove the old answer
still correct. A useful pattern is to characterize the unique answer by
conditions. Hold the old output fixed, identify every condition each edited
record can affect, and verify them against the new values, including changes
to neighbors. All other conditions remain true. Uniqueness makes the old
tuple exactly the new answer. The travel example adds a progress test where
equations alone can admit stale answers. After a successful check the caller
can safely use the same tuple on the next call.

To add an application, supply `(solve, valid, bound)`. The call
`valid(rows, previous, edits, index, replacement)` must check the affected
conditions. `bound(n)` gives the maximum number of data accesses for one
check. The proof guarantees correctness regardless of the budget.

Designing those tests is application work. Hidden mutable inputs, insertions
or deletions that change the index space, and outputs that include extra fields
need a new proof or a direct solve. The caller must accept reuse of immutable
objects.

## Three different proofs

**Dispatch order.** Return all job indices in ascending integer priority,
breaking ties by original index. The old permutation remains correct exactly
when all adjacent pairs remain ordered. Find each edited job by binary search
on its old `(priority, index)`, then check both neighbors with the batch
applied. For priorities 20 and 10, changing either alone to 15 preserves the
order. Changing both to 15 reverses it. Testing isolated edits would fail.

**Word wrapping.** Return exclusive line ends for integer word widths 1 to 72,
a single space between words and 72 columns. Charge each word one extra
column and use capacity 73. Each line must fit and be unable to admit its
first excluded word. These conditions force the greedy answer by induction.
Binary search finds the old line containing a change. Also check the previous
line when a first word changes. For widths 70 and 2, shortening the second
word to 1 lets it fit on the first line.

**Travel times.** Every stop on a nonempty ring has three outgoing links at
offsets −1, +1 and −3 with nonnegative integer times. The output lists minimum
times to stop 0 in index order. Route identities are outside the contract.
The direct solver runs Dijkstra on reversed edges. The depot label is zero.
Each other label must equal the minimum of link time plus successor label over
its three links. Only edited origins need checks.

The equations make each label a lower bound on every path cost. To exhibit
an equally cheap path, require each edited origin except the depot to have
a link attaining equality that strictly decreases the label or goes directly
to the depot. Follow an old shortest path up to its first edited origin, then
take that link. Repeat from its endpoint. Unedited segments retain equality
and never increase labels. Each further edited origin therefore has a strictly
smaller label. This process reaches the depot and proves the old labels exact,
even with unchanged zero-cost links. No paths need to be stored.

`check.py` creates a zero-cost cycle that satisfies the old equations at 2
although the correct distance has risen to 8. The progress test rejects it.
It can also reject a harmless change when the only attaining step has zero
cost and leads to another stop.

## Cost and refusal

For `n` records let `h = n.bit_length()`. With `k` edits the policy probes
only if `2 * k * bound(n) <= n`. This conservative rule targets at most half
a scan of logical data accesses. Checks stop at the first failure.

| Application | Direct work | Upper bound per checked edit | Maximum edits tried at n = 1,024 |
| --- | --- | --- | ---: |
| Dispatch | Python stable sort, n key reads | 2h + 8 | 17 |
| Wrapping | One forward pass, n reads | h + 152 | 3 |
| Travel | Heap search, 3n link reads | 5 | 102 |

One probe is a checked edit pair, a source record fetch, a previous output
element or a batch lookup. Accessing fields of an already fetched record
adds no further record probes. Both the original value and overlay lookup
count even when the overlay supplies the value. Dispatch spends two reads
per binary search step, one old key, one edit and up to six neighbor reads.
Wrapping spends h search reads at most, three boundary reads, one edit and
two reads per word on each of two lines. Each line has room for at most 36
words, plus one lookahead. Travel spends one edit and four distance reads.

The initial solver and its output allocation are identical. Both paths also
visit k pairs and perform k writes to commit the changes. Verification uses
constant temporary space. Keeping the old answer can cost up to n integer
slots if a script would otherwise discard it. A declined batch still incurs
fixed size checks and arithmetic. A miss adds its probes to a full solve.
For equal-cost solves, break-even requires `hits × solve cost` to exceed
the combined overhead of attempted and declined checks. The two-call travel
case saves 3,072 reads for five extra probes. Comparisons, heap operations,
arithmetic, allocation and interpreter overhead are excluded, so elapsed
time needs a separate measurement.

## Reproduce and interpret

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10 or
later. The demonstration compares every ordered result, starting cold with
1,024 records. Each cell below gives **direct solver reads / remaining solver
reads + extra probes** across the complete script.

| Script | Dispatch | Wrapping | Travel |
| --- | ---: | ---: | ---: |
| One call | 1,024 / 1,024 + 0 | 1,024 / 1,024 + 0 | 3,072 / 3,072 + 0 |
| Two calls, one stable edit | 2,048 / 1,024 + 28 | 2,048 / 1,024 + 47 | 6,144 / 3,072 + 5 |
| Four calls, two hits and one miss | 4,096 / 2,048 + 137 | 4,096 / 2,048 + 214 | 12,288 / 6,144 + 25 |
| Four calls, three misses | 4,096 / 4,096 + 245 | 4,096 / 4,096 + 348 | 12,288 / 12,288 + 45 |

Every edit in the demonstration changes a record. The newly allocated result
slots in the two-call scripts drop from 2,048 to 1,024 for dispatch and
travel, and from 256 to 128 for wrapping. The baseline and reuse runs start
from identical fixture copies. Counters and saved histories are for testing.

`check.py` independently verifies small baselines by counting ranks, enumerating
legal line partitions and relaxing edges repeatedly. It compares 132,170
ordered pairs of small inputs and runs another 288 update calls.

The dense controls change all records and keep every answer valid. The
policy declines all three, sacrificing those opportunities. The repeated
misses revisit earlier inputs, so a larger history could behave differently.
A late travel failure consumes 510 probes before a 3,072-read solve. Short
scripts with little stability or with no existing answer to keep are poor
fits.

The method draws on familiar ideas from certifying algorithms, incremental
view maintenance and change propagation with early termination. Ordered
adjacency, greedy maximality and Bellman optimality are established checks.
The experiment tests their use with only an existing result and a small
edit batch. It makes no novelty claim.
