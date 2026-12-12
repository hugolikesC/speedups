# Exact work bounds for a batch with an LRU boundary

Count one unit per evaluator call. An ID is the only permitted memoization
key. Distinct IDs still require separate evaluations if the function happens
to give them equal results. The evaluator is pure and fixed throughout a run.
All requests in the current batch are visible, and future batches are hidden.

Let `C` be the incoming cache in least-to-most-recent order, `K ≥ 1` its
capacity, and `x[1..m]` the batch. A cold run starts with empty `C`. The
required end state is the last `K` distinct IDs in `C + x`, ordered by their
last appearances, keeping all of them if fewer than `K` occur.

## Two optima

* **Full scratch** allows extra temporary storage within the batch. Its exact
  cost `S` is the number of distinct requested IDs absent from `C`. Every one
  needs a first evaluation. Keeping all of `C` and every new result attains
  that bound with at most `|C| + S` distinct results before trimming to the
  required end state. Encounter order gives the requested outputs.
* **Compulsory admission** serves requests in order with at most `K` resident
  results at every instant. Even a one-use miss must occupy a slot. Earlier
  output positions cannot supply results. On a full miss, evict the resident
  whose next request in this batch is farthest away. Treat no further use as
  infinity and break ties by evicting the least recently used ID. Call the
  resulting cost `M`. The proof below shows it is optimal.

For ordinary LRU cost `L`, the inequalities are `S ≤ M ≤ L ≤ m`. Savings over
LRU are `L − S` and `L − M`. Savings over direct execution use `m` in place of
`L`. These are work counts. Evaluations can have different prices. For example,
with incoming `[a,b]`, capacity two and requests `[c,a,b]`, evicting either
old ID costs two calls in total if the next eviction removes `c`. The
farthest rule chooses `b` even if evaluating `b` is much more expensive.

## Why the farthest rule leaves exactly the required cache

Consider any ID among the last `K` distinct IDs in `C + x`. Suppose it is
evicted after its last appearance. It has no further use. Each of the other
`K − 1` old residents either has a future request or, by the LRU tie rule,
has appeared more recently. The incoming miss is yet another distinct ID.
This gives at least `K` distinct IDs after the chosen ID, a contradiction.
When fewer than `K` distinct IDs occur there is no eviction. Updating recency
on each service gives the required order as well as the required members.

The tie rule matters. With `K = 2`, incoming `[a,b]` and request `c`, neither
resident is used again. Evicting `b` costs the same but leaves the wrong pair.

## A lower bound that certifies the exact compulsory cost

For each request at position `r`, let `p` be its previous occurrence in the
batch, or zero if it is the first request of an incoming resident. If neither
exists, the request accounts for one of the `S` first evaluations. Otherwise
create a **gap** with open interior `p < i < r`. Count each gap separately.
A gap may have an empty interior.

Let `P` be any set of one-based request positions. Let `H(P)` count gaps whose
interior contains at least one position in `P`, counting a gap only once even
when several points touch it. Then

```text
M = S + max over P of [ H(P) − (K − 1) |P| ].
```

**Lower bound.** To save the evaluation at the right endpoint, the result
must remain resident across the gap. At service position `i`, every gap
containing `i` belongs to a different ID from the request being served, and
those gaps belong to distinct IDs. At most `K − 1` of them can be kept free
of reevaluation. Thus at most `(K − 1)|P|` of the touched gaps can be free.
Each remaining gap requires its own extra evaluation. For a given ID the
charging intervals `(p,r]` are disjoint. This proves the bound for every
`P`, even without imposing the final state. The empty set contributes zero.

**Attainment.** During farthest eviction, record `(i,r)` whenever the victim
has a next request at `r`. The victim's gap is broken at `i`, and the miss at
`r` pays for it. This pairs all extra misses beyond `S` with broken gaps.

Scan the recorded evictions from right to left. If no already selected point
lies in the victim's gap, select its eviction position `i`. All earlier
choices in this reverse scan are later in the batch, so checking whether
the nearest selected point is strictly before `r` suffices.

