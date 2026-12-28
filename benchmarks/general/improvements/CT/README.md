# Exact batch pricing with fixed integer weights

A plan has integer base cost a and uses b units, with 0 ≤ b ≤ N. Its quote at fee x is the pair (a + bx, b). Minimize lexicographically, so the cheaper quote wins and ties favor fewer units. The set of feasible plans must stay fixed. Queries are nonnegative integers. The output preserves duplicates and input order.

This method draws on the original requested-fee crossing search and the rival's rational support queries. A support query finds the best line at one price. Here every query uses the same pre-scaled base costs. A bound on the possible advantage of an unknown line can eliminate whole groups of requested prices.

The same approach applies to image partitioning. A block may either stay whole at a known distortion or split into four children. Minimize total integer distortion plus a charge per final block. A bottom-up minimum between a single block and the sum of four child solutions supplies the scalar solver. The maximum number of blocks bounds N.

## One scale for all crossings

Set S = N² + 1. Precompute each base cost times S. The inner dynamic program minimizes Sa + hb, using only an integer charge h. To solve at p/q with 1 ≤ q ≤ N, choose h = floor(pS/q) + 1. Write δ = qh − pS. Then

    q(Sa + hb) = S(qa + pb) + δb
    1 ≤ δ ≤ q,    0 ≤ δb ≤ N² < S.

The second term breaks ties exactly. Divide the winning packed value times q by S. The quotient is the cost numerator, and the remainder divided by δ gives b. Subtraction recovers a. This also works for negative costs with floor division. At integer fees use q = 1. An empty route uses zero units and needs only integer evaluation.

The rational support rival instead multiplies each route cost and booking reward by a new scale inside each solve. Pre-scaling removes those repeated multiplications at the expense of storing scaled inputs and sometimes using wider integers.

## Which prices need a solve?

Optimal unit counts cannot increase with price. Adding the optimality inequalities at two fees proves this directly. For equal endpoint counts, the minimum intercept is fixed throughout. Otherwise let the bounding lines be a + bx and c + dx with b > d. They cross at t = p/q with p = c − a and q = b − d. Adjacent slopes leave no intermediate count. For a larger gap, if the right line wins at t, each bounding line wins from its known endpoint to t by linearity. Otherwise the winner at t has a strictly intermediate slope.

There is a stronger certificate for sparse prices. Suppose the minimum at t lies D/q below the common value of the two lines. Every alternative improving on the left line within the interval must use at least one fewer unit. Moving left from t reduces its possible advantage by at least one per price unit. Consequently the left answer is certain for x < (p − D)/q. The right answer is certain for x ≥ (p + D)/q. The different inequalities preserve the tie rule. Binary searches remove those certified ranges before further splits.

If t falls outside an unresolved slice, solve its nearest endpoint instead. When slopes are plentiful and consecutive prices surround t, the search can instead solve the first price to its right, including equality. Each probe consumes a slot or splits into two smaller disjoint slices. An explicit stack avoids recursion depth limits.

For Q quotes, use a direct integer table if the fee span contains at most 4Q integers. During support discovery use sorted distinct prices instead if the squared endpoint slope gap exceeds Q, limiting speculative work on repeated inputs. These cutoffs are heuristics. With M table slots, discovery takes O(M) scalar solves in the worst case. Table construction and output outside those solves cost O(Q + M) for dense prices or O(Q + M log M) expected for sparse prices. The table and replies use O(Q) space. Integer bit costs still matter.

## Application reductions

* **Routes.** Process incoming edges in topological order. The common leg charge is added after the minimum. Setup and each solve are linear in edges.
* **Bookings.** For half-open jobs sorted by end, recognize independent groups whose members all share a point. A group retains its largest reward. A start before the previous group's end or an overlap lacking a common point forces the general algorithm. Sorted group rewards and prefix sums give a quote from all rewards strictly above the fee. For n jobs and g groups this costs O(n + g log g + Q log(g + 1)). It extends the rival's disjoint-job shortcut. For general overlaps, keep only jobs improving the best reward seen for their compatible prefix. A rejected job extends the same optimum as an earlier, at least equally rewarding job. Rewards at or below the minimum fee cannot improve even on skipping. By induction discarded endpoints never change a prefix optimum. Building links costs O(n log n), followed by one pass over retained jobs per solve.
* **Tree cover.** When all site prices are nonnegative throughout and depth is at most two, use the rival's independent junction choices. With the root installed each junction competes with all its leaves. Sort the switches and fill the price table. Skipping the root forces its children, giving one competing line. Its winning region is an intersection of half-lines, so a single interval overwrite settles the comparison. For general trees subtract the maximum independent set from the total weight. In reverse order the gain of a vertex is its weight less the positive gains of its children. An affine gain with the same weak sign at both endpoints has that sign throughout. Fold its positive part into the total and parent once. Retain unresolved vertices and their ancestors. This costs linear setup and a pass over the retained vertices per solve.

## Checks and limits

Run `python3 -B check.py trial.py competitor.py` with the two reviewed source files. The checks compare all five methods on complete replies and independently enumerate 306 small instances. Another 200 synthetic line families check the support calculation.

| Batch | Original crossing solves | Rational rival solves | Fixed-scale solves | Rival and fixed-scale visits |
|---|---:|---:|---:|---:|
| Routes, both seeds | 21 | 14 | 14 | 1,680 and 1,680 |
| Shallow covers, both seeds | 38 | 0 | 0 | 0 and 0 |
| Overlapping bookings, both seeds | 21 | 14 | 14 | 1,232 and 903 |
| Disjoint bookings, both seeds | 98 | 0 | 0 | 0 and 0 |
| Unrequested crossings | 4 | 17 | 3 | 816 and 144 |
| Dense switches | 17 | 32 | 17 | 3,072 and 1,632 |
| Repeated endpoints | 2 | 25 | 2 | 1,800 and 144 |
| Competing booking groups | 16 | 13 | 0 | 468 and 0 |
| Mixed-cost chain | 2 | 2 | 0 | 64 and 0 |
| Deep tree with 64 leaves | 16 | 9 | 9 | 648 and 72 |
| One fractional switch | 4 | 3 | 4 | 15 and 20 |

A visit counts one edge, job or site in a scalar solve. Setup, discovery arithmetic, sorting, allocation and output are additional work. For example, the two route batches still require scaling 240 input edges once. Zero solves still require recognizing and evaluating the special structure. These counts do not establish elapsed performance.

The sparse example has 16 stages. Each extra leg saves a different amount from 10,000 through 10,015. All 32 requested fees lie near 0 or 100,000. One crossing query after the endpoints rules out every intermediate line at those prices. Conversely, a four-leg zero-base path competing with a one-leg path costing five crosses at 5/3. For fees 0 through 3, probing neighboring integer fees spends one extra solve compared with the rational rival. Closely spaced switches can require work at every price. Sparse sorting and tree compression can also lose when few solves would have sufficed.
