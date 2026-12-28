# Testing both ends of a failing row

A recurring layout can prioritize independent Boolean checks. It cannot preserve the first reason for a rejection or observable callback order.

The competitor scans without an index counter. At a failure, the tuple iterator's remaining length suggests offsets from both ends. Try both until a later rejection separates them, then retire the unused offset. Even an inaccurate hint is safe because every probe must reject the current query on current data. The predictor retains up to eight pairs per exact group and clears at 32 groups. It starts with 16 credits, loses one per unsuccessful row and recovers one per hit up to 16. At zero it stops probing. Fixture checks also reject disjoint horizontal projections before evaluating squared distances.

## Constraint visits across two seeds

Each row below covers 288 queries. Counts include speculative probes and retests.

| Job | Ordered | Last failure | Submitted | Competitor |
|---|---:|---:|---:|---:|
| Assembly stock | 9,653 | 7,666 | 3,807 | 3,639 |
| Meetings | 12,915 | 11,248 | 4,681 | 4,698 |
| Fixtures | 13,197 | 10,146 | 1,931 | 1,958 |
| Scattered shortages | 22,794 | 22,851 | 22,837 | 22,800 |

The two-ended policy saved visits on assembly stock and added visits on meetings and fixtures. The fixture projection test left only 452 of 1,958 visits requiring squared distances. It adds work when horizontal projections usually overlap. Counts exclude cache maintenance, arithmetic and interpreter overhead. No timing conclusion follows.

**Acceptance is the main limit.** If entries vary independently and lack an index, any unchecked entry could itself reject. An accepted row therefore needs a complete scan. Ordered scanning used the fewest visits for scattered shortages. A long quiet prefix can also exhaust prediction before useful locality starts.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to compare full typed answers against an independent oracle and replay with visit counters.
