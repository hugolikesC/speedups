# When layout churn hides a reusable proof

A planner can alternate between two warehouses that use one component
layout. Both inventories stay fixed. Every proposed run fits. The reviewed
method remembers the last passing table for that layout and starts building
a proof only on a second use. Every row replaces the previous table before
its proof can be built. There is no failing position to learn either.

The same problem arises when many layouts share one table. The method
keeps up to 32 layout models. In a cyclic schedule of 33 groups, adding
a group to a full dictionary clears every model. No group returns before
its model disappears, even though the underlying table never changes.
This matters for a calendar shared by different departments or a fixture
shared by different product variants. The layout is useful for predicting
failure positions, but it is absent from the Boolean acceptance rule.

## Independent checks

Run `audit.py` with the original `trial.py` followed by `improved.py`.
The reference compares free stock with required stock, checks the length
of the intersection of half-open intervals and uses integer square roots
for integral center distances. Small dyadic examples exercise fractional
fallbacks separately. The audit checks exact Boolean tuples in order and
checks saved replies again after the other jobs.

It enumerates every ordered table of zero, one or two records from small
domains, including duplicates. There are 343 stock tables, 111 calendars
and 343 pin tables. Queries include zero usage, exact stock limits,
touching meetings and circles, and centers on both sides of a placement
boundary. Further streams replace one constraint in an otherwise identical
table, reverse the replacements, vary row lengths and shift rejection
positions. Large integers test boundaries beyond binary64 precision.

## A small alternative

Separate the proof cache from the layout predictors. The demonstration
keeps two strong table references and their successful queries. A passing
scan validates plain integer tuples while it visits the records. Only an
identical immutable table and a contained integer query can reuse a proof.
The comparison uses object identity, so an equal length or a repeated
layout never suffices. An uncovered query still runs an ordinary check.

* Any smaller nonnegative run fits if the larger run fit, since units
  per assembly are nonnegative.
* Every positive-length subinterval of a free meeting slot is free.
* A disk inside a cleared disk also clears every pin. Subtract the center
  displacement from the old lower bound on pin distance. Containment
  means the remaining distance covers the new radius plus the pin radius.
  Squaring the displacement check is safe after checking the radius order.

This needs an identity check against at most two entries per row and may
keep two large tables alive. The proof omits the tighter capacity, gap or
clearance calculations of the reviewed implementation. A useful hybrid
would retain those stronger proofs in a separate small cache on the first
miss of a containment check for a known table.

## Record visits on the constructed streams

Each stream has 132 distinct requests and 48 constraints per row. All
pass. Each request is contained in its predecessor except in the expanding
case, where the order reverses. The two-table case alternates snapshots
of different contents in one group. The group cycles share one snapshot.
The copied case constructs a new equal tuple per row.

| Pattern | Direct | Reviewed method | Two saved queries |
| --- | ---: | ---: | ---: |
| Two alternating snapshots | 6336 | 6336 | 96 |
| 32 groups in rotation | 6336 | 3072 | 48 |
| 33 groups in rotation | 6336 | 6336 | 48 |
| Equal copies | 6336 | 6336 | 6336 |
| Expanding stock or meetings | 6336 | 96 | 6336 |
| Expanding fixtures | 6336 | 144 | 6336 |

The direct counts follow from acceptance. The audit counts visits in its
alternative. The reviewed counts follow from the source and the constructed
identity sequence, without replacing tuples with instrumentation. Each
retained group needs two scans before coverage. With 32 groups this is
64 scans. With alternating snapshots, copied inputs or 33 groups, all
132 rows require scans. In the expanding fixture stream the second scan
certifies center x = 130 with clearance 265. A later center t has radius
150 − t. The condition 130 − t <= 265 − (150 − t) first fails at t = 7,
so the third scan covers the remainder.

For R contained queries on two alternating tables of N records, this
changes RN record visits to 2N for R at least two, plus O(R) cache and
output work. Expanding requests show the reverse risk of narrow proofs.
Counts exclude predicate arithmetic, type checks, cache maintenance and
output construction. They imply no measured speed advantage.
