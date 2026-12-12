# The price of protecting a favorite order

Suppose each of $n$ jobs costs $p_i>0$, finishes at $f_i$ in the favorite order and finishes as early as $d_i$ in a portfolio of orders. All orders start at zero and run without idle time. A schedule may use any permutation. Given $\alpha\ge1$, how small can $\beta$ be while meeting **both** limits on every job?

$$
C_i\le\alpha f_i,\qquad C_i\le\beta d_i.
$$

For random schedules, replace both occurrences of $C_i$ by $E C_i$. The target is fixed before the random draw. For either interpretation, the optimal factor takes $O(n\log n)$ arithmetic operations and linear space, or **linear work given the jobs sorted by $d$**. The two optimal tradeoff curves over all $\alpha$ can each have quadratically many pieces even with just two input orders.

These are additive work guarantees. Latency, setup costs, unknown job lengths and simultaneous execution are outside the model. For searches charging every member of a batch, even on success, a no-hit path gives a permutation after dropping repeats and splitting batches. The earlier answers on a singleton are identical until its first test. Conversely, any fixed set of hits finishes by each member's singleton time, which covers different witnesses for the two benchmarks. A complete miss charges the full universe. Both empty-case factors are one. Below, assume $n\ge1$.

## One usable safeguard

Interleave the favorite and any proposed order by merging their completion times scaled by $\alpha$ and $\alpha/(\alpha-1)$ respectively, for $\alpha>1$. Keep only the first occurrence of each job. By time $t$ the two lists nominate work at most $t/\alpha+t(\alpha-1)/\alpha=t$. This proves both limits **on each draw**, including when the proposed order is random. The extra factor is relative to the proposed order. At $\alpha=1$ keep the favorite. Even the expected caps force its first job to finish first almost surely, then its second, and so on. Both optima are then $\max_i f_i/d_i$.

For $k\ge2$ portfolio orders including the favorite and $\alpha>1$, the sharp universal factor against the best, over all finite sizes, is

$$
\max\{k,(k-1)\alpha/(\alpha-1)\}.
$$

For $k\ge2$ there is no finite universal factor at $\alpha=1$. For the proof set $c_1=\min(\alpha,\beta)$ and $c_2=\cdots=c_k=\beta$. The same merge works when $\sum 1/c_j\le1$. If the sum is $s>1$, start order $j$ with its own disjoint group of $\lfloor L/c_j\rfloor$ unit jobs. Summing all expected limits gives at most $L^2s/2+O(L)$, below the required total $L^2s^2/2+O(L)$ for large $L$. Thus randomization cannot improve this universal bound. One order alone gives factor one.

<details>
<summary>Sharp extra factor relative to the unprotected optimum</summary>

If the proposed order attains the best unprotected deterministic or expected factor, the same two-list merge loses at most $\alpha/(\alpha-1)$ against that optimum. For each fixed $\alpha>1$, this multiplier is sharp in both interpretations.

Take $m=\lceil k/(\alpha-1)\rceil-1$ initial unit jobs followed by $k$ more unit jobs. Include the favorite and each order promoting one of the last $k$ jobs to the front. The best times are $1,\ldots,m$ on the initial group and one on the last group. For large $k$, the unprotected deterministic optimum is $k+1$. The unprotected expected optimum is $(k+2)/2$. Indeed without protection the tests reduce to $d$ prefixes. For the last group plus $i$ initial jobs the required ratio is

$$
\frac{(k+i)(k+i+1)}{2k+i(i+1)}\le(k+2)/2
$$

because cross-multiplication leaves $k(i-1)(i-2)\ge0$. There is equality at $i=1$. Protection forces deterministic $\beta\ge k+m$ because $\alpha m<k+m$. Summing all expected completion constraints forces

$$
\beta\ge(k+1)/2+m-(\alpha-1)m(m+1)/(2k).
$$

Dividing by the respective unprotected optima gives the claimed limiting factor.

</details>

## Why interpolating two optimal solutions can fail

Take favorite $ABC$, rival $CBA$, and lengths $(1,M,1)$ with $M\ge3$. Both outer jobs have best time one. With $\alpha=5/4$, the exact expected optimum is $7/4$. Their completion times sum to at least three, and mixing $ACB$ and $CAB$ in proportions $3/4,1/4$ attains the bound. The middle job finishes by $M+2\le5(M+1)/4$.

Without protection the optimum is $3/2$, forcing both outer means to equal $3/2$. Mixing the favorite with **any** such optimal lottery permits at most half its mass on the lottery. The mean for $C$ is then at least $M/2+7/4$. The loss is unbounded.

