# Reusing exact answers across a range of parameter values

A search from vertex 0 follows directed edges costing at most a chosen limit. At limits 64 and 95, it returns the same 32 vertices in increasing order. What happens at 75, when a shortcut from vertex 1 to vertex 10 opens?

Raising the limit can only add reachable vertices. Every intermediate set contains the first set and fits inside the last. Equal counts at the two endpoints force every set in between to be identical. The cached tuple is valid at 75 even if the search would visit vertices in a different order. Returning discovery order would break this argument.

## The contract for reuse

Fix every input except one integer parameter. Give the fixed inputs a key that covers the data version, algorithm settings and tie rules. The computation must be deterministic and free of observable side effects. Callers must accept a shared immutable result with the same values in the same order. A data change requires a new key or eviction of the old entries.

The application supplies a cheap integer tag such as the vertex count. Whenever two results under the same key have equal tags, the full answer must be constant throughout the closed interval between their parameters. This implication needs a proof. Even matching full answers can mislead. Both 0 and 2 are even, yet 1 is odd.

A packing solver maximizes utility under a weight budget, prefers lighter selections on ties and uses a fixed final tie rule. Equal optimal utilities at two budgets certify the selected items as well. Every newly feasible selection exceeds the smaller budget, so it loses a utility tie to the original winner.

## Learning and maintenance

The cache starts empty. The first ordinary solve covers one point. A second observation with the same key and tag can extend coverage to a whole interval. No speculative calls are needed. One slot protects the last successful interval. A hit on the candidate in the second slot swaps the two. A miss can widen either interval or replace the candidate.

After four consecutive misses, the original policy pauses learning and candidate checks for 28 requests. It still checks the protected interval. A hit resumes learning immediately. A miss needs one solve, at most one tag calculation and up to two checks for matching tags. The cache retains two answers plus fixed metadata. Releasing a large answer can add work. The paragraph layout tag sums the words remaining after each line. Beyond 16 lines the cache allows only exact point reuse.

## What the checks show

In `experiment.py`, the graph, paragraph layout and packing tests each queried 32 distinct values with the endpoints first. Direct evaluation and exact dictionary memoization each needed 32 solver calls per test. Interval reuse needed two. Each test also incurred 32 policy checks, 31 interval tests, two tag calculations, four slot inspections for matching tags and three record changes.

Order matters. On a stream of 222 requests switching among datasets, the policy made 111 solver calls per application. Continuous learning made 82. An unrestricted exact dictionary made 78 and stored 78 entries. Another test repeated a group of four unrelated misses and 28 identical requests three times. All 28 fell within each pause. The policy matched direct evaluation at 96 calls. Continuous learning made 13. The cost of missed reuse can grow without bound.

## Deriving bounds from one answer

In `trial.py`, each program derives an interval from one solve. Paragraph reflow uses the widths needed to keep each line intact and to admit its next token. A delivery route survives tighter road limits down to its highest edge fee. Sensor compression uses the largest discarded change and the smallest retained change to preserve the same sample indices. Scattered revision counts test the adverse case where a binary search is already cheap. In each application, avoided computation must justify the cost of finding and maintaining the intervals.
