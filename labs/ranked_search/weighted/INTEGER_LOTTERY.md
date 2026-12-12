# Exact lottery construction with integer event keys

The output is the same compact [weighted lottery](WEIGHTED.md). The changes concern construction cost. All reported means, mixture levels and factors are still exact `Fraction` values. The sampler, ticket decoding, support enumeration and search methods are unchanged.

## Use

From this directory, with Python 3.10+ and its standard library, try

```python
from fractions import Fraction
from integer_factor import protect_compact
from integer_lottery import solve_integer

p = [3, 1, 4, 2]
orders = [[0, 1, 2, 3], [3, 1, 2, 0]]
plan = protect_compact(p, orders, Fraction(11, 10))
print(plan.order, plan.deterministic)
print(plan.lottery.ratio, plan.lottery.expected)
print(solve_integer(p, [[1, 3, 0], [2, 0, 3]]).expected)
```

| Function | Exact comparison |
| --- | --- |
| `integer_lottery.solve_integer` | `weighted.solve`, including partial priorities |
| `integer_lottery.protect_jump_integer` | `guarded.protect`, including its jump witness and scan count |
| `integer_lottery.protect_integer` | `planners.protect_fast`, using its existing binary factor solver |
| `integer_factor.protect_compact` | `planners.protect_fast`, with integer optimization of the factor solver too |

The guarded functions use the [deterministic scan](ORDER_ONLY.md), require complete permutations and protect the first one. The jump and binary references can have different tight witnesses and pass counts. Each replacement preserves its own reference's metadata. `from_scaled` is a lower-level constructor expecting validated tuples and feasible integer completion limits with a positive common denominator.

## Clipping the targets

Let $p_i$ be the block costs, $W$ their sum and $L_i/q$ the permitted expected completions. For a protected favorite, $L_i/q$ is the smaller of the favorite and best-order limits. The doubled midpoint cap has numerator $c_i=2L_i-qp_i$. Sort stably by these integers. Start with remaining width $R=W$ and area $A=qW^2$. While $c_iR<A$, subtract $p_i c_i$ from $A$ and $p_i$ from $R$. Each removal strictly increases the remaining mean, so a run of equal caps cannot straddle the stopping point.

The remaining suffix has one doubled midpoint $A/(qR)$. With $g=\gcd(A,R)$ choose $Q=qR/g$. The earlier scaled heights are $c_iR/g$ and the common suffix height is $A/g$. All heights are integers in units of $1/Q$. Earlier expected completions are simply $L_i/q$. A clipped block's completion is $(A/g+Qp_i)/(2Q)$. This produces one fraction per final mean. No temporary arrays of rational caps or rationals for sorting are needed.

Coalesce equal adjacent heights immediately and assign their internal boundaries join time zero. Retain their original positions for the cut table. Let $X_j$ denote cumulative width and $S_j$ cumulative width times scaled height at each remaining boundary, with endpoints included. Thus $X_0=S_0=0$ and the final area is $QW^2$.

## An exact integer heap

Consider active adjacent groups separated by $j$ with outer boundaries $l,r$. Write $u=X_j-X_l$ and $v=X_r-X_j$. Their forecast join time $t$ from the [weighted construction](WEIGHTED.md) satisfies

$$
Qt=\frac{u(S_r-S_j)-v(S_j-S_l)}{uv(u+v)}.
$$

The initial two constant-height groups also permit the simpler scaled height difference divided by their total width. Write either expression as $N/D$. Its denominator is at most $W^3$, independently of $Q$. Two unequal such fractions differ by at least $1/W^6$ by cross multiplication. Set $k=6\,\mathrm{bitlength}(W)$. Then $2^k>W^6$, so sorting by $\lfloor 2^k N/D\rfloor$ preserves every strict comparison and every tie exactly. The implementation uses an integer shift and floor division. It creates an event fraction only when emitting a distinct level.

A forecast can change only when a neighbor merges. Suppose adjacent groups $A,B,C$ have widths $a,b,c$ and $A,B$ merge first. Taking the new weighted mean gives

$$
t_{A\cup B,C}=\frac{a\,t_{A,B}+(b+c)\,t_{B,C}}{a+b+c}.
$$

The new forecast lies between the event just processed and the old forecast for that boundary. The other side has the symmetric identity. By induction every updated forecast is at least the current time and at most its predecessor. Push an updated event if its time is below one. The first queued event popped for a live boundary therefore has its current exact time, even with duplicate or older entries in the heap. Retiring the boundary makes all later entries harmless. Equal times share one level. Forecasts at or above one need no queue entry because a later update can still enqueue them.

