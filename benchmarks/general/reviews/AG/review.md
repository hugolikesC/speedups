# Predicting a failed check in shift planning

**Verdict — a useful niche optimization.** The call-count guarantee held.
On a rotating roster the transition predictor saved 7,084 of 11,136 checks.
But a stream with 512 correct predictions in 512 attempts cut the call count
while increasing work from 5,053 to 133,565 signed terms. This is a limit of
the metric. The original analysis explicitly limits its guarantee to calls.

## Independent application and controls

A shift can be staffed if every team has a nonnegative sum of its signed
staff-hour adjustments. Each team has a fixed number of terms. A row is
a fresh complete shift. Only the Boolean result is observable. There are
64 teams in nondecreasing cost order. Each evaluation sums the entire team,
so counts of terms reflect the work inside the predicates. All methods
receive the same rows, with no advance knowledge of failures or phases.

Direct visits teams in order. **Pair** remembers the two most recent distinct
blockers, tries them in recency order, then scans the remaining teams in
order. A failure moves its team to the front. Pair learns online with two
indices and no table. **Original** uses the reviewed transition rule with a
three-check guard and budget 64. **Priced** changes only the credit rule.

Each cell gives **calls / terms**, including cold start. These are distinct
work counts, with no conversion to wall time.

| Family | Rows / true | Direct | Pair | Original | Priced |
|---|---:|---:|---:|---:|---:|
| Rota | 240 / 48 | 11,136 / 44,544 | 11,328 / 45,312 | 4,052 / 16,208 | 4,052 / 16,208 |
| Two alternating | 192 / 0 | 11,136 / 44,544 | 496 / 1,984 | 1,034 / 4,136 | 1,034 / 4,136 |
| All pass | 64 / 64 | 4,096 / 16,384 | 4,096 / 16,384 | 4,096 / 16,384 | 4,096 / 16,384 |
| Hidden, cost 3 | 515 / 0 | 2,240 / 2,246 | 578 / 1,608 | 2,240 / 3,270 | 2,240 / 2,248 |
| Hidden, cost 256 | 515 / 0 | 4,288 / 5,053 | 578 / 131,903 | 2,240 / 133,565 | 2,252 / 3,017 |
| Late only | 515 / 0 | 32,960 / 164,285 | 578 / 131,903 | 2,240 / 133,565 | 32,960 / 164,285 |
| Wrong prediction | 256 / 0 | 12,544 / 61,504 | 449 / 65,729 | 12,608 / 77,888 | 12,544 / 61,504 |

The first three families use four terms per team. The rota repeats blockers
53, 61, 49, a pass and blocker 1. Two alternating uses 53 and 61. The other
families have one term per team except team 63. Wrong prediction repeats
three rows failing only at 63 then one failing only at 3. It spends 64 extra
calls within budget, yet adds 16,384 terms.

## A failure invisible to the predictor

Use three training rows failing only at 63, whose cost is M. Then use m rows
failing at both 7 and 63. Every probe hits. The original sees exactly the
same answers at every tested index as on the late-only stream. Direct work
is `3(63+M) + 8m`, predicted work is `3(63+M) + (3+M)m`. Taking m = M
makes the ratio unbounded even as the predictor uses about half as many
calls. The table uses M = 256 and m = 512. The smaller variant uses M = 3
and blocker 3 in place of 7.

## A budget for both calls and terms

Assume known fixed positive integer weights w, measured here in terms. Keep
the transition rule. For guard length g below n let F be the sum of weights
at indices 0 through g. Credit starts at zero and is capped at H times F,
where H is the budget. For a proposed index p beyond g require at least
`H × w[p]` credit. Otherwise run in direct order. Rows ending in the guard
do no accounting.

* A rejecting probe can hide an earlier failure. Debit
  `H × max(0, w[p] − w[g])` and add nothing. Direct would at least have
  paid for the guard and index g.
* A passing probe followed by an earlier rejection adds exactly w[p] units.
  Debit `H × w[p]`. Other non-hit paths have zero excess. On all non-hit
  paths after the guard, replenish by the known direct **call count**, capped
  as above. Each direct call costs at least one term.

Let d and a denote direct and predicted calls, D and A their term counts,
and B the balance. With `L = max(0, a−d, A−D)`, the debit covers H times L
and the refill is at most d. Thus `H × L + B_after ≤ B_before + d`.
Summing from cold start bounds both kinds of positive excess by
`floor(sum(d)/H)`, even before savings. A promoted weight cannot exceed F,
so A ≤ 2D on each row. The original one-extra-call row bound still holds.

In the large hidden case the cap rules out 63. Three direct rows discover
and confirm 7, then 509 probes reach it. The small case exercises the debit
on a successful but expensive probe. The rule is conservative. On late-only
data it misses every opportunity to promote 63. Unknown or varying callback
costs invalidate the weighted proof. Do not substitute average timings.

## Setup, maintenance and break-even

All policies share row construction and the existing team widths. The large
hidden fixture creates 164,285 input terms. Direct has one scan per row.
Pair initializes two slots and reads both each row. On the alternating
stream it makes 384 slot writes, 381 priority tests already counted as calls,
and 116 membership tests in two fallback scans. Original initializes 65
slots, then on that stream uses 192 edge reads and context writes, five
edge writes, two credit updates and 197 scans.

Priced also reads the four initial weights for its cap. On the large hidden
stream it uses 515 edge reads and context writes, six edge writes, six
credit updates, 510 candidate weight lookups and 521 scans. Original uses
515 edge reads and context writes, three edge writes, one credit update and
518 scans. The driver prints all policy counters. Both predictors use O(n)
slots, and Priced borrows the widths. If widths require discovery, charge
that work separately. Learning, dispatch and weight checks are outside the
term bound. Relative to direct, the large hidden savings of 2,036 terms
and 2,036 call dispatches must cover all incremental costs. Known all-pass
traffic should bypass prediction. Pair can be preferable on short cycles.

## Replay

Run `python3 -B independent.py` with Python 3.10+. An optional argument names
the directory with the reviewed `experiment.py`. That mode additionally
matches the original method's exact probe sequence, Boolean and full learner
state after each row. Both modes verify ordered outputs, saved results after
teardown, no duplicate calls and the credit inequalities after every row.
An extra 18,204 rows concatenate all ordered pairs of failure sets at sizes
0 through 5 for each guard length 0 through n+1, with budget 3.

The controls draw on move-to-front search and short-circuit evaluation.
The extension uses conservative cost accounting with the existing transition
predictor. No novelty or runtime claim is made.
