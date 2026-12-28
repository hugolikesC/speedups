# Reusing an optimal plan across tighter constraints

Each job supplies **all queries in one batch** against fixed data. The result
is a tuple of exact objective values in the original order, including repeats.
The queries have no side effects. This method can reorder them internally.

## One certificate for three applications

Express each query as a tightness x. Increasing x may remove feasible plans
and cannot change the objective of any surviving plan. A solver returns an
optimum and the largest tightness through which its chosen plan stays feasible.
For any intermediate query that plan still attains the old value. No better
plan can appear, because it would already have been feasible at x. This proves
the whole interval even when a fresh solver would take different branches.
A tied optimum with a longer interval could save more work. Any optimum works.

| Tag | Data and query | Output | Certificate |
|---|---|---|---|
| `route` | Nonempty graph in topological order. Each vertex lists (later vertex, capacity, fee) edges. Query shipment weight. | Minimum fee from vertex 0 to the final vertex, or None when unreachable | Smallest capacity on the chosen path. Unreachability persists. |
| `schedule` | Unordered (start, end, pay) jobs with start < end. Query minimum turnaround between selected jobs. | Maximum total pay on one machine | Smallest gap between consecutive selected jobs. Zero or one job imposes no bound. |
| `signal` | Ordered integer samples. Query maximum permitted range within each contiguous segment. | Minimum number of segments covering the signal | Negate tolerance to get x. The certificate ends at the negative of the widest segment's range. |

Use tuples throughout. All numbers are nonnegative integers below 2⁶⁴,
except samples may be signed with the same magnitude limit. Vertices are
zero-based. An edge with capacity equal to the weight is usable. A gap equal
to the turnaround is sufficient. For signals, range means maximum minus
minimum. Taking the longest valid prefix minimizes the segment count. It
covers at least the first segment of any solution, and trimming the covered
prefix off the remaining segments preserves their validity.

```python
from trial import direct, strong, optimized

jobs = ((0, 2, 5), (5, 7, 6), (0, 7, 9))
payload = ("schedule", jobs, (4, 0, 3, 0))
assert direct(payload) == strong(payload) == optimized(payload) == (9, 11, 11, 11)
```

At turnaround zero the first two jobs earn 11 with a gap of three. That
plan proves the answer at three. At four the single long job wins.

## Controls and costs

`direct` solves each request independently. `strong` sorts distinct queries
and evaluates the extremes. Equal endpoint values certify everything between
them by monotonicity. Otherwise it evaluates the midpoint and repeats on the
two halves. Neither control tracks plan certificates.

`optimized` scans sorted distinct queries from loose to tight. It solves
again only past the current certificate. If six consecutive solves produce
no intervening reuse and the next point is uncovered, it uses the plain
solver for 16 distinct queries before retrying. This can miss later reuse.

The three ordinary workloads ask 192 questions each about a small fixed
problem (12 stations, 24 jobs or 40 samples). They model a parameter sweep
where many settings can share a plan. The adverse workload has 48 pairs
of samples separated by jumps larger than every tolerance. Each successive
tolerance splits one additional pair. Sorting and certificate work then
add overhead without saving a solve.

With q requests and u distinct values, both batch methods use expected
O(q + u log u) ordering and reconstruction work and O(u) index space.
The result and the negated signal queries each occupy O(q) space. The
batch methods make at most u solver calls. All methods pay setup and
discard their local state each time. For V vertices and E edges a route
solve uses O(V + E) time and O(V) space. Scheduling sorts n jobs once,
then uses O(n log n) time and O(n) space per solve via predecessor bisection.
A signal scan uses linear time and constant solver space. Witness tracking
adds a capacity per vertex, last finish and gap per schedule prefix, or one
running maximum for a signal. The method needs enough reuse to repay that
work. A changing objective or nonnested feasible sets invalidate the proof.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
Checks include independent path enumeration, schedule subsets, segmentation
by dynamic programming, a fallback boundary and both generated batches.
