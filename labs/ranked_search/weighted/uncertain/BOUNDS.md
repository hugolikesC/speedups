# Why the interval search solver works

## Reduce the whole box to deterministic deadlines

Write $L(A),H(A),x(A)$ for sums over files in $A$ of the lower bounds,
upper bounds and actual costs, respectively. The costs are positive,
and the box permits every endpoint assignment. Consider a candidate
order with prefix $S_i$ ending at job $i$ and a rival with prefix $P_i$
ending at the same job.

For a fixed cost vector, singleton matches determine the worst factor.
If the rival's first hit is $i$, the candidate stops no later than its
own completion of $i$. Conversely the match set containing only $i$
forces exactly these two completion costs. A complete miss costs the
same for both orders. Competing with the cheapest of several orders is
equivalent to imposing the factor against each of them.

**Key equivalence.** For $c\ge1$, the rival is protected over the
entire box exactly when every high-cost completion satisfies

$$
H(S_i)\ \le\ H(P_i)+(c-1)L(P_i). \tag{1}
$$

This equivalence concerns the system of inequalities over **all** jobs.
A single row of (1) need not capture that job's exact worst ratio.

To see necessity, set costs low inside $P_i$ and high outside. The
candidate costs $H(S_i\setminus P_i)+L(S_i\cap P_i)$ and the rival
costs $L(P_i)$. Subtracting gives
$H(S_i\setminus P_i)-L(P_i\setminus S_i)\le(c-1)L(P_i)$.
Replacing the subtracted low sum by its high sum yields (1).

For sufficiency, choose the job $j$ that occurs last in the candidate
among the members of $P_i$. Then $S_i\subseteq S_j$ and
$P_j\subseteq P_i\subseteq S_j$. For any permitted $x$,

$$
\frac{x(S_i)}{x(P_i)}
\le \frac{x(S_j)}{x(P_j)}
=1+\frac{x(S_j\setminus P_j)}{x(P_j)}
\le 1+\frac{H(S_j)-H(P_j)}{L(P_j)}
\le c.
$$

The last expression before $c$ is attained for job $j$ by taking costs
low on $P_j$ and high elsewhere. Thus the exact worst factor for a
nonempty order is

$$
\max_i\left(1+\frac{H(S_i)-H(P_i)}{L(P_i)}\right).
$$

The maximum is at least one because the candidate's last job has
$S_i$ equal to the whole universe. This formula gives `evaluate` by
one scan per rival. It also proves that a box-vertex oracle suffices
for testing, even if intermediate real costs are allowed.

## Last jobs and lower bounds

Let $P_{ri}$ be rival $r$'s prefix through $i$, and write
$\alpha_r=\infty$ for an unprotected rival. For comparison factor
$\beta\ge1$ a job may complete at high-cost time $T$ precisely when
all the transformed deadlines permit it,

$$
T \le H(P_{ri})+(\min(\beta,\alpha_r)-1)L(P_{ri})
\qquad\text{for every }r. \tag{2}
$$

For the remaining set $A$ take $T=H(A)$. A job meeting (2) can be
placed last among these jobs. If a feasible order exists, move that
job to the end of the remaining prefix. Its new completion is $T$ and
every other moved job finishes earlier. Thus this choice preserves
feasibility. This is a reverse sequencing argument, related to
[Lawler's single-machine sequencing method](https://pubsonline.informs.org/doi/10.1287/mnsc.19.5.544).

Conversely in any full order the last job among any nonempty subset
$A$ completes no earlier than $H(A)$ in high costs. If none of its
jobs meet (2) at that time, no full order works at that factor. In
particular failure solely from the $\alpha_r$ is an infeasibility
certificate. For a direct lower bound, define

$$
b_{ri}(A)=1+\frac{H(A)-H(P_{ri})}{L(P_{ri})}.
$$

Discard each $i\in A$ with some $b_{ri}(A)>\alpha_r$. The minimum of
$\max(1,\max_r b_{ri}(A))$ over the survivors is a necessary lower
bound on $\beta$. An empty set of survivors proves infeasibility.

## Compute the optimum in one reverse pass

Start with $\beta=1$. Each rival releases its jobs from last to first.
A release records that this rival's deadline in (2) allows the job to
be placed now. The release remains valid because $T$ only decreases and
$\beta$ only increases. As soon as a job has all $k$ releases, put it
last among the remaining jobs, subtract its high cost from $T$ and
continue backwards.

For each rival only a prefix remains unreleased, and all jobs in that
prefix are still present. Let $u,v$ be its low and high sums. If the
prefix is nonempty, the next release requires factor
$z=1+(T-v)/u$. Here $T\ge v$. Earlier jobs in the prefix have strictly
higher requirements since both sums shrink. When $z>\alpha_r$ the
entire prefix is blocked at this $T$. Otherwise put $(z,r)$ in a
minimum heap.

Pop the smallest available threshold, raise $\beta$ to it if needed,
and perform this release. Decrement the prefix length and both sums.
If no job is placed yet, update just this rival's heap entry. After a
placement, rebuild the heap because $T$ changed. A blocked stream can
then become available again.

Every strict increase to $z$ is necessary. Immediately before the pop
each remaining job still lacks a release. At any rival where it lacks
one, it is either blocked by that cap or requires at least $z$, the
least available threshold. Thus the remaining set forces a factor at
least $z$ by the last-job bound. If the heap empties before a placement,
each remaining job is blocked by a cap. Return this set as the
infeasibility witness.

On success the final order satisfies (2) at the final $\beta$. The
remaining set at the last increase is a prefix of that order, so its
length suffices to recover the matching lower-bound witness. Without
an increase the universal lower bound one is attained.

## Operation count

Each of the $kn$ rival and job pairs is released at most once, exactly
once on success. A release costs one heap pop and at most one push
in a heap of size at most $k$. There are at most $n$ heap builds of
$O(k)$ work each. Prefix sums and the number of missing releases per
job update in constant arithmetic work. For $n>0$ this gives
$O(kn\log(k+1))$ arithmetic operations and $O(n+k)$ working numbers
after the $O(kn)$ entries of the supplied permutations are stored.
Empty orders take $O(k)$ input work. The bound counts exact arithmetic
operations and does not assume constant bit lengths in an implementation.
