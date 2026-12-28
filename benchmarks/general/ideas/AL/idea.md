# Stable minimum with a budget for failed bounds

Use this when a client needs only the best choice and its score. Call
`pick = Minimum()` once, then `pick(n, score, lower)` per request. For
indices 0 through n−1, both callbacks must be pure, total and stable during
the request, with integer `lower(i) <= score(i)`. Requests are sequential.
The result is the least pair `(score(i), i)`, or `None` for n = 0. Candidate
sets, costs and order may change arbitrarily. This contract excludes visible
callback effects, requests for every score and approximate bounds that can
overestimate.

## Decision and proof

Rescore the last winning index first if valid, otherwise index zero. Visit
the remaining indices in two contiguous spans. A probe can omit a score
only when `(lower(i), i) >= best`. The true pair is then also at least
`best`. An earlier index with an equal lower score still gets evaluated.
Induction over visited indices gives the same first minimum as a complete
scan. No answer or bound is carried across requests. A stale hint can cost
opportunities to prune, but the hinted score itself is one of the original
n evaluations.

A signed balance starts at 8. A successful exclusion adds one up to 8.
An inconclusive probe spends one, or sets a zero balance to −15. While
negative, advance toward zero by one per eligible index and run the direct
scan on these spans. This debt crosses request boundaries. Regardless of
history, a run of consistently conclusive bounds loses at most its first
15 eligible opportunities before probing continuously.

## Loss bound and costs

In any contiguous interval, let E count eligible candidates (all except
the freshly scored seeds), P probes and S scores skipped. Define the
potential f(b) as b below zero and 15b otherwise. Each candidate satisfies
`16·probe − 30·skip <= 1 + f(before) − f(after)`.

* A failed probe drops potential by 15, including the transition from zero.
* A successful probe raises it by at most 15.
* A direct cooldown step raises it by one.

Summing and using the potential range [−15, 120] gives
**16P ≤ E + 30S + 135**. For 372 consecutive opportunities with zero
exclusions this allows at most 31 probes, even after a favorable phase.

For Q nonempty requests with T total candidates, the direct method uses T
scores and E = T − Q pair comparisons. The bounded method uses T − S
scores, P lower calls and E − S + P pair comparisons. It does Q hint
lookups and writes, two spans per request, and P balance updates plus one
per cooldown run. At most two runs can start at span boundaries per request.
Other starts follow a zero-balance failure, separated from the next such
failure by at least 16 eligible positions. Thus runs D ≤ 2Q + ceil(E/16).
There is constant extra state, no preprocessing or index maintenance, and
linear control work. Input construction and demonstration counters are
separate from selection.

For a cost model with order-independent scoring, let b cover one probe
including control and comparison, h extra per request, d extra per cooldown
run. Break even when the saved scores and comparisons pay for
`bP + hQ + dD`. If each avoided evaluation saves at least 30b/16, excess
work over direct is at most `b(E+135)/16 + hQ + dD`. These constants
require application-specific costs. Counts alone give no elapsed-time
guarantee or bound relative to an ideal pruning order.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` with CPython 3.10+.
The demonstration compares complete ordered answer lists against direct.
Ordered probes every candidate after index zero. Hinted starts from the
previous winner and probes every remaining candidate. Bounded also meters
probes. Each application has three phases of 12 requests with 32 choices
each. Two phases reuse an inventory with varying queries, favoring indices
29 then 27. Between them every request gets unrelated data with deliberately
weak bounds. Selectors receive no phase information.

| Application | Exact scores, direct / ordered / hinted / bounded | Bounded probes / eligible | Cooldown runs | Inner steps, direct / bounded |
|---|---:|---:|---:|---:|
| Patch matching | 1152 / 1080 / 471 / 491 | 711 / 1116 | 47 | 36864 / 15712 |
| Label correction | 1152 / 1104 / 686 / 732 | 666 / 1116 | 57 | 195468 / 124540 |
| Pipeline selection | 1152 / 851 / 675 / 698 | 726 / 1116 | 47 | 36864 / 22336 |

* Patch matching sums 32 squared pixel differences. One term bounds the
  sum. In the unrelated phase all first pixels coincide.
* Label correction computes unit edit distance. Length difference is a
  lower bound since only insertion and deletion change length. Steps count
  dynamic programming cells including the boundaries. Unrelated labels all
  have the query length.
* Pipeline selection minimizes final completion time across 32 successive
  stages. Each stage waits for release then adds a positive duration, so
  initial ready time is a lower bound. Unrelated ready times all fall below
  the minimum possible duration sum.

In every unrelated phase all 384 scores were needed by the tested policies.
Bounded added 31 probes against 372 for hinted. Over the full patch stream,
metering saved 405 probes relative to hinted but required 20 more scores.
Cheap enough probes therefore favor the unmetered policy. A periodic
adversary can do worse. After credit depletion, make only every sixteenth
bound inconclusive, exactly at probe positions. The check exhibits 97 full
scores and six probes even though 90 other candidates were excludable.

This uses familiar branch-and-bound, previous-best move ordering,
credit-based admission and amortized potential analysis. The comparison
covers direct and two simple screening policies. Specialized indexes,
early termination inside scoring and banded edit distance could change the
tradeoff. No novelty or universal speedup is claimed.
