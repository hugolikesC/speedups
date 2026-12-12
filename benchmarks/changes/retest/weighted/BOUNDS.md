# Exact weighted planning with protected LRU hits

Let a frame have requests $x_0,\ldots,x_{n-1}$ and miss penalties
$p_t\ge0$ known before the frame starts. Each key occupies one of $K$
slots. Start with the supplied resident keys in recency order. Each
request touches its key, a miss admits it, and a full-cache miss evicts
one current resident. There is no prefetch or bypass. Eviction and
retention have no separate cost.

Run ordinary LRU once. We require every LRU hit at its original
position and the exact final LRU contents and recency. Subject to these
conditions, minimize total miss penalty, then the number of misses.

## Reuse intervals

For consecutive occurrences of the same key at $i<j$, a hit at $j$
requires uninterrupted retention after $i$ until $j$. For the first
request to a warm resident set $i=-1$. A first request to a key outside
the initial cache is always a miss. The **strict interior** of each
reuse is the half-open interval $[i+1,j)$. Empty interiors need no
decision, since the key cannot have been evicted.

At each request position $t$, one slot is required for $x_t$. Each
selected interval covering $t$ belongs to a different key from $x_t$,
and all covering intervals have distinct keys. Thus at most $K-1$
selected intervals can cover each position. Mark all intervals ending
in LRU hits mandatory. They fit, witnessed by LRU itself.

The converse holds too. Given a feasible selection, lock each selected
warm key at frame start and lock each other selected key just after
the earlier occurrence. Its lock ends at the next occurrence, where
it can receive a new lock. On a full miss the $K-1$ bound leaves an
unlocked resident to evict. On a hit there is no eviction. Induction
gives legal service and every selected hit. The implementation evicts
the oldest unlocked resident.

## Matching the final cache costs nothing inside this frame

Let $F$ be LRU's final set. In addition to the selected reuses, protect
each key of $F$ after its last request, or from the start if untouched.
These extra protections always fit, so there is no need to represent
them in the optimizer.

At request $t$, let $D$ contain all keys requested at $t$ or later.
The extra protections are $A=F\setminus D$. If $A$ is empty the original
bound suffices. Otherwise every member of $D$ is more recent at the
end than every member of $A$. Since $F$ consists of the most recent
keys, $D\subseteq F$. All selected intervals covering $t$ have their
right endpoint in the future and their keys in $D\setminus\{x_t\}$.
Even including the extra protections, the number of occupied slots
besides $x_t$ is at most

$$
 |A|+|D|-1 = |F|-1 \le K-1.
$$

The replay therefore finishes with all of $F$. Every legal policy
finishes with the same number of residents, namely the smaller of
$K$ and the number of distinct keys in the initial cache and frame
combined. This gives equality of sets. Ordering by last access, with
the input order for untouched keys, gives identical recency as well.
The argument includes partially filled starts and the empty frame.

This free boundary property concerns the objective **within** one
frame. An unrestricted policy knowing future frames could choose a
different boundary to save future work.

## Weighted selection by minimum-cost flow

Give an optional interval ending at request $j$ value
$(n+1)p_j+1$. For all mandatory intervals use the common value

$$
 B=(n+1)\left(1+\sum_t p_t\right).
$$

All optional values together sum to at most $B-1$, so dropping even
one mandatory interval cannot pay. After fixing all mandatory hits,
a unit of saved penalty is worth more than any difference in hit
count. This encoding uses nonnegative integral penalties. Mandatory
hit penalties are constant across feasible selections.

Use vertices $0,\ldots,n$. Add arcs $t\to t+1$ of capacity $K-1$
and cost zero. For each nonempty reuse $[a,b)$ add an arc $a\to b$
of capacity one and cost minus its value. Send $K-1$ units from 0 to
$n$. At each cut just after $t$, the flow on interval arcs counts
the selected intervals covering $t$. Conversely any selection respecting
the overlap bound gives integral flow by filling the chain arc at
each cut with the unused capacity. The constant cut totals imply
conservation at every internal vertex. Minimum cost therefore gives
maximum selected value.

The implementation starts with zero flow and augments on shortest
paths in the residual network. The initial forward graph is acyclic,
so one forward pass computes shortest path potentials. With potential
$h$ an arc $u\to v$ has reduced cost $c+h(u)-h(v)$. These costs are
nonnegative by the shortest path inequality. Add the new reduced
distances from the source to the potentials after each Dijkstra
pass. The same inequality preserves nonnegativity, and every reverse
arc opened on the chosen path has reduced cost zero. Until the full
amount is sent, the chain reaches every vertex since no chain arc
carries more than the current flow value. All augmentations are
integral. At termination no negative residual cycle exists. Any cheaper
flow of the same value would differ by a residual circulation containing
a negative cycle, proving optimality.

Every legal protected policy yields a feasible selection for all its
hits, and every selected hit is realized by replay. Consequently no
policy has a better penalty or, at equal penalty, fewer misses. Any
additional nonempty reuse hit would itself improve the selected value.

## Cost and related results

There are at most $n$ nonempty reuse intervals. A sweep accepts the
entire family immediately if it fits. Otherwise the number of
augmentations is at most $K-1$ and less than $n$ when this routine
runs. With $q$ initial residents, storage is $O(n+q)$ and work is
$O(n+q+\min(K,n)n\log(n+1))$ under constant-cost arithmetic and
expected constant-time dictionary operations. Exact integer bit lengths
and key operations matter in practice. One slot and empty frames need
no flow.

[López-Ortiz and Salinger, Definition 2 and Lemma 1](https://cs.uwaterloo.ca/research/tr/2012/CS-2012-15.pdf#page=5)
give the strict-interior reduction of paging to scheduling on $K-1$
machines for their cache-usage objective.
[Arkin and Silverberg](https://www.sciencedirect.com/science/article/pii/0166218X87900370)
study maximum-value scheduling with fixed starts and ends.
[CMU's weighted caching notes](https://www.cs.cmu.edu/afs/cs.cmu.edu/academic/class/15750-s20/www/notes/lec16-caching.pdf)
describe a flow formulation with per-page eviction costs. Here the
weights are attached to particular miss positions, the required hit
set comes from LRU, and replay restores the prescribed final state.
