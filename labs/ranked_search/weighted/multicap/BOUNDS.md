# Exact search with several simultaneous limits

## Model and result

There are $n$ jobs of positive integer costs $p_i$, total cost $W$, and
$k\ge1$ complete solo orders. Job $i$ finishes after work $f_{ri}$ in
solo order $r$, including the cost of $i$ itself. The cheapest solo
completion of that job is $d_i=\min_r f_{ri}$. Give any number of
orders exact factors $\alpha_r\ge1$ and any number of jobs nonnegative
absolute limits $a_i$. Omit absent terms when forming

$$
L_i = \min\bigl(W,\ a_i,\ \min_{r\ \mathrm{protected}}\alpha_r f_{ri}\bigr).
$$

Clipping to $W$ is harmless because each permutation finishes by $W$.
Read the solo orders once, updating $d_i,L_i$ as each job appears.
All subsequent work uses only the two arrays and the costs.

We minimize $\beta$ such that the completion vector is bounded by

$$
u_i(\beta)=\min(L_i,\beta d_i).
$$

The two problems take the completion vector to be either the actual
completions of one permutation or their means under one lottery.
Each returns an optimum or a checkable obstruction. For $n=0$ we return
the empty order with factor one. Assume $n>0$ below.

**Why singletons suffice.** A fixed nonempty set of hits $H$ stops the
search at $\min_{i\in H} C_i$. Its expectation is at most each
$\mathbb E C_i$ on $H$, and the best solo cost is $\min_{i\in H}d_i$.
This proves the factors simultaneously for every such $H$, since each
protected order also has cost $\min_{i\in H} f_{ri}$. Singleton hits
force all the original constraints. A miss everywhere costs $W$ for
every permutation, and any feasible ratio is at least one because a
job first in some solo order has $d_i=p_i$. Absolute job limits apply
to job completions. The adversary chooses the hit set before a draw.

When a miss is the only feedback before success, fix a random tape and
follow the all-miss path. Its first visits give a permutation for any
complete search. Removing repeated tests and serializing fully charged
batches can only decrease charged work on every hit set. Thus the
permutation model also covers these strategies when costs are additive
and a hit in the batch still charges the full batch. It does not handle
free concurrency or additional information from missed jobs.

## A single deterministic order

For any deadlines $u$, an order exists exactly when each prefix in
nondecreasing $u$ order has weight at most its last deadline. Necessity
follows because all those jobs must finish by that deadline. For
sufficiency, run that order. Test this first for $L$. On failure a
prefix $S$ gives the certificate $w(S)>\max_{i\in S}L_i$, where
$w(S)=\sum_{i\in S}p_i$.

Suppose this first test passes. Write $A_i$ for a length-$i$ prefix in
$L$ order and $B_j$ for a length-$j$ prefix in $d$ order. Let $l_i,b_j$
be their last values, setting $l_0=b_0=0$. Feasibility at $\beta>0$ is
equivalent to all inequalities

$$
w(A_i\cup B_j)\ \le\ \max(l_i,\beta b_j).
$$

Every member of the union is due by the right side. Conversely the
set of jobs with $u_h(\beta)\le t$ is the union of the two corresponding
prefixes with $L_h\le t$ and $\beta d_h\le t$. Checking these sets at
all distinct deadlines suffices, including ties. Cases $j=0$ passed the
first test. Hence the optimal deterministic factor is

$$
\max_{j\ge1}\ \max_{i:\ w(A_i\cup B_j)>l_i}
    \frac{w(A_i\cup B_j)}{b_j}.
$$

For a fixed $j$ the rightmost admissible $i$ gives maximum weight.
Zero is always admissible. Start both prefixes full and visit $j$
in **decreasing** order. While the current $i$ fails the strict test,
decrease it. Such an $i$ remains inadmissible as $B_j$ shrinks. This
argument needs no monotonicity of the strict test in $i$. Two membership
counts per job, stored as one integer from zero to two, maintain the
union weight as the prefixes shrink. The two indices take at most $2n$
steps. Merge the effective deadlines at the optimal ratio to get a
realizing order.

## Which expected deadlines are feasible?

Define

$$
g(S) = \frac{w(S)^2+\sum_{i\in S}p_i^2}{2}.
$$

In any order the sum $\sum_{i\in S}p_i C_i$ contains each $p_i^2$ and
one product $p_i p_j$ for every distinct unordered pair in $S$, plus
possible work from outsiders. Thus a necessary condition is

$$
g(S)\le \sum_{i\in S}p_i u_i \qquad\text{for all } S. \tag{1}
$$

This condition is also sufficient, as the construction below proves.
To test it, maximize the deficit $g(S)-\sum_{i\in S}p_i u_i$ over all
subsets including the empty one. At any maximizing set, removing
$i\in S$ cannot help, so $u_i\le w(S)$. Adding $j\notin S$ cannot
help, so $u_j\ge w(S)+p_j$. Any positive maximum is therefore a
deadline prefix. Every nonempty tight set in a feasible instance is
a prefix too, separated strictly from its complement.