Deterministic interpolation can even predict an infeasible value. For opposite orders of two jobs with costs $(2,1)$ the optimum drops from $3$ to $3/2$ exactly at $\alpha=3/2$. At $\alpha=5/4$, the reverse order can have probability at most $1/2$ in expectation. Giving it exactly that probability attains the optimum $2$. A pathwise favorite limit forces the favorite on every draw.

## Run the exact checks

Run `python3 -B oracle.py` with Python 3.10+ and its standard library. Jobs are indexed from zero in favorite order. Use integers or fractions.

~~~python
from fractions import Fraction as F
from oracle import Lottery, frontier, protect, solve

costs, best = (1, 100, 1), (1, 101, 1)
a = F(5, 4)
plan = solve(costs, best, a, linear=True, priority=(0, 2, 1))
assert (plan.deterministic, plan.expected) == (2, F(7, 4))
assert frontier(costs, best).at(a) == (2, F(7, 4))
assert protect(costs, (2, 0, 1), a) == (0, 2, 1)
lottery = Lottery(costs, plan.deadlines)
assert lottery.distribution() == {(0, 2, 1): F(3, 4), (2, 0, 1): F(1, 4)}
~~~

Use `lottery.draw(bit)` with an independent fair bit callback for one draw without listing the support. `plan.tight` names a set certifying the expected lower bound.

The checker compares both solvers against permutation and subset enumeration on 1,783 instances. It certifies both **entire curves** in 443 cases. These include all 442 portfolios with one through four jobs, costs in $\{1,2\}$ and an arbitrary second order, plus three unit jobs each ranked first somewhere. It compares every deterministic jump, verifies that each expected segment comes from a valid constraint, and checks all constraints at the vertices and on the final ray. Eight larger cases use primal schedules and tight lower bounds. A 16-job case has 65 pieces on each curve.

## One nested family gives both sharp answers

Write $P(S)=\sum_{i\in S}p_i$, $G(S)=(P(S)^2+\sum_{i\in S}p_i^2)/2$. Sort by $d$ with arbitrary tie breaks. Let $D_j$ be the first $j$ jobs, $\delta_j$ their last $d$, and $F_i$ the first $i$ favorite jobs. In the proof, indices for favorite prefixes start at one and $D_0=F_0=\varnothing,f_0=0$. Define

$$
W_{ij}=P(F_i\cup D_j),\quad
r_j=\max\{i:W_{ij}>\alpha f_i\},\quad U_j=F_{r_j}\cup D_j
\qquad (j=1,\ldots,n).
$$

The strict test holds at $i=0$. The difference $W_{ij}-\alpha f_i$ never increases with $i$ since adding a job raises work by at most its duration. It never decreases with $j$. Hence both pointers advance only forward. Maintain union mass and membership flags, adding each job at most once.

### Deterministic answer

The minimum is $\max_j P(U_j)/\delta_j$. Necessity follows from $W_{ij}\le\max(\alpha f_i,\beta\delta_j)$ by taking $i=r_j$. For sufficiency, at any time $t$ the jobs due by $t$ under the earlier of the two deadlines form such a union. Its work is at most $t$ by the same inequality for every $i,j$, including empty prefixes. Earliest-deadline order works.

The code produces a schedule directly during the sweep. When the next job in $d$ order is new, append the newly forced favorite jobs in favorite order, then that job. Its favorite index $k$ exceeds $r_j$ because $W_{kj}=W_{k,j-1}$ and the job was still unserved. Each newly forced job $i$ finishes at $W_{i,j-1}\le\alpha f_i$, and the requested job finishes at $P(U_j)\le W_{kj}\le\alpha f_k$. An already served job changes no union. Thus all $D_j$ finish by the claimed bounds.

### Expected answer

Put $b_i=\min(\alpha f_i,\beta d_i)$. Expected feasibility is equivalent to

$$
\Delta(S)=G(S)-\sum_{i\in S}p_i b_i\le0\quad\text{for every } S.
$$

