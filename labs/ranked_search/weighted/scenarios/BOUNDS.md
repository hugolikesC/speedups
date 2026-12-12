# Exact search over a convex hull of cost vectors

## Why finitely many scenarios suffice

There are $n$ jobs, $k$ fixed rival permutations and $m$ positive cost
vectors $p^s$. Any $x=\sum_s\lambda_s p^s$ with nonnegative weights
summing to one is possible. The same $x$ applies to every order on the
query. Costs add and a search stops after paying for a matching job in
full, or after all jobs on a miss.

For any fixed rival and hit set, let $i$ be the rival's first matching
job. The candidate stops no later than its own completion of $i$.
Conversely a hit only at $i$ requires those exact completions. Thus it
suffices to impose all singleton constraints. A miss everywhere costs
the same for all orders. A factor against the cheapest rival amounts
to that factor against every rival.

Let $C_i^s$ and $F_{ri}^s$ denote the candidate and rival $r$ prefix
costs through job $i$ in scenario $s$. Fix a comparison factor $\beta$
and optional rival caps $\alpha_r$, setting absent caps to infinity.
The required inequalities at the supplied vectors are

$$
 C_i^s \le \min(\beta,\alpha_r)\,F_{ri}^s
 \qquad\text{for all }i,r,s. \tag{1}
$$

Both completions are linear in the cost vector, so multiplying by
$\lambda_s$ and summing preserves every inequality. Conversely every
supplied vector is in the hull. This proves exactness for the whole
hull and justifies `evaluate`, which maximizes the realized singleton
ratios for each rival separately. In particular the two endpoints of
an affine one-parameter cost model on a closed interval suffice.

## A lower bound from any candidate last job

For nonempty $A$ define $T_s(A)=\sum_{i\in A}p_i^s$ and

$$
 b_{ri}(A)=\max_s T_s(A)/F_{ri}^s.
$$

Whichever job $i$ comes last among $A$ must finish no earlier than
$T_s(A)$ in every scenario. It must satisfy $b_{ri}(A)\le\alpha_r$
for each rival. If no such job exists, no plan satisfies the caps.
Otherwise the minimum of $\max_r b_{ri}(A)$ over these eligible
$i\in A$ is a lower bound on the optimal factor.

If $A$ is the remaining set in a backward construction, a job meeting
$b_{ri}(A)\le\min(\beta,\alpha_r)$ for every rival may be put last.
In a feasible order of the remaining prefix move that job to its end.
Its new completion is $T_s(A)$, and other shifted jobs finish earlier
in every scenario. The already placed suffix keeps all its completion
times. This exchange preserves feasibility.

## One release per job and rival

Start with all jobs remaining and $\beta=1$. A rival releases jobs in
reverse order. Release means the job meets that rival's inequality (1)
for placement now. Releases persist as $A$ shrinks and $\beta$ grows.

For a given rival, the unreleased jobs form a prefix. They are all
still present, since placement needs all $k$ releases. Write $f_s$
for the current prefix cost in scenario $s$. The last job of that
prefix requires factor

$$
 z=\max_s T_s(A)/f_s.
$$

Every earlier job requires more since all the positive prefix costs
strictly decrease when stepping backwards. Thus the maximum over
scenarios can be taken **before** adding one heap entry for this rival.
If $z>\alpha_r$, the whole prefix is blocked at this stage.
Otherwise enter $(z,r)$ in a minimum heap.

Pop the smallest threshold, raise $\beta$ to it if necessary and release
the corresponding job. Shorten that rival's prefix, subtracting the
job's cost in each scenario. If the job still needs releases, update
just that rival's entry. Once all rivals have released a job, put it
last among the remaining jobs, subtract its costs from all remaining
totals and rebuild the heap. Rivals blocked earlier can become active.

Every increase to $z$ is necessary. Immediately before the pop each
remaining job still lacks a release from some rival. That rival either
blocks this job under its cap or requires at least $z$, the smallest
available threshold. Hence the current remaining set forces a factor
at least $z$ by the last-job bound. An empty heap with jobs remaining
means every remaining job is blocked by a cap.

On success all placements meet (1) at the final factor. The remaining
set at the last increase is a prefix of the resulting order and gives
a matching lower bound. Without any increase the universal lower bound
one is attained. On failure the remaining set proves infeasibility.

## Arithmetic cost and context

For $n>0$, there are exactly $kn$ releases on success and at most this
many on failure. The heap holds at most $k$ entries. Each release costs
$O(m)$ for the new prefix and threshold plus $O(\log(k+1))$ for heap
operations. The at most $n$ rebuilds each cost $O(mk)$. Thus the total
is $O(kn(m+\log(k+1)))$ arithmetic operations and $O(mk+n)$ working
numbers after storing the $O((m+k)n)$ input entries. Evaluation costs
$O(mkn)$. Empty vectors take $O(m+k)$ input work. Bit lengths affect
the cost of exact arithmetic.

Reverse placement is related to [Lawler's sequencing method](https://pubsonline.informs.org/doi/10.1287/mnsc.19.5.544).
For finite scenarios, [Kasperski and Zieliński, Theorem 3](https://link.springer.com/article/10.1007/s10951-015-0444-y)
give an $O(mn^2)$ algorithm for minimizing worst maximum weighted
tardiness. Without additional caps, the present objective fits that
general model with due dates zero and scenario weights
$1/\min_r F_{ri}^s$. A direct scan can also discard jobs violating
hard limits before choosing the last job. Here the fixed rival rankings
let the implementation process ordered releases. The test suite
compares its decisions with a separate dense reverse scan.