First test (1) for $L$. Failure yields a prefix with
$g(S)>\sum_{i\in S}p_i L_i$, ruling out every lottery. This test is
independent of the test for a single order. Either test can stop as
soon as it finds its own violation. An expected violation implies some
deterministic violation on or before that prefix, since in the sorted
order $g(S)$ sums the weights times their prefix completions.

## Reconstructing the exact expected optimum

Assume (1) holds for $L$. For any set $S$ the right side of (1) with
$u=u(\beta)$ is the minimum over assignments of each term to either
its absolute limit or its comparison deadline. Put
$H(I)=\sum_{i\in I}p_i L_i$ and $D(J)=\sum_{i\in J}p_i d_i$.
The cases that assign every job in $S$ to the limit already passed.
The exact optimum is consequently the finite maximum

$$
\beta_*=\max_{I\cap J=\varnothing,\ J\ne\varnothing}
       \frac{g(I\cup J)-H(I)}{D(J)}. \tag{2}
$$

Computing this maximum only requires a logarithmic number of sorted
prefix scans and a linear envelope computation.

1. Sort the distinct breakpoints $L_i/d_i$. Feasibility is monotone in
   $\beta$, and the largest breakpoint is feasible because every
   effective deadline then equals $L_i$. Find the first feasible
   breakpoint $z$ using binary search. A feasibility test merges two
   filtered lists, jobs with $L_i<\beta d_i$ in $L$ order and jobs
   with $L_i\ge\beta d_i$ in $d$ order. For the merged prefix maintain
   $w$ and add $p_i(w-u_i)$ to its deficit after increasing $w$.
2. Put the jobs with $L_i/d_i<z$ on the left in $L$ order, and all
   others on the right in $d$ order. Every breakpoint smaller than $z$
   is infeasible, so these are exactly the strict-limit and remaining
   jobs at $\beta_*$. This remains true if $\beta_*$ is strictly
   between breakpoints.
3. Take a maximizer of (2). Its union $S$ is tight at $\beta_*$ because
   the assigned bound is $g(S)$ while the effective bound lies between
   $g(S)$ and that assignment. Each assignment must attain its effective
   deadline. Move all ties to $J$. This preserves equality and keeps
   $J$ nonempty. By the strict separation just proved, $I$ and $J$ are
   prefixes of the left and right lists. Every such pair is valid in
   (2), so their maximum is exact.

For a right prefix $J$ of positive length set $x=w(J)$. Its denominator
$D(J)$ does not depend on the left prefix. Use
$g(I\cup J)=g(I)+g(J)+w(I)w(J)$ to obtain the largest numerator as

$$
g(J) + \max_{I\ \mathrm{left\ prefix}}
 \bigl(w(I)x + g(I)-H(I)\bigr).
$$

Include the empty left prefix as the zero line. The slopes strictly
increase. For three lines in slope order remove the middle one if
its intersection with the first is at least its intersection with the
last. In that case it cannot strictly beat both at any argument.
Keep applying this rule to the tail while appending each new line.
The remaining consecutive intersections strictly increase, so between
consecutive intersections the corresponding line beats every earlier
and later line by chaining adjacent comparisons. Query the right
prefixes in order of increasing $x$, moving forward while the next
line is at least as good. Each line is appended, removed and visited at
most once in each phase. The total work after sorting and partitioning
is linear. A maximizing pair gives a nonempty tight prefix of the
effective order. Its length suffices to recover the witness since the
separation from its complement is strict.

In the code $q$ clears the denominators of $L$. The integer lines use
slope $qw(I)$ and intercept $q(g(I)-H(I))$. A winning scaled numerator
$s$ and divisor $t=D(J)$ give $\beta_*=s/(qt)$ and the integer
effective deadlines $qt\,u_i=\min(tq L_i,s d_i)$. All comparisons and
intersections use integer cross-products.

## Constructing the lottery from (1)

This explains the calls to `_targets` and `_assemble` in the parent
module. A job's midpoint is its completion time minus $p_i/2$. Write
$c_i=u_i-p_i/2$. Condition (1) says
$\sum_{i\in S}p_i c_i\ge w(S)^2/2$. Sort the jobs by $c_i$, and choose
a common ceiling $z$ so that $s_i=\min(c_i,z)$ satisfies
$\sum_i p_i s_i=W^2/2$. This is possible by continuity and the total
inequality. The implementation scans from the smallest cap, fixing it
when below the remaining target divided by the remaining weight, and
otherwise filling the whole suffix at that quotient.

At each prefix of weight $X$, the accumulated target area is at least
$X^2/2$. Unclipped prefixes satisfy this by (1). Across a clipped suffix
the area is a straight line joining the previous prefix to
$(W,W^2/2)$, so convexity of $X^2/2$ gives the bound throughout.

