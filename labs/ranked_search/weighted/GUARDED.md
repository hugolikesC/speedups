# Give a search order a fallback guarantee

Suppose we know an order that usually works well and several alternatives that might find the answer much sooner. We want to limit the extra work relative to our favorite on **every input**, then obtain the best possible protection relative to whichever alternative happens to win. This is possible for the [known-cost model](WEIGHTED.md). Planning time, random draws, file opening and variable per-byte costs are outside that model.

For changing costs use the fixed-order solvers for [independent intervals](uncertain/README.md) or [shared scenarios](scenarios/README.md). The [archive replay](../../../benchmarks/weighted-search/uncertain/README.md) compares their guarantees.

The [implementation](guarded.py) accepts positive integer costs, complete permutations and a cap of at least one given as an integer or a fraction. The first permutation is the favorite. The returned order satisfies both limits deterministically. The lottery satisfies both in expectation, for an input fixed before the draw. A single random draw can exceed the cap.

~~~python
from fractions import Fraction
from guarded import protect

plan = protect([2, 1, 1], [[0, 1, 2], [1, 2, 0]], Fraction(5, 4))
assert plan.deterministic == 3
assert plan.lottery.ratio == 2
assert plan.lottery.expected == (Fraction(5, 2), 2, 4)
~~~

In the example, equally mixing ABC and BAC is optimal. Mixing only the two supplied orders would permit BCA at most one quarter of the time and give a worst expected factor of at least 5/2. Mixing the favorite with the unrestricted optimum also loses. The [small independent oracle](guard_test/ORACLE.md) details these examples.

## The target

Let $p_i$ be the cost of block $i$, $f_i$ its cumulative completion cost in the favorite order and $d_i$ its smallest cumulative completion cost in any given order. For a chosen cap $\alpha\ge1$, minimize $\beta$ subject to completion limits

$$
L_i=\min(\alpha f_i,\beta d_i).
$$

Bounding every singleton suffices for every nonempty hit set. Use the hit with smallest $f_i$ for the favorite bound and the one with smallest $d_i$ for the other. They need not be the same block. A miss always costs $W=\sum_i p_i$. In the randomized case the limits apply to expected completions.

## A single deterministic order

Let $A_i$ be the first $i$ blocks of the favorite, with last completion $a_i$. Write $A_0=\varnothing$ and $a_0=0$. Let $B_j$ be the first $j$ blocks sorted by $d$, with last deadline $b_j$. Write $w(S)=\sum_{i\in S}p_i$.

Every block in $A_i\cup B_j$ must finish by $\max(\alpha a_i,\beta b_j)$. These inequalities are sufficient too. At each deadline $t$, the jobs due by $t$ are exactly one such union. Ordering by the combined deadlines $L_i$ completes them all in time. Empty $B_j$ never imposes a restriction. Consequently

$$
\beta_{\rm det}=\max_{i\ge0,j\ge1:\ w(A_i\cup B_j)>\alpha a_i}
  \frac{w(A_i\cup B_j)}{b_j}.
$$

For a fixed $j$, the difference on the left of the strict test minus its right side cannot increase with $i$. The next block adds at most its cost to the union and at least its cost to the right side. Thus the last passing $i$ gives the largest numerator. That index can only advance as $j$ increases. Mark every block that enters either prefix and count its cost just once. This takes a linear scan after sorting. Equality is deliberately excluded from the strict test.

## An optimal lottery

Put $g(S)=(w(S)^2+\sum_{i\in S}p_i^2)/2$. The [weighted construction](WEIGHTED.md) needs exactly the inequalities $\sum_{i\in S}p_i L_i\ge g(S)$ for every subset. Necessity follows by counting pairs in the completion sum. Sufficiency follows by clipping the doubled midpoint caps $2L_i-p_i$ and merging adjacent groups as in the construction there.

To find the optimum without enumerating subsets, test a provisional factor $x$, beginning at one. Write $F(S)=\sum_{i\in S}p_i f_i$ and $D(S)=\sum_{i\in S}p_i d_i$. The largest shortfall, including the empty set, is

$$
V(x)=\max_{T\subseteq S}
 \{g(S)-\alpha F(S\setminus T)-xD(T)\}.
$$