At time one every surviving boundary satisfies $S_j=QX_j^2$ by the residual argument in the original construction. The code checks this equality and assigns the final sentinel level. The queue receives at most one initial prediction per boundary and two updates per merger. The lottery takes $O(n\log n)$ arithmetic operations and $O(n)$ stored numbers. Wide integers, large input denominators and fraction reduction still cost real time. This bound counts arithmetic operations, with no constant-time assumption about arbitrary bit lengths in a timing claim.

### Independent geometric check

For any original uncompressed prefix define the moving point $(X_j,S_j/Q-tX_j^2)$. The slope between consecutive active points is the corresponding common residual. Active points form a convex chain. When two slopes tie, the point between them lies on the chord. Once removed it stays above that chord, since its vertical displacement from the chord increases at rate $(X_j-X_l)(X_r-X_j)>0$. Joining adjacent collinear segments also keeps all previously removed points above the joined chord.

Consequently an active point lies on or below every chord spanning it. At its deletion one spanning chord attains equality. The first possible deletion time for $j$ is exactly the minimum forecast from the displayed formula over **all** $l<j<r$. The check computes this cubic oracle with fractions on small inputs, independently of the integer heap, and reconstructs every expected completion from the emitted support.

## Faster protected factor search

The second file keeps the [binary breakpoint algorithm](FAST.md) and replaces comparison sorting and each feasibility test. Let $f_i,d_i$ be favorite and best completion times, $a/b\ge1$ the favorite cap, and $s/t$ a tested breakpoint among $f_i/d_i$. Distinct breakpoints differ by at least $1/\max_i(d_i)^2$. Sorting by $\lfloor 2^h f_i/d_i\rfloor$ with $h=2\,\mathrm{bitlength}(\max_i d_i)$ is therefore exact, including equality. Stable order and distinct breakpoint selection agree with the comparison sort.

Partition into favorite jobs $A$ with $tf_i<sd_i$ and best jobs $B$ otherwise. For a subset with total width $P$, write $G=(P^2+\sum p_i^2)/2$. The scaled violation tested is

$$
btG-at\sum_{i\in A\text{ selected}}p_i f_i
   -as\sum_{i\in B\text{ selected}}p_i d_i.
$$

It suffices to check unions of a prefix of $A$ in favorite order and a prefix of $B$ in best order. Indeed a subset maximizing a positive violation must be a prefix of the merged effective deadlines. Removing an included job shows its effective deadline is at most $P$. Adding an excluded job shows its deadline is at least $P+p_i$. Thus the two sides have strictly separated endpoints. Any tested union is a valid subset, and a favorite-only subset is already feasible.

For a fixed best prefix, adding the next favorite job $i$ changes the violation by $tp_i[b(P+p_i)-af_i]$. The bracket cannot increase along the favorite list. The next favorite deadline increases by at least the next job's width, and $a\ge b$. Include every nonnegative marginal gain. As the best prefix grows, previous gains can only improve, so the maximizing favorite prefix never retreats. One forward pass finds any positive violation. This gives the same feasibility answer at every breakpoint. The terminal witness scan and tie rules are unchanged.

## Verification and timing

```sh
python3 -B check_integer_lottery.py
python3 -B bench_integer_lottery.py --check
python3 -B bench_integer_lottery.py --json > local.json
python3 -B bench_integer_lottery.py --verify local.json
```

The standalone check covers 4,665 guarded games through three blocks, all favorite choices and competitor subsets in that enumeration, partial priorities, 120 larger randomized families, malformed API inputs and 273 independently constructed feasible sets of scaled limits. It includes extremely close but distinct events with identical binary64 rounding. Pass `--quick` to skip just the exhaustive enumeration.

The runner uses the public 338-file archive, a single ascending priority order, opposing priorities, a strict favorite cap, random unequal costs and a case with up to 180-bit costs. It checks every timed return against its full reference. The five complete planners include input validation through finished lottery construction. The separate lottery pair starts at common scaled limits. The separate solver pair starts at validated, ranked inputs. Neither isolated phase measures a complete plan.

A balanced block starts with two warm-up rounds. Each method then occupies each position twice and follows each distinct other method twice. Full planners use one block of ten measured rounds. Each pair of isolated methods uses three blocks totaling twelve measured rounds. The JSON stores every duration and order, doubled median nanoseconds, input and answer fingerprints, implementation digests and the machine labels. Verification repeats the exact computations without a timer and checks fingerprints, schedules, medians and speed ratios. These are constructor costs. No search workload or draw speedup follows automatically.
