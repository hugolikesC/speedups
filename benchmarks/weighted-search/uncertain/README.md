# Can a search keep its guarantee if the costs change?

A search tests whole files and stops at the first match. The [earlier
study](../README.md) used byte counts as exact work. This follow-up asks
what survives when each file can cost more. We keep the 338 published
sizes, eight fixed orders and 32 descriptive queries. The added costs
are hypothetical. They are not estimates of disk or CPU times.

[Read the results](RESULTS.md) · [Short report](../../../reports/uncertainty.md) · [Replay and audit](archive.py)

## Two interpretations of the same endpoints

Let p be the vector of original file sizes. We test high endpoints p, 2p,
p + 256, p + 4096 and p + 32768. For each row, costs are positive and
apply identically to a candidate search and all rivals. The original
priority orders stay fixed even if actual costs change.

- [Independent intervals](../../../labs/ranked_search/weighted/uncertain/README.md)
  allow any coordinate to be expensive while the others remain cheap.
- [Shared scenarios](../../../labs/ranked_search/weighted/scenarios/README.md)
  allow one interpolation parameter between the two complete vectors.
  This covers a common multiplier or a common charge per file. At any
  fixed match set the cost ratio is a ratio of positive affine functions,
  so an endpoint is always a maximizer.

Each problem asks for one fixed order that minimizes the worst ratio to
the cheapest of eight supplied orders for a query. We solve it without a
separate cap and with factors 11/10 and 2 against path order. Following
path order is always feasible. The comparison also evaluates the order
the [original planner](../../../labs/ranked_search/weighted/order_only.py)
chose for exact byte sizes at the same cap. Distinct orders can share the
same optimum and behave differently on the recorded queries.

## Checks independent of the planners

A worst ratio can be realized by a single matching file. For any query
take the first match in a rival. If it were the only match the rival would
pay the same amount, and the candidate could only pay more. Empty queries
cost the same for all orders.

For each candidate the audit constructs literal prefix sets and computes
the exact factors against all eight rivals. In the independent model,
for any factor at least one it suffices to set the rival's entire prefix
low and everything else high. Moving a shared prefix file down reduces
both costs equally, preserving any violation. Each of these vectors is
a realizable input. The solver uses a different
[deadline computation](../../../labs/ranked_search/weighted/uncertain/BOUNDS.md).

A lower bound comes from a nonempty critical subset returned by the solver.
In any permutation one member must be last among that subset. Its completion
must include all the work in the subset. The audit tries every such member,
discards those that already violate a required cap and takes the lowest
remaining worst ratio. Equality with the candidate's verified factor
certifies optimality. The shared version tests both endpoints for every
member. All checks before formatting use exact integer or rational arithmetic.

For independent intervals [p, mp], m at least one, any fixed order's
worst factor changes from r to 1 + m(r − 1). This follows by substituting
the uniform high vector in the deadline test. A required cap c therefore
becomes 1 + (c − 1)/m in the nominal problem. Under a common multiplier
every cost ratio stays the same. The audit checks both identities.

## Reproduction

Run from the root with Python 3.10 or later. No live file system search,
network or Git history is needed.

~~~sh
python3 -B benchmarks/weighted-search/uncertain/archive.py
python3 -B labs/ranked_search/weighted/uncertain/check.py
python3 -B labs/ranked_search/weighted/scenarios/check.py
~~~

The results concern additive work and deterministic orders. Setup, early
termination inside files, varying read speeds within a file, changing
rival rankings and time to compute the plan are outside this model.
