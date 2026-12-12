# What can a shared scan guarantee?

## Information model

There are $n$ blocks with fixed but unknown Boolean outcomes. A range test returns their OR. We charge one unit per assigned block, including every block of the last range even on success. Only this charge enters the bounds. Orders and block IDs are known before the outcomes. No auxiliary index can certify an untested outcome. An unsuccessful search must therefore cover every block.

The comparison is against the best of $k$ complete orders on that particular input. The ascending order is one of them. Each supplied priority keeps the first mention of an ID, then appends all omitted IDs in ascending order. Position numbers start at one. Let $d_i$ be the earliest position of block $i$ in any order. For a nonempty match set $H$, the best solo work is $r=\min_{i\in H}d_i$. Every miss costs $n$ for the best solo and for our schedules. For an empty universe the convention is a factor of one.

## The optimal deterministic work ratio

Let $U(t)=|\{i:d_i\le t\}|$. The sharp ratio is

$$
 C=\max_{1\le t\le n}\frac{U(t)}{t}\le \min(k,n)
$$

for a nonempty universe. Follow the responses of a complete miss. Among the $U(t)$ blocks, place a single match at one whose test finishes last. Those same earlier responses occur on this input. At least $U(t)$ blocks have been charged by success, while the best solo needs at most $t$. This argument also applies to strategies that adapt after failures.

Conversely, test blocks in increasing $d_i$. All candidates of best rank at most $r$ are covered after $U(r)$ singleton tests. The factor follows, including for multiple matches. Distinct first choices attain the general upper bound. Replacing a stale recommendation by a later one in the same turn can be worse. With ABCDE and ADBEC, alternating until each turn finds a new block yields ADBEC. A match only at C costs 5 against 3, exceeding the optimal factor 3/2.

### Batching while preserving the bound

At cost $u$ already assigned, suppose the next block has rank $d$. For any allowed factor $F\ge C$, assign at most $\lfloor Fd\rfloor-u$ consecutive blocks from this order in one call. Each block in that batch has rank at least $d$, so its full completion cost is safe. At least one fits by the singleton guarantee.

For a fixed flattening in ascending contiguous ranges, the greedy longest legal range also minimizes the number of calls on a miss. Within a contiguous run, the furthest possible endpoint is the lesser of the run end and $\lfloor Fd\rfloor$ in cumulative position numbers. This endpoint never decreases as the start advances. Induction shows that after any number of calls the greedy cuts have reached at least as far as any other cuts. Breaks between runs are compulsory.

Changing the flattening can reduce calls further. For four blocks and priority [1, 3], the order 0, 1, 3, 2 takes three ranges at factor two. The two ranges [0, 2) and [2, 4) also achieve factor two by changing the order.

### Sparse compilation

An omitted ID cannot beat its ascending position. A priority can only put more later IDs ahead of it. Store a promotion for each block $i$ with $d_i<i+1$. Let $p$ be their count. Insert a promotion at rank $d_i$ and remove its old appearance at rank $i+1$. At any rank $t$,

$$
 U(t)=t+c(t),\qquad c(t)=|\{i:d_i\le t<i+1\}|.
$$

Between events, $c$ is constant and $U(t)/t$ cannot increase. The sparse path sorts the event positions and skips entire untouched gaps. The dense path sorts all IDs by rank when $3p\ge n$ and $p>0$. Both break ties by increasing ID.

The online variant visits one distinct nomination per live priority per rank. Already retired nominations consume that rank. It marks only future blocks retired early and removes their marks when the ascending scan catches up. At the end of each rank $t$, exactly $t+c(t)$ blocks have been assigned. Once all recommendations finish, no new promotion can raise the ratio, so packing the remaining gaps is safe.

### How many prepared ranges?

For $F\ge2$, the prepared plan has at most

$$
 \min\{n,\,3p+\lfloor\log_2(n-p+2)\rfloor\}
$$

ranges. Here is a counting proof. Let $s$ be the number of distinct promotion ranks and let $e=p-s$. At most $p$ batches contain promoted IDs. Removing the promoted IDs from natural order leaves at most $p+1$ natural runs. Inserting the promotion groups adds at most $s$ cuts. At most $p+s+1$ wholly natural batches end at these run boundaries.

Each other wholly natural batch ends inside a natural run, so it uses its full capacity. Write $r$ for its starting rank and $G(r)$ for the number of ranks below $r$ without a promotion. Before it, at most $r-1$ natural blocks and $r-1-G(r)+e$ promoted blocks have appeared. Its length is at least $2+G(r)-e$. All its ranks lack promotions, since the natural ID comes first in every tie and the next ID after the batch is still in the same natural run.

Thus between such cuts the quantity $2+G-e$ increases by at least one, and at least doubles once positive. It starts at or above $2-e$ and ends at $n-p+2$. This gives at most $e-1+\lfloor\log_2(n-p+2)\rfloor$ such cuts. Adding the three counts gives the bound. The isolated-promotion family in `check.py` attains it. With $F=1$ and no promotions, every batch must be a singleton.

## Optimal expected work with a fixed match set

Write the sorted ranks as $d_1\le\cdots\le d_n$, using positions in the sorted list for subscripts in this section. Before the draw, an adversary may choose any fixed match set. The sharp expected ratio is

