# Does the compiled cache still help against a larger ordinary cache?

The [initial experiment](../PLAN.md) compared two new implementations
with an ordinary LRU at the same list boundaries. The second implementation
[chain](../chain/README.md) had the better total on all three interpreters
and both capacities in the application suite. This follow-up chooses chain
once. It uses fresh applications, a more generous LRU and a plain loop.

## What counts as the main result

Fix the implementation of chain and the [timing driver](../runner.py)
at [this revision](https://github.com/hugolikesC/speedups/commit/a82db9c77c26126801e6f6b096665990750008e8).
Do not retune or replace the candidate. Use 16 persistent entries, CPython
3.15.3, seeds 325741 and 918353, and twelve new application pairs (C to N).
Use the ratio of the sum of warm-process, cold-cache stream medians of
the larger built-in LRU to the sum for chain. Above one favors chain.
Report wins, losses and geometric means as well. The observations are
related, and this internal test does not estimate performance on all
software.

For each stream let P be the maximum, across its lists, of the number of
distinct IDs in the union of the incoming cache keys and current list.
The larger LRU gets P permanent entries from the start, for free, even
though finding that value can require advance knowledge. This gives it
the same maximum number of reusable answers as chain can have at the
busiest point. It can retain those answers between lists. The comparison
therefore favors the larger cache on retention. It does not equate memory
in bytes, lifetimes, metadata or allocations.

## Other questions

- How do the two compare with direct evaluation and an ordinary LRU
  at the same persistent limit of K? How do they compare with the best
  of those three controls for each observation, chosen with hindsight?
- What happens if we allow an unbounded built-in cache? Record the
  number of distinct IDs. This control can save results across the entire
  stream and is outside both budgets.
- Repeat the comparisons at K = 64 and on CPython 3.10 and 3.13. A
  separate replay on the old applications is descriptive.
- Report individual times, work, group medians and losses. Separate
  direct measurements of memory and extreme cases from the primary set.

## Procedure

Each contributor prepares a pair with a stable, deterministic mapping
from plain string IDs to reusable answers and lists in request order.
Ask for contrasting access patterns within each application area.
Keep the application writers separate from the choice of algorithm.
No timing during construction. Record any missing or disqualified pair
and give the reason. Never drop a slow result.

Publish the workloads, digests, method list and runner before timing.
Use the same process and interpreter for each series. Start before cache
construction and stop after all ordered outputs have been collected.
Exclude loading, compilation, generating requests and checking answers.
Use two warmups and two measured rounds per method in the roster for
each observation, with positions and immediate neighbors balanced.
Include every timing, count calls in a separate pass and check every
output. Use PYTHONHASHSEED=280173 for all measurements. No live network,
user data or model responses enter the comparison.
