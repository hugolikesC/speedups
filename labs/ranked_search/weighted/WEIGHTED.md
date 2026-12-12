# Exact search lotteries for unequal block costs

A block has known positive integer cost $p_i$ and a fixed, initially unknown
Boolean outcome. Charge its whole cost on a hit. There is no evidence about
untested blocks. The adversary fixes all outcomes before the lottery draw.
The comparison is against the cheapest competing order **on that input**.
This is a guarantee on additive work. It excludes planning time and clocks.

The singleton game is a classical scheduling problem. See Hellerstein and
Lidbetter, [A Game Theoretic Approach to a Problem in Polymatroid Maximization,
§6.1, Theorem 9](https://arxiv.org/pdf/2104.10236). Their search times here
are $p_i$ and damage rates are $1/d_i$, with $d_i$ the earliest solo completion.
They discuss computing the value and expected cost vector in $O(n\log n)$
and support of size at most $n$ via Hoeksma et al. We make no novelty claim.
This lab gives a self-contained derivation, an exact implementation using
adjacent group mergers and a small-integer sampler for priority lists.

The [guarded solver](GUARDED.md) adds a second constraint. It lets the caller protect a favorite order while minimizing the worst overhead against the fastest alternative.

## Example

Run `python3 -B weighted.py` and `python3 -B check.py` here. Only Python
3.10+ and the standard library are needed.

```python
from weighted import solve
from random import Random

plan = solve([3, 1, 4, 2], [[1, 3, 0], [2, 0, 3]])
print(plan.deadlines)     # (3, 1, 4, 3)
print(plan.ratio)         # 65/32
print(plan.expected)      # Fractions in block ID order
for probability, order in plan.support():
    print(probability, order)
print(plan.search({0, 2}.__contains__, Random(7)))  # (first hit ID, charged cost)
```

A priority keeps the first occurrence of each ID and appends omissions in
ascending order. IDs start at zero. The ascending order also competes unless
`include_ascending=False`. The example lottery gives orders 1032, 1302, 1230
and 2301 probabilities $3/5,23/480,19/80,11/96$. A particular draw can
exceed the expected ratio. A miss returns `(None, sum(costs))`.

## The sharp factor

Write $P_A=\sum_{i\in A} p_i$, $D_A=\sum_{i\in A} p_i d_i$ and
$g(A)=(P_A^2+\sum_{i\in A}p_i^2)/2$. For a nonempty universe the value is

$$
R=\max_{A\ne\varnothing} g(A)/D_A.
$$

For fixed random choices follow the complete miss path. A singleton hit at
$i$ costs at least its first completion $C_i$ on this path. Even with simultaneous
batches or retests, $\sum_{i\in A}p_i C_i\ge g(A)$. Put just $A$ first,
without repeats, and the sum is exactly $g(A)$ in every order by expanding
the pairwise products. Other work can only increase it. The adversary
choosing a singleton in $A$ with probabilities $p_i d_i/D_A$ therefore
forces at least $g(A)/D_A$ in expectation. This covers adaptive strategies.

A maximizing $A$ is a prefix in increasing $d_i$. Indeed $g-RD$ is zero on
$A$ and nonpositive on all sets, including the empty set. Removing $i\in A$
gives $R d_i\le P_A$. Adding $j\notin A$ gives $R d_j\ge P_A+p_j$.
Thus the boundary strictly separates deadlines. A sorted scan finds both
$R$ and the witness `plan.witness`.

It suffices to attain $E[C_i]\le R d_i$ for every singleton. Any nonempty
hit set finishes no later than the singleton in it with smallest $d_i$.
Miss work is the total $W=\sum_i p_i$, and $R\ge1$ by comparing all
deadlines to any one complete solo order. The empty universe has factor one
and uses the empty order with probability one.

## Constructing the target means

Use doubled midpoints $y_i=2E[C_i]-p_i$. Sort blocks by their caps
$c_i=2R d_i-p_i$. This order can differ from deadline order. Set
$y_i=\min(c_i,z)$ with a common ceiling making $\sum_i p_i y_i=W^2$.
It exists since $\sum_{i\in A}p_i c_i\ge P_A^2$ for every $A$ by the
formula for $R$. Scan the sorted caps, subtracting their weighted areas
until the remaining area divided by remaining weight fits the next cap.

Every sorted prefix of width $P$ has weighted target sum at least $P^2$.
Before clipping this follows from the cap inequality. Across the clipped
suffix the sum is linear in $P$ and ends at $W^2$, so lies above the convex
quadratic.

## Decomposing the means

Treat the sorted blocks as adjacent intervals of lengths $p_i$. Start with
residuals $r_i=y_i$ and mixture mass used $u=0$. Group adjacent equal
residuals. For a group covering $[a,b]$, set its rate $v_i=a+b$ for every
member. This is the average doubled midpoint in the forward order and the
order reversing each group internally. Reflection about the group center
proves the identity. A single fair coin chooses the orientation for *all*
groups.

Increase $u$ while subtracting $v_i$ per unit mass from each $r_i$. Stop
when two neighboring residuals meet or $u=1$. Merge ties and repeat.
Neighboring rates differ by the sum of the two widths, so the residuals
stay sorted and each intermediate stop removes a boundary.

At all times each prefix of width $P$ satisfies

$$
\sum_{i\text{ in prefix}} p_i r_i \ge (1-u)P^2,
$$

with equality at the full width. At group boundaries the weighted rates
telescope by $(b-a)(a+b)=b^2-a^2$, preserving the inequality. Inside a
group the residual sum is linear, so the same convexity argument applies.
At $u=1$ the first residual is nonnegative. Sortedness and zero total
force every residual to vanish. Hence mixing these rate vectors by their
interval lengths realizes the prescribed means. All forward halves use
one common order. Before the first merger the reverse order also equals
it. Each of at most $n-1$ distinct merger times adds at most one order.

## Efficient events and exact sampling

For a current group $A$ let $\bar y_A$ be its **initial** weighted mean.
Its two outer boundaries have persisted since the start. Telescoping on
that interval gives common residual $\bar y_A-u(a+b)$. Adjacent groups
$A,B$ meet at absolute mixture time

$$
t=\frac{\bar y_B-\bar y_A}{P_A+P_B}.
$$

Prefix areas give each forecast in constant rational work. The heap needs
only the two neighboring forecasts updated after a merger. Ignoring stale
entries handles simultaneous events. After computing deadlines, construction
takes $O(n\log n)$ arithmetic operations and $O(n)$ numbers. With the
ascending baseline, deadline processing takes linear work in blocks plus
orders and mentions because omitted IDs cannot improve their ascending
completion. Disabling it adds a full scan per order.

The ratio denominator is at most $W^2$. All targets share a denominator
dividing that denominator times the clipped suffix width. Each forecast
adds divisors $P_A,P_B,P_A+P_B$, so every event denominator is at most
$W^6$. After deadline processing the constructor thus works on
$O(\log(W+1))$-bit arithmetic values.
Bit costs matter for large integers.

`draw(rng)` uses up to two uniform `randrange` calls. Let $B$ be the
largest reduced event denominator. Distinct event times differ by at least
$1/B^2$. A draw among $2B^2$ tickets selects either the common forward
half or one of $B^2$ reverse cells. A cell has at most one internal boundary.
For a crossing at $a/b$ inside cell $j$, the fraction before it is
$(a B^2-jb)/b$. A uniform integer below $b$ resolves that split exactly.
A binary search locates the cell's next event, then one linear pass reverses
the joined groups. The probability statement assumes uniform independent
integers. Python's default source is pseudorandom.

`support()` emits up to $n$ permutations for a nonempty universe, taking
quadratic work in the worst case. `order_for_ticket(k)` offers a separate exact decoder
for $0\le k<2\,\text{scale}$ using the optional common denominator
`plan.scale`. That least common multiple can be large. Normal draws avoid it.

## Checks

[check.py](check.py) checks 3,752 games through six blocks. For each
nonempty subset it minimizes the dual weighted sum over all permutations
without using the prefix formula. It verifies the exact expected work on
every hit set. The tests include all nonempty order families through three
blocks with costs in $\{1,2,3\}$ and checks of both integer decoders.
Five additional cases through 4,096 blocks check the expected vector
independently. If the latest merger time between two positions is $t$,
they invert with probability $(1-t)/2$. A stack sums these pair contributions
without listing all schedules.

## Further bounds and checks

The [independent analysis](review/NOTES.md) includes an exact linear programming oracle for small games and explains why, on some inputs, even two original priorities can require a mixture of as many orders as blocks. It also bounds the possible gain from randomization. The finite checks and examples are separate from the general arguments.