$$
 R=\max_{1\le j\le n}\frac{j(j+1)}{2\sum_{i=1}^j d_i}.
$$

For any order, the total completion cost of these $j$ blocks is at least $j(j+1)/2$. The same holds in expectation. If all singleton ratios are bounded by $R$, their sum must satisfy this inequality. For sufficiency, it is enough to meet the singleton limits. A match set completes no later than the singleton with smallest best rank.

### Where the expected bound fits in prior work

Lisa Hellerstein and Thomas Lidbetter solve a more general weighted search game in [Theorem 9 and section 6.1 of their paper](https://arxiv.org/pdf/2104.10236). Give every block unit inspection time and set its damage rate in their notation to $1/d_i$. A target in that block then incurs its completion position divided by its earliest solo rank. For a fixed subset size $j$ the numerator of their value is $j(j+1)/2$. Choosing the $j$ smallest ranks minimizes the denominator. This gives exactly $R$ above.

The game value is an application of that result. Here we derive the comparison from overlapping priority lists, compute it directly from sparse promotions and construct a lottery on just the affected prefix. Wall time, cached data and per-call overhead are separate questions.

### Computing the ratio without expanding the universe

It suffices to check the ends of ties. Within a tie the numerator is convex in $j$ and the denominator affine, so an upper bound at both ends holds throughout. At $j=U(t)=t+c$, the rank sum is $t(t+1)/2+h$. Each insertion adds its rank to $h$, and each deletion subtracts its old rank. Inside an event gap the ratio is

$$
 \frac{(t+c)(t+c+1)}{t(t+1)+2h}.
$$

The next value is no smaller exactly when $2h\ge c(t+1)$. Check the integer nearest the turning point by clamping $\lfloor2h/c\rfloor$ to the gap. For $c=0$, completed promotions imply $h\le0$, so the first rank suffices.

Let $m$ be the last sorted position with $m>R d_m$, or zero if there is none. Such a last position ends a tie. In a gap, find the last $t$ with $c>(R-1)t$ by integer division. All later positions already meet their limits. The ordinary packing rule can be used on this fixed tail with $m$ units already assigned.

The mixed prefix is small for short priorities. At any violating rank $t$, combining the ratio formula with $t+c>Rt$ gives $tc<2h$. If $D$ is the largest promoted rank, $h\le cD$, so $m\le p+2D-1$ when $p>0$. A second bound is $m\le2L$ for $L$ distinct mentions summed across the supplied lists. Concatenate the deduplicated lists and select one witness per active promotion. Their $c$ positions are distinct and at least their respective ranks. Thus $h\le cL-c(c-1)/2$, giving $m=t+c<2L+1$.

### Constructing the lottery

For the first $m$ positions, choose target means $x_i=\min(Rd_i,z)$ with a common ceiling $z$ chosen so that their sum is $m(m+1)/2$. Such a ceiling exists by the defining inequality for $R$. Every prefix sum dominates $j(j+1)/2$. This holds before clipping by definition. After clipping, prefix sums follow a straight line to the final total, above the convex quadratic. The implementation scales all means to integers with one denominator.

Begin with available slot means $1,\ldots,m$. Assign the smallest remaining target $x$ to an equal slot, or bracket it by neighboring means $a<x<b$. Choose the larger slot with probability $(x-a)/(b-a)$ and the smaller otherwise. The other slot has mean $a+b-x$, still between the two. These are unconditional means. Each choice is independent of the earlier random assignments to those slots.

The remaining sorted targets continue to dominate the available slot means in every prefix sum, with equal totals. Prefixes before the bracket contain only slots at most $x$. Longer prefixes subtract $x$ from both old sums. This proves that the next target can always be bracketed. Two stacks suffice because target means never decrease. Each step removes one or two slots and returns at most one. The resulting independent swaps are applied in reverse order to transfer later block assignments to the correct physical positions.

A single draw may exceed the expected ratio. With two orders ABCD and CDAB the ranks are 1, 1, 2, 2. The optimal factors are 2 deterministically and 5/3 in expectation. Shuffling only within ties gives a worst ratio of 7/4.

### Worst case over order families

Write $n=kq+s$, $0\le s<k$. Since $d_j\ge\lceil j/k\rceil$, the largest possible $R$ for a nonempty universe is

$$
 \frac{n(n+1)}{(q+1)(kq+2s)}.
$$

For the lower-envelope ranks $\lceil j/k\rceil$, the prefix ratios are nondecreasing. At $j=ka+b$, $0\le b<k$, twice the rank sum minus $j(a+1)$ equals $b(a+1)\ge0$, which gives that monotonicity. Disjoint initial runs of lengths $q$ and $q+1$, one per priority including the ascending scan, realize the envelope. Thus even randomization can approach the factor $k$.

## Scope of the result

Known positive additive block costs admit a deterministic extension. Use the earliest cumulative solo cost as the deadline and divide the total weight due by each deadline by that deadline. The same last-block lower bound and deadline ordering prove optimality. The code here charges equal block units.

There is no corresponding wall-time guarantee with unknown costs. Take opposite orders AB and BA. Put cost $M$ on whichever block is at least as likely to be probed first, and put a unique hit of cost one on the other. The best solo takes one unit. The expected cost is at least $1+M/2$.
