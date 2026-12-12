# Weighted ranked search

## Scope

There are n nonempty jobs, each with a known positive integer cost pᵢ. A no-hit execution must cover every job. A batch pays all its assigned costs even on success. The hit set is fixed before the random draw. For each job, dᵢ is its earliest cumulative completion among k complete solo orders.

All singleton calculations below also work for arbitrary positive comparison numbers dᵢ. The ratio for nonempty hit sets can then be less than one. For example, p₁ = 1 and d₁ = 2 yield 1/2. If a miss has an independently imposed ratio of one, take the larger of one and the singleton value. Real solo orders always have dᵢ = pᵢ for at least one first job, hence R ≥ 1. For an empty universe use the convention specified by the caller.

## Why deadline prefixes suffice

Write w(S) = Σ pᵢ, q(S) = Σ pᵢ², D(S) = Σ pᵢdᵢ, all summed over S. The proposed optimum is

    R = max over S nonempty of (w(S)² + q(S)) / (2D(S)).

For a fixed draw follow the no-hit path and order jobs by first inspection, breaking simultaneous inspections arbitrarily. The solo success cost of a single hit is at least the completion cost Cᵢ in this permutation. For any S, removing all other jobs can only shorten those completions. Each unordered pair then contributes its cost product once to Σ pᵢCᵢ, in addition to the diagonal q(S). This gives the lower bound for every S, including when the policy adapts to failures. Equivalently, an adversary supported on a maximizing S can put mass pᵢdᵢ/D(S) on singleton i.

For an optimizing S let w = w(S). The slack w² + q − 2RD vanishes there and is nonpositive for every other subset, including the empty set. Removing i in S gives R dᵢ ≤ w. Adding j outside gives R dⱼ ≥ w + pⱼ. Thus every optimizer is a prefix of increasing deadlines that includes its entire final tie. Testing all prefix ends suffices. The construction below sorts by a different key.

Any singleton upper bound extends to multiple hits. Fix a member of the hit set with the least dᵢ. For each realized permutation the search succeeds no later than it would on that singleton alone.

## Weighted means and clipping

Let W be the total cost. Define cᵢ = R dᵢ − pᵢ/2. For any S,

    Σ over S of pᵢ cᵢ ≥ w(S)² / 2.

Sort by cᵢ and connect the successive cumulative masses and cumulative weighted sums by straight segments, starting at zero. Every vertex lies on or above t²/2 by the displayed inequality. Convexity gives the same everywhere. The total inequality permits clipping sᵢ = min(cᵢ,z) to reach Σ pᵢ sᵢ = W²/2. The clipped path follows the original up to the clipped suffix, then follows a chord to (W,W²/2). This remains above t²/2. At a given mass t the fractional left prefix minimizes the weighted sum, because replacing any chosen mass by available smaller-valued mass cannot increase that sum. Thus the clipped inequality holds for every subset. Only the ordered prefixes are needed for the algorithm.

## Constructing no more than n permutations

Group adjacent equal sᵢ in one fixed ascending order P. Let ρ be the remaining probability, initially one. Each group carries an unnormalized residual mean μ, initially its sᵢ. A group with mass w and initial coordinate L in this order has interval center h = L + w/2. P and the order obtained by reversing within each group have average individual midpoint h in that group. The midpoint of job i is its completion minus pᵢ/2.

At every group boundary x the weighted residual prefix sum is at least ρ x²/2, with equality at W. With two or more groups, take

    λ = min over adjacent pairs of (μ_right − μ_left)/(h_right − h_left).

This is positive. The first boundary implies μ₁ ≥ ρ h₁. If every gap ratio were larger than ρ, all later μ would exceed ρh, contradicting total equality. If the minimum is ρ, all groups must have μ = ρh. With one group use λ = ρ directly.

Emit mass λ/2 on P and λ/2 on its within-group reversal. Subtract λh from each μ and λ from ρ. For any boundary x, Σ wh over its left groups equals x²/2 by telescoping. Thus every boundary slack survives exactly. Residual means stay nondecreasing by the minimum-gap rule. Merge all new adjacent ties, retaining the remaining boundary inequalities. Each nonfinal step strictly decreases the group count. At ρ = 0 all residuals vanish. The expected completion is sᵢ + pᵢ/2 ≤ R dᵢ.

There are at most g stages for g initial groups. All stages use the same P, so there are at most g + 1 permutations. If g = n the first reversal is P itself. Otherwise g + 1 ≤ n.

A computational shortcut follows. At elapsed probability t = 1 − ρ the common group mean is a − t h, where a is the original weighted average of the sᵢ in that group. Every prior partition refined the current one, so its segment centers averaged to h. The absolute adjacent collision time is therefore (a_right − a_left)/(h_right − h_left), calculable from original sums. A heap of adjacent events with invalidated entries discarded supports O(n log n) arithmetic and comparisons. A draw needs only the partition at one probability threshold and a fair reversal bit.

## Sharp worst expected ratio over families

Use k = min(number of supplied orders, n), n = kq + s with 0 ≤ s < k. For k = 1 the bound is one. Otherwise the supremum over integer costs and order families is the unique r > 1 solving

    (k−s) q / ((q+1)r−1) + s(q+1) / ((q+2)r−1) = 1.

For a subset S assign each member to a witnessing order. Write mⱼ and Wⱼ for the counts and masses in these groups, W = w(S), Q = q(S). Restriction within each witness gives 2D(S) ≥ Σ Wⱼ² + Q. To bound the ratio by r it suffices that

    W² ≤ r Σ Wⱼ² + (r−1)Q.

Within a nonempty group, the sum of squares is at least Wⱼ²/mⱼ. Weighted Cauchy therefore proves the claim when Σ mⱼ/((mⱼ+1)r−1) ≤ 1. This summand is increasing and concave on nonnegative m, so the largest sum uses all n jobs split as evenly as possible. The stated equation is strictly decreasing in r from k to zero.

