# Reorder two likely vetoes with a bound on wasted checks

A filter often encounters several tests that reject the *same* records. Learn where
the current order still does expensive work. Limit the cost of guessing wrong
even when a successful early rejection conceals another, cheaper rejection.

## Contract and use

`select(rows, checks, weights=None, q=8)` returns a list of the original rows
that pass every check, in input order with duplicates. The direct version is
`direct(rows, checks)`. Both consume the iterable once. Checks are a fixed
tuple of pure, total Boolean functions. Every check must be valid on every
row, including rows earlier checks would have excluded. Only the final
conjunction is observable. Do not use for ordered error reporting, side
effects, or a check that depends on an earlier validation step.

    from experiment import select

    rules = (lambda x: x > 0, lambda x: x % 2 == 0, lambda x: x < 10)
    assert select([12, 4, 3, 4], rules) == [4, 4]

Use a fixed positive integer weight per check, supplied as a tuple. Unit
weights bound actual callback counts. Other weights bound the specified
sum, for example, the number of items consumed by fixed-size reductions.
The bound uses no independence assumption about the outcomes. It requires
an integer q ≥ 1. The demo uses q = 0 only to disable the guard.

## Scheduling and proof

1. Always run check 0 first. On a pass, consider up to two remembered indices
   in most recently installed order. Try a candidate only if q times the
   cumulative weight of probes on this row including that candidate fits the
   current credit. Stop on any rejection.
2. If no probe rejects, scan the rest in original order, skipping passed
   probes. On an uncovered rejection at index 2 or later, insert the index
   at the front if absent and retain just the previous front. No extra
   training calls, hit counters, row keys or future rows are needed. Fewer
   than three checks use the direct loop.
3. Update credit after each row. Starting from zero, set
   `c' = min(2q max(w), c + L - qE)` using the following observable quantities.

| Stop | Certified direct work L | Excess allowance E |
| --- | --- | --- |
| Check 0 rejects | w₀ | 0 |
| Probe rejects after total probe weight R | w₀ + w₁ | max(0, R − w₁) |
| Ordinary scan finishes | Exact direct work to first rejection or end | Weight of probes beyond that stop |

All rejections have a real witness. Every accepted row has passed every
check exactly once. A passed probe cannot conceal a direct rejection, so
the ordinary scan identifies the exact direct stop. When a probe rejects,
check 1 might also reject. Crediting all the skipped positions would be
unsound.

For actual work A and direct work D on each row, A ≤ L + E, L ≤ D, and
qE ≤ c. Thus credit stays nonnegative and
`qA ≤ (q + 1)D + c − c'`. Summing gives a bound on **every completed prefix**
of (1 + 1/q) times direct work. For any contiguous window the cap adds at
most 2 max(w) to that bound. Neither proof requires replaying any checks.

## Adversarial cases

**Redundant rankings.** Suppose two thirds of rows fail all but the last
of m tests, and the remaining third fail only the last. Sorting by true
individual failure frequency puts the last test last. With unit weights
the average cost is (m + 2)/3 versus 4/3 for first then last. Once the
algorithm observes a late failure and has sufficient credit it uses that
second order. A constant fraction of surviving rows reduces this advantage.

**Perfect predictions can waste unbounded work.** First let only the last
test of weight t reject. Then let both the second and last reject forever,
with the first two weights 1. Every promoted last test rejects. Eager
probing spends 1 + t instead of 2 per subsequent row. The guard charges
t − 1 on such hits. For q(t − 1) > 2, probes reduce credit and nonprobes
add 2 while credit is below qt. There is no further clipping. After T such
rows, q times cumulative excess is 2T plus a bounded credit difference.
The prefix factor 1 + 1/q is therefore asymptotically tight.

## Reproduction and work counts

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with Python 3.10+. Each demo compares the complete ordered survivor lists.
Entries below are actual calls / weighted work. Equal numbers are shown once.
Eager uses the same two slots without a budget. Guarded uses q = 8.

| Synthetic stream, 24 checks | Rows kept / input | Direct | Eager | Guarded |
| --- | ---: | ---: | ---: | ---: |
| Catalog facets with overlapping exclusions | 100 / 1000 | 10200 | 3622 | 3622 |
| Points alternating outside two polygon edges | 100 / 1000 | 23550 | 4692 | 8892 |
| Department quotas, fixed item counts per sum | 50 / 1000 | 22900 / 32400 | 3172 / 10325 | 15248 / 23883 |
| Quota failure shifts from last to second | 0 / 1000 | 4200 / 5200 | 2922 / 9925 | 3392 / 4474 |
| Second failure hidden behind every late hit | 0 / 1000 | 2022 / 2032 | 2022 / 9025 | 2022 / 2284 |
| Three rotating vetoes displace two slots | 0 / 999 | 3996 | 4992 | 4494 |
| All pass | 1000 / 1000 | 24000 | 24000 | 24000 |

Setup builds m prefix sums and scans m weights for the cap. Live state
besides input and output is O(m) for these sums and O(1) indices and
counters. Per row there is one credit update, at most two budget tests,
at most two passed indices recorded and revisited, and at most one
two-slot update. Ordinary tail scans check membership in at most two
indices at every position. Work is O(m + rows + calls) for bounded-size
weights. The demo prints guarded candidate visits, probes, rejecting probes,
tail positions, slot updates, total E and total L. For example, clipping
uses 1,548 visits, 1,299 probes, 698 hits, 6,745 tail positions and two
updates across 1,000 rows. Counters and differential checks are test aids.

The bound covers weighted callbacks only. Break-even requires saved call
and item costs to exceed setup, scheduling, and any locality penalty. For
clipping this gives 14,658 callback costs to spend across 1,000 rows. Cheap
arithmetic may exhaust that allowance. Use direct evaluation for known
all-pass streams, very short jobs, or trivial tests. The guard declines
unfunded probes automatically, yet rotation and hidden failures can still
lose work. No timings or universal speedup are implied.

Related ideas include database predicate ordering by selectivity and cost,
adaptive query processing, self-organizing lists, remembered failure
heuristics and amortized credit accounting. The specific combination here
charges even a successful shortcut for the worst compatible unseen stop.
No novelty claim is made.
