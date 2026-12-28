# Reusing decisions when a setting reverses direction

Bind `apply = make(solve)` once for a stream. Each call `apply(x)` returns
the complete result of `solve(x)`. Settings are plain integers from zero
through 2^63 minus one. The solver must be pure, with fixed data and
immutable replies. It may only use the setting in the six ordinary
comparisons with plain integers, in either operand order. Cutoffs may
depend on previous outcomes. Arithmetic on the setting, using it as a
flag, retaining it or returning it violates the contract.

## Learning an interval

On a learning miss the solver receives a comparison object. For each
strict less-than test against k, success restricts the exclusive upper
bound to k and failure raises the inclusive lower bound to k. Less than
or equal uses k + 1. The other inequalities impose the complementary
restrictions. Reflected comparisons use the corresponding reversed
operator. Equality at k reduces the interval to that point. Inequality
excludes k by keeping the component containing the observed input.
For example, a failed equality with 7 at input 9 leaves a lower bound
of 8 even though values below 7 might also work.

The interval contains the observed input. Any other input in it produces
the same first outcome. Inductively the solver then chooses the same next
test and reproduces every decision, hence the same result. If the solver
makes no comparisons, the full domain is valid. Different traces disagree at a
first test, so their intervals are disjoint. Two connected components
of the same trace are also disjoint. This permits predecessor search
on sorted lower bounds. Exact point records from direct calls can coexist
with an interval learned later, since both answers are valid at the point.

## Online policy

Try the current interval first. On departure, check exact points and then
the interval index. Only movement between records contributes to the
direction estimate. After six misses without a hit at a different setting
from the one that produced the record, use direct calls on eleven of
each twelve further misses. These produce exact point records. A reversal
after at least three consecutive departures in one direction allows at
least two learning misses again. A hit that demonstrates reuse at a new
setting restores the full learning budget. Previously learned intervals
remain available even during direct evaluation.

The cache starts empty. The first hit promotes a trial entry. Up to 96
protected entries are kept in recency order. Overflow demotes the least
recent one. At the combined limit of 128 answers the oldest trial leaves
first. A long sequence of one-off misses cannot flush protected entries.
All keys are integers. No reply is compared, hashed or tested for truth.

A current-interval hit needs constant work. With B intervals a predecessor
lookup needs O(log(B + 1)) comparisons. Insertion or eviction may shift
O(B) references. Each learning miss pays for Python method dispatch and
bound checks on every comparison. A miss invokes the solver once. Dropping
the callable releases its local indexes and references to answers. Answer
sizes, solver workspace and caller retention are separate costs.

## Checks and limits

Run `python3 -B check.py`. On the priority manifest sweep the policy
evaluated the solver 7 times for 1,000 distinct settings, against 1,000
direct calls. The tier turnaround used 12 evaluations for 85 distinct
settings. A cycle of 129 singleton settings required all 516 evaluations
in four passes. The checks also cover both operand orders, huge cutoffs,
nested decisions, false and opaque replies, cache turnover, independent
instances and saved results.

These counts describe the examples only. Cheap comparisons, narrow
intervals and frequent changes of direction can make the bookkeeping
costly. A skipped probe may miss the start of a useful interval. A
reversal inside the current interval is invisible to the direction rule.
