# Finding the guarded optimum in logarithmically many scans

The [jump solver](guarded.py) can require [n + 1 scans](SCANS.md). A [second solver](fast.py) uses at most $1+\lceil\log_2 h\rceil$, where $h$ is the number of distinct ratios $f_i/d_i$. Each feasibility scan costs at most linear work after sorting. The final scan finds the exact rational answer, even when it is strictly between tested values.

## Split the jobs at the unknown optimum

The fixed additive costs are $p_i>0$. Let $f_i$ be each job's cumulative completion in the favorite order and $d_i$ its earliest completion in any supplied order, including the favorite. The expected favorite factor is capped by $\alpha\ge1$. We minimize the expected factor $x$ against the best solo order.

For a set $S$ write

$$
w(S)=\sum_{i\in S}p_i,\qquad
g(S)=\tfrac12\left(w(S)^2+\sum_{i\in S}p_i^2\right).
$$

Define $F(S)=\sum_{i\in S}p_i f_i$ and $D(S)=\sum_{i\in S}p_i d_i$. For a proposed factor $x$ each job has the effective completion cap $\ell_i(x)=\min(\alpha f_i,x d_i)$. The weighted lottery criterion says $x$ is feasible exactly when

$$
g(S)\le\sum_{i\in S}p_i\ell_i(x)
$$

for every subset. Necessity follows by summing weighted completions. Sufficiency follows by clipping midpoint targets and mixing orders as in the [weighted solver](weighted.py). A violation of maximum size must be a prefix in increasing effective caps. Indeed, removing a member shows its cap is at most $w(S)$ and adding a nonmember shows its cap is at least $w(S)+p_i$. These conditions also apply to any tight nonempty subset at a feasible factor.

Let $\beta$ be the optimum. Job $i$ switches to the favorite at $x=\alpha f_i/d_i$. Sort the distinct breakpoints and find the first feasible one by binary search. Feasibility is monotone. The largest breakpoint is feasible because every limit then equals the favorite limit. For a trial $x=\alpha s/t$, merge favorite jobs with $t f_i<s d_i$ in favorite order and the others in best-deadline order. Their scaled limits are $t f_i$ and $s d_i$ respectively. Check all prefixes in one pass, stopping at the first violation.

If $z$ is the first feasible breakpoint, split jobs into

$$
A=\{i:\alpha f_i/d_i<z\},\qquad B=\{i:\alpha f_i/d_i\ge z\}.
$$

The same sets result from replacing $z$ by $\beta$, since all smaller breakpoints are infeasible. **Equality belongs to B.** This keeps the variable side of a tight inequality nonempty even when $\beta$ is a breakpoint.

## Recover the exact value

For any disjoint sets $I,J$ with $J$ nonempty, feasibility implies

$$
x\ge\frac{g(I\cup J)-\alpha F(I)}{D(J)}.
$$

Conversely, all these inequalities suffice. The case with empty $J$ holds already by feasibility of the favorite itself, and the minimum cap selects the more restrictive side for each job. Consequently, some inequality with $J$ nonempty is tight at $\beta$. Its chosen caps must all attain the corresponding minima, or the minimum-cap constraint would be violated. Moving any tied jobs to $J$ preserves equality and keeps $J$ nonempty.

The union is a tight effective-deadline prefix. Its intersections with $A$ and $B$ must be a favorite-order prefix $A_i$ and a best-deadline prefix $B_j$. Hence

$$
\beta=\max_{i\ge0,\ j\ge1}
\frac{g(A_i)+g(B_j)+w(A_i)w(B_j)-\alpha F(A_i)}{D(B_j)}.
$$

For fixed $j$, appending job $u$ to reach prefix $A_i$ increases the numerator by

$$
p_u\big(w(B_j)+w(A_i)-\alpha f_u\big).
$$

The threshold $\alpha f_u-w(A_i)$ never decreases as $i$ advances. The favorite completion increases by at least the cost of the appended job, and $\alpha\ge1$. Therefore the last maximizing $i$ is found by taking every nonnegative increment up to the first negative one. As $j$ increases, that index can only advance. One two-pointer scan tests all necessary pairs. Merge the two winning prefixes by effective deadline to return a tight witness.

For example, costs $(3,1)$, favorite order AB, other order BA and $\alpha=11/10$ give breakpoints $11/10$ and $44/10$. The optimal $\beta$ is $13-9\alpha=31/10$, strictly between them.

## Cost and checks

After reading the orders, sorting and the feasibility scans take $O(n\log n)$ arithmetic operations and $O(n)$ extra storage. The prefix-pair pass and witness construction are linear. Breakpoint comparisons use integer cross-products. Only the returned ratio needs reduction to lowest terms. Constructing the final lottery also takes $O(n\log n)$ arithmetic operations. The bit cost of those operations still depends on the input numbers. For an empty universe the helper returns factor one and zero scans.

On the sharp family at cap $29/20$, the two algorithms give the same factor $31/20$.

| Jobs | Jump scans | Binary checks plus prefix-pair scan |
|---:|---:|---:|
| 2 | 3 | 2 |
| 8 | 9 | 4 |
| 32 | 33 | 6 |
| 128 | 129 | 8 |
| 512 | 513 | 10 |

These are scan counts. A scan can stop early, sorting has a cost, and on other inputs a jump can find the optimum in one step.

Run `python3 -B check_fast.py` in this directory, or add `--quick`. The [tests](check_fast.py) compare both algorithms on small inputs, exact breakpoints, large integer scales and the family requiring linearly many jumps.