This is the weighted search game of [Hellerstein and Lidbetter, Theorem 9 and section 6.1](https://arxiv.org/pdf/2104.10236#page=19) with inspection times $p_i$ and damage rates $1/b_i$. Necessity also follows by charging each pair of jobs in $S$ once, plus each job's squared duration. The lottery proof below establishes sufficiency directly.

**Only the same $n$ sets $U_j$ need testing, simultaneously for every $\beta$.** In fact jobs in $U_j\setminus D_j$ can use the looser favorite deadline $\alpha f_i$ in that test.

Suppose a violation exists. Choose a smallest set $S$ maximizing $\Delta$, and put $T=P(S)$. Removing a member or adding an outsider gives

$$
b_i<T\quad(i\in S),\qquad b_i\ge T+p_i\quad(i\notin S).
$$

The first inequality is strict by minimality. Take $D_j=\{i:\beta d_i<T\}\subseteq S$. It is nonempty since otherwise the entire violating set would be priced at feasible favorite deadlines. Every remaining member has $\alpha f_i<T\le\beta d_i$. The last such member in favorite order, if any, therefore has $W_{ij}\ge T>\alpha f_i$. This gives $S\subseteq U_j$. If a first missing favorite job $i\le r_j$ existed, we would have $\alpha f_i<W_{ij}\le T+p_i$, contradicting the outsider inequality. So $S=U_j$ and even the looser test catches the violation.

The default solver uses the original deadlines on these sets. Maintain $x$ as the current necessary factor, initially zero. The constraint for a growing set is

$$
G(U_j)\le \sum_{i\in U_j} w_i\min(x,t_i),
\quad w_i=p_i d_i,\qquad t_i=\alpha f_i/d_i.
$$

At $x$, write the right side as $A+Bx$ using a constant for $t_i<x$ and slope $w_i$ otherwise. If it falls short, raise $x$ to $(G-A)/B$. The affine extension dominates the true sum, so this never overshoots. Transfer all crossed terms to the constant part and repeat if necessary. A sorted list of breakpoints suffices. A future job whose breakpoint was passed starts capped. Every correction either resolves one constraint or crosses another breakpoint. A zero slope cannot fail because the favorite is feasible. The returned tight set has positive left slope and certifies that every smaller value fails.

<details>
<summary>Linear time after sorting only by the solo benchmark</summary>

Set the `linear=True` option. Represent successive differences of the prefix deficits by rows

$$
L(x)=a-bx-\sum w\min(x,t),\qquad b,w\ge0.
$$

Initially a row adds the increment of $G$ and one term for each new job. Feasibility means every running sum is nonpositive. Keep an interval with infeasible left endpoint zero initially and feasible right endpoint initially $\max t_i$. Each row is nonincreasing. Its first nonpositive point, clipped to either endpoint when needed, takes linear work in the row size. Test the median breakpoint. If the value is positive, all terms at or below that breakpoint become constants for the remaining search. Otherwise all at or above it become linear. Repeat on at most half as many terms and solve the final affine equation. Use deterministic linear selection by groups of five. Equality goes to the linear branch to find the start of a plateau.

Pair consecutive surviving prefix constraints. The second minus the first is its intervening row. Find that row's crossing in every pair. Pivot at the median of **all** pair crossings and all remaining individual breakpoints. Test every prefix there.

* If feasible, keep the left part. Pairs crossing at or above the pivot need only their second constraint throughout this interval.
* If infeasible, keep the right part. Pairs crossing at or below the pivot need only their first constraint.

Clipping is safe. The left endpoint cannot be a feasible pivot, and the right endpoint cannot be an infeasible pivot. Drop the redundant prefixes by adding their rows into the next retained difference. Absorb breakpoints outside or on the new endpoints into constants or slopes. With $m\ge2$ prefixes and $u$ terms, at least half of $\lfloor m/2\rfloor+u$ objects disappear per pass. This is at least $(m+u)/6$. All work per pass is linear in the current size. Solve the last row directly.

</details>

<details>
<summary>Exact lottery with at most n orders and a linear-time draw</summary>

Sort jobs by target midpoint $a_i=b_i-p_i/2$. Every prefix has $\sum p_i a_i\ge P^2/2$ for its own mass $P$. Clip these targets at a common ceiling until equality holds for the whole list. A scan finds the ceiling using remaining area divided by remaining mass. The clipped tail makes a chord to the final point above the convex curve $P^2/2$, preserving every prefix inequality. Call the clipped targets $x_i$.

Start with singleton blocks in this sorted order. For a contiguous block $B$, let $\bar x_B$ be its weighted mean and $c_B$ the mass before it plus half its own mass. Move each block along $\bar x_B-tc_B$, merging neighbors as they meet, for $0\le t\le1$. Both intercept and velocity of the merged block are weighted averages of the two old values, so each trajectory is continuous. At time one the values are nondecreasing. The first is nonnegative by its original prefix constraint and their weighted sum is zero, hence all are zero. Therefore $x_i=\int_0^1 c_{B(i,t)}\,dt$.

Draw uniform $t$ and flip a fair coin between the original sorted order and reversing each current block internally. A job's midpoint is its completion time minus half its duration. The two job midpoints average to their block midpoint. Hence $E C_i=x_i+p_i/2\le b_i$. With $m$ initial blocks after merging ties at zero, there are at most $m$ positive intervals. They share one forward order. If $m=n$, the first reverse is also forward. Thus support is at most $n$. Listing all orders in the support takes at most quadratic arithmetic and space.

For one draw, put $y_i=x_i-tc_{\{i\}}$. Push singleton blocks onto a stack and merge adjacent blocks while left weighted mean is at least right. The resulting means strictly increase, and each internal prefix has mean at least its block mean. Merging preserves this property, since a prefix either lies in the left block or omits a suffix of the right. This partition is unique. Its first block is the longest prefix of minimum mean, then apply the same argument to the remainder. The moving blocks satisfy the property too, since after a merger the mean difference across any internal split only increases with $t$. Thus the stack recovers the desired blocks in linear work.

Each comparison asks whether $t$ exceeds or equals a rational meeting time determined by three interval endpoints. Refine one shared binary interval with fresh independent bits only when needed. There are at most $\binom{n+1}3$ possible thresholds, so needing more than $d$ bits for these comparisons has probability at most $\binom{n+1}3 2^{-d}$. The sampler uses $O(\log(n+1))$ expected random bits and $O(n)$ expected arithmetic after sorting. There is no fixed worst-case bit budget.

</details>

## If the protection budget changes

The deterministic curve is a right-continuous staircase. For each $j$ keep the floor $P(D_j)/\delta_j$. For $i>0$, each additional requirement $W_{ij}/\delta_j$ expires exactly when $\alpha=W_{ij}/f_i$. It suffices to use $i\notin D_j$ here, since a row that adds no work expires no later than its predecessor and gives no larger requirement.

The expected curve is convex, nonincreasing and piecewise affine. For disjoint job sets $A,B$ with $B$ nonempty, a necessary line is

$$
\beta\ge
\frac{G(A\cup B)-\alpha\sum_{i\in A}p_i f_i}
{\sum_{i\in B}p_i d_i}.
$$

Taking every such line is sufficient by expanding each minimum. The all-favorite constraint always holds. The following sweep produces at most $n^2$ lines for the same envelope.

Fix $j$ and use the relaxed $U_j$ test. Begin at $\alpha=1$ with all jobs present in $V$, initially priced at the favorite. Write $g=G(V)$, $H$ for the sum of $p_i f_i$ still favorite-priced, and $K$ for the sum of $p_i d_i$ already solo-priced. The active line is $\beta=(g-\alpha H)/K$ once $K>0$.

1. Jobs outside $D_j$ leave in reverse favorite order. The next one, $i$, leaves at $\eta=P(V)/f_i$. These times never decrease, since $\eta=1+P(D_j\setminus F_i)/f_i$. Remove $p_i f_i$ from $H$ and $p_iP(V)$ from $g$, using the old mass.
2. Jobs in $D_j$ transfer from favorite to solo in decreasing order of $r=f_i/d_i$. The next transfer occurs at $T=g/(H+rK)$, when $\beta/\alpha=r$. Move $p_i f_i$ out of $H$ and $p_i d_i$ into $K$.

Take the earlier event, preferring transfers on ties. Initially $g=H$, so the first transfer is at one. After a transfer, $H+rK$ is unchanged at that ratio and the next ratio can only decrease. A removal at $\eta\le T$ subtracts $\eta p_i f_i$ from the numerator of $T$ and $p_i f_i$ from its denominator, so $T$ cannot decrease. After all removals due by $\alpha$, exactly the outside jobs with $W_{ij}>\alpha f_i$ remain, giving $V=U_j$ even at ties. The consecutive lines agree at a transfer because $\beta d_i=\alpha f_i$, and at a removal because $g$ loses $\alpha p_i f_i$. Their slopes increase. This tracks the relaxed test exactly because $\beta/\alpha$ decreases between events and only the displayed events can change the set or the active branch. Even simultaneous events produce valid lower bounds. The final line is horizontal.

Each of $n$ sweeps takes $n$ events after sorting. Sorting the jumps and taking the upper envelope of the lines costs $O(n^2\log n)$ arithmetic and $O(n^2)$ space. Queries use binary search. Rational breakpoints come directly from sums and ratios of input products. Clearing common denominators keeps the bit lengths polynomial. Operation counts treat rational arithmetic and comparisons as unit cost.

<details>
<summary>Two orders can force quadratically many pieces on both curves</summary>

Take two lists $A,B$ with portfolio $AB,BA$, favorite $AB$. Let $X_i,Y_j$ be prefix durations within the lists, with corresponding $G$ values $U_i,V_j$. For positive prefix lengths, put $h=\alpha-1$. The deterministic answer is the maximum of

$$
\frac{X_i+Y_j}{\max(X_i,Y_j)},\qquad
1+X_i/Y_j\ \text{when } h<Y_j/X_i.
$$

Indeed, deadlines increase down each list, and the favorite deadline of the last $B$ job covers the whole union. The expected answer is

$$
1+\max_{i,j}\left\{\frac{X_iY_j}{U_i+V_j},
               \frac{X_iY_j-hU_i}{V_j}\right\}.
$$

Both terms follow from necessary lines. For sufficiency a smallest maximizing violation must consist of two prefixes by the marginal inequalities. Neither list can violate alone. The last selected $B$ job must be solo-priced since its favorite deadline covers the union. All earlier $B$ jobs are then solo-priced too, since $Y_j/(X_m+Y_j)$ increases, where $m$ is the length of $A$. The two terms cover either pricing of the first list.

Take $m$ unit jobs in $A$ and $r$ jobs in $B$ with cumulative times $Y_j=R^{j-r-1}$, $R=8m$. Multiplying all costs by $R^r$ gives integers. Each of the $mr$ distinct thresholds $Y_j/i$ gives a genuine deterministic jump, since the expiring values $1+i/Y_j$ strictly decrease with the thresholds and exceed two.

For every pair $i,j$ choose $h=2Y_j/(2i+1)$. At fixed $j$ the successive increments of the second numerator are $Y_j-h\ell$, giving unique maximum at $\ell=i$. Its value after division by $V_j$ is at least $1/(3Y_j)$ since $V_j\le Y_j^2$. All first terms are at most one. Earlier columns have $Y_k<h$ and negative second terms. Later columns give at most $2m/(RY_j)$ because $V_k\ge Y_k^2/2$. Thus every indicated line wins strictly on an open interval. Both curves have $mr+1$ pieces including the final plateau. Balanced list lengths give $\lfloor n^2/4\rfloor+1$. This construction uses a wide range of costs.

</details>

<details>
<summary>The quadratic lower bound persists with integer costs at most n</summary>

Use the two-list formulas above. For $m$ divisible by 16, take $m$ jobs of length $m$ followed by $m$ unit jobs in $A$, and $m/16$ jobs of lengths $2j-1$ in $B$. Thus $Y_j=j^2$. The $m^2/16$ values $h=Y_j/X_i$ with $m<i\le2m$ are distinct since successive $Y$ ratios exceed the whole tail's $X$ ratio. Each gives a deterministic jump as before. We show each also gives an expected kink.

Put $L_{ak}=(X_aY_k-hU_a)/V_k$. At fixed $j$ the numerator increments have signs $Y_j-hX_a$. Exactly $i-1,i$ tie for first. With $\rho_a=2U_a/X_a^2-1$, $\tau_k=2V_k/Y_k^2-1=(4/k-1/k^3)/3$ and $z=hX_a/Y_k$,

$$
hL_{ak}=\frac{2z-(1+\rho_a)z^2}{1+\tau_k}.
$$

Here $\rho_a$ is the sum of squared job lengths divided by squared prefix mass. It is at least $1/m-2/m^2$ throughout, using $1/a$ before the tail and $m^3/(m^2+m)^2$ inside. Also $\rho_i\le1/m$ since no job exceeds $m$. Thus $hL_{ij}\ge(1-1/m)/(1+\tau_j)$, and $L_{ij}>1$ since $h\le1/256$.

For $k<j$ the quadratic gives $hL_{ak}\le1/((1+\rho_a)(1+\tau_k))$, strictly below the target. Indeed $-\tau'(x)\ge1/(3x^2)$ for $x\ge1$, so $(1+\tau_j)/(1+\tau_k)\le1-1/(6j^2)<1-3/m^2\le(1-1/m)(1+\rho_a)$.

For $k\ge j$ compare successive columns. The inequality $L_{ak}>L_{a,k+1}$ is equivalent to

$$
2hU_a/X_a < 2(Y_k-V_k/Y_{k+1}).
$$

The left side is at most $h(m^2+2m)\le Y_k(1+2/m)$. The right side divided by $Y_k$ is $2-(1+\tau_k)/(1+1/k)^2\ge1+1/(6k)>1+2/m$. The two winners therefore tie globally with distinct slopes. The checker verifies all 64 indicated breakpoints at $m=32$. To cover intermediate sizes, append identical unit jobs after both orders. Scheduling them last meets their bounds, and removing them can only help earlier jobs.

</details>