Group equal consecutive targets. With remaining probability $\rho$,
let $\mu_G$ be a common residual midpoint contribution per member of
group $G$, initially $s_i$ and $\rho=1$. Place groups as consecutive
segments in sorted order, each of width $w(G)$, and let $h_G$ be its
segment center. At every group boundary of weight $X$ the invariant is

$$
\sum_{G\ \mathrm{before\ boundary}} w(G)\mu_G
\ \ge\ \rho X^2/2,
$$

with equality at $W$. Choose the smallest adjacent ratio
$(\mu_R-\mu_L)/(h_R-h_L)$ as $\lambda$. With just one group choose
$\lambda=\rho$. The minimum cannot exceed $\rho$ because
$\mu_{\rm first}\ge \rho h_{\rm first}$ and strictly larger ratios
would force the total above equality. If the minimum equals $\rho$,
total equality likewise forces $\mu_G=\rho h_G$ throughout.

Give mass $\lambda/2$ to the sorted base permutation and mass
$\lambda/2$ to its reversal within each current group. Each job's two
midpoints average to its group center even for unequal widths.
Subtract $\lambda h_G$ from $\mu_G$ and $\lambda$ from $\rho$.
Prefix inequalities survive since $\sum_G w(G)h_G=X^2/2$ up to
each boundary. Residual contributions stay sorted. If mass remains,
merge every adjacent tie and repeat. Each such step removes at least
one boundary, and at the end all residuals vanish. This realizes each
$s_i$ and therefore obeys the deadlines. There are at most $n$ distinct
orders for $n>0$. The base is shared, and either the initial reversal
is the base or there are at most $n-1$ initial groups.

The implementation doubles midpoint units and records each boundary's
absolute disappearance time. At cumulative mass $t$ a current group's
residual value is its original weighted target average minus $t h_G$,
since any earlier subgroups tile its interval. Prefix sums give these
averages and all segment centers in constant arithmetic work. A heap
computes adjacent meeting times, updating only neighbors after a merge.
Meetings at zero handle initial ties. Simultaneous meetings can be
processed successively with no intervening probability. Time one is
the sentinel for boundaries surviving until the end. The resulting
linear-size representation determines the lottery without listing all
permutations. To sample, use the base with probability one half and
otherwise reverse groups at a uniform time in $[0,1)$. With maximum
reduced time denominator $B$, distinct times are at least $1/B^2$
apart. A uniformly chosen cell of width $1/B^2$ contains at most one
internal boundary time, so a second exact integer draw can split its
two portions. This is the parent module's `draw` procedure.

## Cost and verification

Reading $k$ complete orders takes $O(k(n+1))$ work including empty
inputs. For positive $n$, sorting, breakpoint search, and the merge
heap bring total arithmetic work to $O(kn+n\log n)$ with $O(n)$ stored
numbers beyond the supplied iterables. Listing every support order can
take $O(n^2)$ output space or time, and drawing one takes $O(n)$
arithmetic operations. These are counts of exact arithmetic operations.
Large input integers and unrelated rational denominators can increase
bit lengths and actual costs considerably.

`oracle.py` independently enumerates all permutations. For fixed orders
it filters the columns of completions $C^\pi$ by $L$ and minimizes the
worst ratio. For lotteries it maximizes $z=\sum_\pi y_\pi$ under

$$
y_\pi\ge0,\qquad
\sum_\pi C_i^\pi y_\pi \le d_i,\qquad
\sum_\pi (C_i^\pi-L_i)y_\pi\le0.
$$

A lottery of factor $\beta$ gives $y_\pi=\Pr(\pi)/\beta$. Conversely
$z>0$ yields probabilities $y_\pi/z$ with factor $1/z$. Thus an
optimum of zero proves infeasibility. The small exact simplex checker
verifies a primal solution and an equal dual bound against all original
columns. It uses neither the subset formula nor the prefix method.

## Two pitfalls with several limits

Take costs $(1,2,2)$ and orders $(1,2,0)$, $(2,1,0)$ and $(0,1,2)$.
Protect only the first two, using the same factor for each.

* With factor $2$, the limits by ID are $(5,4,4)$. For the comparison
  prefix containing job 0, adjoining the first limit job gives weight
  $3\le4$. Adjoining both gives $5>4$. Stopping at the first failed
  strict test would miss the factor five forced by job 0 finishing last.
  The reverse scan handles this case.
* With factor $13/8$, the limits are $(5,13/4,13/4)$. In (2), put job
  0 on the comparison side and try zero, one, then both other jobs on
  the limit side. The three numerators are $1,1/2,4$, with denominator
  one. A local test that stops at the first decrease misses the maximum.
  This bound of four is attained by choosing orders $(1,2,0)$ and
  $(2,1,0)$ with probability $3/8$ each and orders $(0,1,2)$ and
  $(0,2,1)$ with probability $1/8$ each. The two larger jobs have mean
  completion $13/4$ and the smaller job has mean completion four.