Whenever a point is selected, all `K − 1` other old residents have a next
use no later than `r`, since the victim had the farthest finite next use.
Their gaps contain `i`. None can contain an already selected later point,
since that point would also lie in the victim's gap. None can break later
before its next use either, since each later break has already received a
point. Consequently every selected point touches exactly `K − 1` unbroken
gaps, each touched at just one selected point. It also follows from the
construction that every broken gap is touched. Subtracting `(K − 1)|P|`
from `H(P)` now counts exactly the extra misses. This proves optimality and
provides a checkable witness without enumerating eviction strategies.

## When both optima agree

Define `width` as one plus the largest number of gaps containing a single
request position, or zero for an empty batch. The one slot is for the
current request. If `width > K`, one point already proves at least
`width − K` extra evaluations. If `width ≤ K`, every point touches at most
`K − 1` gaps, so no set of points can prove a positive excess. By attainment,
**the two optima tie exactly when width is at most K**. A batch can contain
many more than `K` distinct IDs and still satisfy this condition. The width
uses the actual incoming cache, which can differ across capacities.

| Incoming and requests, oldest first | K | Direct | LRU | Compulsory | Scratch |
|---|---:|---:|---:|---:|---:|
| Empty, then `a b c a` | 2 | 4 | 4 | 3 | 3 |
| `a b`, then `c a b` | 2 | 3 | 3 | 2 | 1 |
| Empty, then `a b a b a b` | 1 | 6 | 6 | 6 | 2 |

In the second row both old results are needed after `c`. Admitting `c`
forces one out. In the third row no single point accounts for the whole
loss. More generally, repeat a block of `K + 1` different IDs inside a single
cold batch. Each block forces at least one compulsory miss. Scratch pays
just once per ID.

Every batch has prescribed incoming and outgoing contents. Summing the
per-batch optima therefore gives the stream optima. Flattening the batches
can give an incorrect answer. With `K = 2`, batches `[a,b,c]`, `[a]` cost four
calls on either track because the first boundary must be `[b,c]`.

## Use and verification

Run `python3 -B check.py` with Python 3.10 or later. Only the standard
library is required. The module analyzes ID sequences and stores no evaluator
outputs. Its time bound is `O(mK + K)` per batch with ordinary dictionary
operations, using `O(m + K)` temporary metadata, including the next-use
array. Keeping the full scratch result table is a separate memory cost.

```python
from bounds import analyze, frame, lower_bound, totals

rows = ["c", "a", "b"]
start = ("a", "b")
proof = frame(rows, 2, start)
assert proof.end == start and proof.points == (1,)
assert lower_bound(rows, 2, proof.points, start) == proof.work.compulsory == 2
assert lower_bound(rows, 2, (), start) == proof.work.scratch == 1

batches = [["a", "b"], rows]
work = totals(iter(batches), 2)
assert (work.direct, work.lru, work.compulsory, work.scratch) == (5, 5, 4, 3)
assert (work.compulsory_saved, work.scratch_saved) == (1, 2)
assert [p.width for p in analyze(iter(batches), 2)] == [1, 3]
```

`lower_bound` takes any collection of positions and compares its bound with
the empty-set bound. Duplicates count once. The witness in `proof.points`
attains the optimum. Its verification takes a single forward pass over the
batch and does not require the farthest eviction trace.

The checks enumerate all ID equality patterns with at most seven positions
in the warm prefix and batch combined, for each compatible capacity from
one through seven. New IDs receive names in order of first occurrence, so
renaming adds no cases. A dynamic program tries every resident victim at
each full miss, separately checking the unrestricted minimum and the cost
of the required final state. An independent subset search maximizes the
point bound. Of 24,629 checked frames, 2,896 needed more compulsory calls
than scratch calls. In 533 cases the strict inequalities `S < M < L` held.

For 36 further examples including capacities 16 and 64, a separate quadratic
dynamic program maximizes the point bound. When choosing point `j` after
`i` (zero for no prior point), the newly touched gaps are exactly those with
`i ≤ p < j < r`. Subtract `K − 1` from their count and add the best score
ending at `i`. Taking the best predecessor at each step, and allowing the
empty set, gives the optimum independently of any cache simulation. The
stream checks also cover empty batches, a recycled input list and one-pass
consumption.