For a fixed $S$, each block uses its smaller limit. A maximizing $S$ of weight $w$ includes exactly the blocks with $L_i\le w$. Removing an included block forces $L_i\le w$, and adding an excluded block forces $L_i\ge w+p_i$. Hence a single scan of the combined deadlines finds the maximum. Merge the already sorted favorite and best lists and skip the second appearance of each block.

A zero shortfall certifies feasibility. If positive, the maximizing expression has $D(T)>0$ because the favorite alone satisfies the favorite cap. Jump directly to its zero,

$$
x' = x+V(x)/D(T).
$$

No smaller value can satisfy that constraint. This is a fractional optimization step of the [Newton–Dinkelbach method](https://arxiv.org/abs/2004.08634). The implementation compares integer products and only constructs a fraction at each new factor.

### Number of passes

For consecutive positive shortfalls $V,V'$ let $s,s'$ be the corresponding $D(T)$ values. The new maximizing line had value at most $V$ at the previous point, so

$$
0<V'\le V-s'(x'-x)=V(1-s'/s).
$$

In particular the slopes decrease in magnitude. Each step at least halves either the magnitude or the shortfall. A positive magnitude is an integer at most $W^2$. If $\alpha=a/b$ in lowest terms, every new $x$ has denominator at most $bW^2$. A positive shortfall is at least $1/(b^2W^2)$ and at most $W^2$. The number of scans is therefore $O(1+\log(bW))$. Each scan takes linear arithmetic work, plus the one-time sorting and lottery construction in $O(n\log n)$ operations. Reading the supplied orders costs $O(kn)$ for $k$ orders. Working storage is linear in $n$. The bit cost of arithmetic depends on the sizes of the integers.

### A second bound independent of integer size

In fact there are at most $n$ positive scans and one final zero scan. Write $h_x(S)=g(S)-\sum_{i\in S}p_i L_i(x)$. Suppose $A$ and $B$ are maximizing sets at successive positive scans $x<x'$. Direct expansion gives

$$
\begin{aligned}
&h_x(A\cup B)+h_{x'}(A\cap B)-h_x(A)-h_{x'}(B) \\
&=w(A\setminus B)w(B\setminus A)+
\sum_{i\in B\setminus A}p_i(L_i(x')-L_i(x))\ge0 .
\end{aligned}
$$

Maximality forces equality, so $A\cap B$ also maximizes the later shortfall. Every maximizer is a deadline prefix. The code keeps the shortest maximizing prefix, hence $B\subseteq A$. Within that prefix the best-order side uses only strict inequalities $xd_i<\alpha f_i$, breaking ties for the favorite. Its membership can only shrink. Since the positive slope magnitude strictly decreases, at least one member leaves it at each positive transition. The combined bound is $O(1+\min(n,\log(bW)))$ scans.

### Removing cap precision from the scan count

Even a rational cap with a very long denominator needs only $O(1+\log W)$ scans. At scan $j$, denote the maximizing expression by $g_j-\alpha F_j-x_jD_j$. At the first scan, $x_0=1$. Thereafter $x_j=(g_{j-1}-\alpha F_{j-1})/D_{j-1}$. Consequently each positive shortfall can be written

$$
q_j V_j=A_j-\alpha B_j
$$

with integers $1\le q_j\le W^2$ and $|A_j|,|B_j|\le W^4$. Use one as the first denominator and the preceding slope magnitude thereafter. The coefficients are differences of products of nonnegative integers at most $W^2$.

There can be only $O(1+\log W)$ halvings before crossing below $1/(2W^6)$. For any two positive shortfalls below this threshold,

$$
|A_j B_k-A_k B_j|=|q_j V_j B_k-q_k V_k B_j|<1 .
$$

The integer on the left is zero. Neither $B$ can vanish, since then a strictly positive integer would be less than one. Thus any ratio of two such shortfalls is at most $W^6$ by proportionality of their coefficient pairs and the bounds on $q$. This permits only $O(1+\log W)$ further halvings. Combining the bounds gives $O(1+\min(n,\log W))$ scans. A long cap still affects the cost of each integer operation.

## Verification

Run these commands from this directory with Python 3.10 or later.

~~~sh
python3 -B check_guarded.py
python3 -B guard_test/check.py
~~~

The first test checks small instances against factorial enumeration for the deterministic optimum and all disjoint subset assignments for the expected optimum. It also checks every probability, realized mean and cap on larger instances. The second uses independent small linear systems and includes cases just below and at a change in the optimal deterministic order. The [file example](../../../benchmarks/weighted-search/GUARDED.md) repeats the comparison with two choices of favorite.

The [sharp scan example](SCANS.md) constructs inputs requiring exactly one more scan than the number of blocks, including the last feasibility check.

For a logarithmic bound on the number of scans, use
`from planners import protect_fast` and pass it the same arguments.
The [second solver](FAST.md) sorts the breakpoints and recovers the exact
optimum between them. Use [check_planners.py](check_planners.py) to compare
the returned orders and lottery distributions, including empty inputs.

## How much planning costs

The [timing protocol](ORDER_ONLY.md) compares complete planner calls on the
338-file archive and separately times finding the best expected factor on
eight inputs. The [deterministic planner](order_only.py) skips the lottery when
only an order is required. It also supports preparing an order family once
and reusing it for several caps.

| CPython | Full plan | Full plan with binary search | Only deterministic helpers | Deterministic plan | Archive solver ratio | 512-job stress solver ratio |
|---|---:|---:|---:|---:|---:|---:|
| [3.15](PLAN-315.md) · [raw](plan-315.json) | 12.485 ms | 11.467 ms | 0.387 ms | 0.312 ms | 1.92× | 60.45× |
| [3.10](PLAN-310.md) · [raw](plan-310.json) | 14.215 ms | 13.277 ms | 0.556 ms | 0.477 ms | 1.98× | 61.98× |
| [3.13](PLAN-313.md) · [raw](plan-313.json) | 12.011 ms | 11.110 ms | 0.474 ms | 0.407 ms | 1.94× | 61.22× |

The solver ratios divide jump time by binary time on preprocessed inputs.
Both solvers produce the same exact optimum. On the archive, both take nine
scans. Much of the full call still goes to building the distribution. Dropping
that part makes sense only if the caller wants a deterministic order. Compare
the deterministic helpers with the deterministic plan to see the gain left
after both skip the lottery. None of these ratios measures the speed of a
file search. The 512-job family uses exponentially increasing integer costs.

Run `python3 -B check_planning_times.py` in this directory to check all three
tables, source hashes, orders, witnesses and timing schedules offline.

## Changing the cap or protecting several orders

An [independent derivation](frontier/README.md) verifies the full tradeoff
as the cap varies. Even two supplied orders can create a quadratic number
of distinct pieces. Mixing the two endpoint plans can cost arbitrarily
more work than optimizing at the requested cap.

For [simultaneous limits](multicap/README.md), the solver accepts caps
on several orders and optional absolute per-job limits. It returns
separate optima or verifiable infeasibility witnesses for the fixed and
expected problems. The [proof](multicap/BOUNDS.md) explains the reverse
scan for the fixed order and the upper envelope for expected work.
The [file example](../../../benchmarks/weighted-search/multiple/README.md)
shows how to calculate the minimum allowance for two competing priorities.

## Exact integer implementation

[The integer implementation](INTEGER_LOTTERY.md) preserves the full output
while reducing repeated fraction work. Run `from integer_factor import protect_compact`
from this directory and pass the same arguments as to `protect_fast`.
The [summary](../../../reports/planning.md) distinguishes complete setup
from finding only an order or an expected factor.

| Archive on CPython | Original | Binary | Compact | Original / compact |
|---|---:|---:|---:|---:|
| [3.15](INTEGER-315.md) · [raw](integer-315.json) | 12.421 ms | 11.393 ms | 1.620 ms | 7.67× |
| [3.10](INTEGER-310.md) · [raw](integer-310.json) | 14.230 ms | 13.432 ms | 1.830 ms | 7.77× |
| [3.13](INTEGER-313.md) · [raw](integer-313.json) | 11.981 ms | 11.051 ms | 1.703 ms | 7.04× |

These medians come from a separate paired comparison that includes three
integer variants. The individual tables cover six inputs and also time the
isolated steps. Ticket drawing, searching and file reads are outside the
timed call.