For equality with real costs, take disjoint balanced groups, one leading each order. Preserve each group's internal order in every scan. Each item's earliest completion is exactly its within-group completion. Give each item in group j cost proportional to 1/((mⱼ+1)r−1). All inequalities on the full set become equalities. Rational approximation and scaling suffice for the integer supremum.

If s = 0, equal costs achieve (n+1)/(q+1). Otherwise put a = q+1, b = q+2 and X = b(k−s)q + as(q+1). The quadratic is

    ab r² − (X+a+b)r + n+1 = 0.

Its discriminant equals both (X+1)² − 4as(q+1) and (X−1)² + 4b(k−s)q. It lies strictly between (X−1)² and (X+1)² and differs from X² by an odd integer. The supremum is then irrational and no integer-cost instance attains it.

## Why the support bound is sharp, even for two solo orders

Fix n ≥ 2 and any k between 2 and n. Use the disjoint balanced leading groups above, keeping every group's internal order in every scan. At the maximizing real costs, the full set alone attains the supremum r. Indeed restrict the groups to any nonempty proper subset and assign each remaining item to its own group's leading order. At least one group count decreases and none increases. The strictly increasing summand m/((m+1)r−1) now yields a sum strictly below one, so the weighted Cauchy argument gives a strict inequality.

Normalize Σ pᵢ = 1. Near that cost vector the full set continues to be the unique maximizer by continuity and finiteness of the subsets. Every singleton constraint is then tight in every optimal lottery, since the positive weighted sum is tight. For the specified solo orders throughout this neighborhood, d = Dp. Here D is block diagonal with unit lower triangular blocks, one per group in group order. Thus det D = 1 and D+Dᵀ = I + J_blocks, where J_blocks has ones within each group and zeros elsewhere.

For each lottery permutation form the matrix with entry 1 in row i, column j when j is at or before i, and 0 otherwise. With m supported orders, their convex combination A satisfies A p = R D p and A + Aᵀ = I + J, where J is all ones. Put M = R D − A + J/2. Then

    M + Mᵀ = (R−1)I + R J_blocks,       p = M⁻¹ 1 / 2.

The first identity ensures invertibility because R > 1. The second follows from the singleton constraints and normalization. There are m−1 free mixture probabilities. The determinant det(RD−A) vanishes and is monic in R, so R is algebraic over the field those probabilities generate. The same holds for all coordinates of p. Choosing n−1 algebraically independent coordinates in the normalized neighborhood forces m ≥ n. The set of cost vectors admitting an optimum on fewer than n orders is relatively closed there. Take a converging sequence of such vectors, restrict to a fixed support by finiteness and pass to a convergent subsequence of mixture weights by compactness. The ratio is continuous. Hence an open neighborhood also needs n orders, and a rational point scaled to integers gives the claim.

An elementary alternative uses Cramer's rule. For a fixed support, pᵢ = Pᵢ/Q with common Q ≠ 0 and degrees at most n in R and the m−1 probabilities. Multiply the coordinate monomials of degree at most h in p₁,…,pₙ₋₁ by Qʰ. Reduce powers of R modulo the monic determinant equation. Since that equation has total degree at most n, total degree stays at most nh while R-degree drops below n. The resulting span has dimension at most n times binomial(nh+m−1,m−1), eventually less than binomial(h+n−1,n−1) when m<n. A nonzero polynomial in the coordinates must vanish on costs admitting this support. Taking the product over finitely many supports proves that some rational point near the maximum escapes them all.

There are small integer examples. For ABC and BCA with costs (2,1,1), deadlines (2,1,2), R = 11/7 needs three orders. For ABCD and CDAB with costs (1,2,2,3), deadlines (1,3,2,5), R = 41/26 needs four. The latter has an optimal lottery on ACBD, CABD, BCAD and DBCA with probabilities 67/78, 11/390, 7/78 and 3/130. For every choice of n−1 distinct permutations the completion vectors minus R d have a nonzero determinant restricted to n−1 coordinates. No convex combination of fewer than n vectors can therefore be zero.

## Sharp benefit of randomization

Let C = maxₜ Σ_{dᵢ≤t} pᵢ/t be the deterministic optimum, taking the sum over jobs due at t or earlier. Take a maximizing t and its prefix S, with W = Ct and y = q(S)/W². Then C/R ≤ 2/(1+y) since D(S) ≤ Wt. If y ≥ 1/k this is at most B = 2k/(k+1).

Otherwise the witness groups above give 2 D(S) ≤ 2Wt − W²/k + q(S). Indeed after each witness job there is still space before t for every later job in its group. Multiply the remaining-space inequalities by the individual costs and sum. Therefore

    C/R − B ≤ (C−B)(y−1/k)/(1+y).

This proves the claim if C ≥ B. If C ≤ B use R ≥ 1 directly. Equal unit costs achieve equality by assigning k different initial jobs, finishing those k jobs in the first k slots of every order, then following the same common tail.

## Independent checks

Run `python3 -B challenge.py --quick` or `python3 -B challenge.py`. The companion `oracle.py` knows nothing of the prefix or midpoint formulas. It enumerates permutations and solves an exact linear program by integer pivots. Each certificate includes a primal lottery and dual distribution on singleton jobs, with equality and all inequalities independently checked. The exhaustive oracle uses at most seven jobs. The quadratic reference implementation in `construct.py` is tested separately at larger sizes. The checks include unrealizable deadlines, ties, every small subset and hit set, arbitrary integer scales and large exact costs. The saved counts appear in `results.json`. A full-support count describes the constructed lottery, without claiming minimality except where tested by minors.
