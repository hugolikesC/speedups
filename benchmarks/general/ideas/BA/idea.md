# Reusing a failed check across many consumers

## Contract

A fixed plan has R rules. Each is an ordered tuple of distinct check IDs
from a small dense universe 0 through P−1. IDs mean the same thing in
every rule, including the arguments of the check. Call `start(check)` for
each new immutable input. Until the next start, `check(p)` is a pure,
total, deterministic Boolean function of p and this input. Checks can run
in any order. Their **outcomes can be arbitrarily correlated**.

`ask(ids)` returns one Boolean per requested rule in the original order.
Each is the conjunction of its checks. Duplicate requests repeat the
answer. Empty rules pass. Requests can arrive online at different sizes.
Execution is sequential. Neither callback order nor first-failure identity
is observable under this contract. Side effects, exceptions and checks
that depend on earlier work invalidate the shortcut.

```python
from experiment import Shared

plan = Shared(((0, 2), (1, 2), (), (0,)))
plan.start(lambda p: p != 2)
assert plan.ask((0,)) == (False,)
assert plan.ask((1, 2, 3, 0)) == (False, True, True, False)
plan.start(lambda p: True)
assert plan.ask((1, 0)) == (True, True)
```

Examples include matching one event against subscription filters, picking
render passes compatible with one scene description, and deciding which
build targets apply to a source change. The checks might parse a field,
inspect a material capability or match a path against a pattern. All
consumers must agree on the exact semantics of any shared ID.

## Method

Compile each rule into a bit mask but keep its original order. Two masks
hold the actual passing and failing checks for this input. An intersection
with a known failure answers a whole rule immediately, even when that
failure comes last. It also teaches the rule one failed ID for later
inputs. When several failures match, take the highest ID. A rule passes
if its entire mask is contained in the known passes. Otherwise scan the original order,
skipping known passes.

At the first unknown check for which the budget permits, try the rule's
old failed ID first if it is different and still unknown. A fresh failure
ends the rule. A pass clears the bad prediction. Perform at most one such
probe per rule visit. Wait for h ordinary new calls before another probe,
even across separate asks on the same input. A successful prediction
resets that delay at the next input. A missed one carries its remaining
delay. No check result is trusted on a new input. The default is h = 4. Choosing zero
turns off predictions and learning while retaining the two masks.

## Why the bound holds

Every false reply has an observed failing check in the rule. Every true
reply has all its checks confirmed, including the vacuous case. Only known
passes are skipped in the residual scan. Thus changing the order cannot
change a reply. Each check runs at most once per input.

For **any prefix of requested users on one input**, let B count distinct
checks reached by ordinary left-to-right short-circuit evaluation with
shared memoization. An ordinary new call in our scan belongs to that set
because all its preceding checks for that user passed. The same holds for
the next unknown ordinary check just before each probe. That check has
not run yet. At the s-th probe at least h(s−1) distinct ordinary checks
have run, so B ≥ h(s−1) + 1. Hence

- masks alone use at most B calls,
- the paced plan uses at most min(P, B + ceil(B/h)) calls for h ≥ 1.

Counting only misses would be unsafe. A correctly predicted failure could
itself lie beyond an earlier failure that the ordinary order would find.
Restarting the budget for every consumer could also multiply the cost of
one shared early failure. The bound concerns calls of comparable cost,
not elapsed time. A single very expensive late check can defeat it in
weighted work.

## Costs and prior techniques

With E rule entries and W machine words per P-bit mask, compilation takes
E shifts and unions plus R mask stores, O(EW + R) time. Storage beyond
the supplied rules is O(RW + R + W), with one hint slot per rule when
enabled. At input change the two verdict masks are cleared. A request for
q users performs q mask fetches, at most two bulk verdict tests per user,
one membership test per residual entry visited, and up to one extra
membership test per eligible hint. Each fresh call sets one bit. Mask
operations cost O(W) in the worst case. Output costs q Boolean slots.
Avoid wide sparse IDs, or include remapping in setup. A small one-off
request can go straight to the scalar evaluator.

This combines ordinary short-circuit evaluation, memoization, bitmap
filtering, common subexpression elimination and adaptive predicate
ordering. Remembering a past failure is related to move-to-front
heuristics. The point of this experiment is the combination of learning
from other consumers' observed failures with a shared, prefix-bounded
allowance for retests. No novelty or universal speed claim is assumed.

## Evidence and break-even

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with Python 3.10+. The first script compares complete ordered answer tuples
on every request. Each input has 64 users and six batches of sizes 0, 1, 7,
23, 67 and 2, including duplicates. A small field supplies hidden synthetic
check results. The evaluator sees only the check function. Inputs are fresh
even when their truth patterns recur. A trusted key for identical inputs
would permit another solution, caching whole replies across inputs.

The table counts callback invocations, including cold starts. Direct scans
each rule. Memo caches checks and rule answers within each input. Local
adds a per-rule previous failure tested first. Common factors out checks
required by **every** rule and swaps a failing common check to the front,
then uses Memo on the remaining rules. Mask and Paced are the two settings
of Shared.

| Case | Inputs | Answers | Direct | Memo | Local | Common | Mask | Paced |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| runs | 256 | 25,600 | 307,200 | 17,536 | 2,419 | 374 | 3,072 | 442 |
| cycle | 64 | 6,400 | 76,800 | 4,384 | 4,391 | 316 | 768 | 775 |
| pass | 16 | 1,600 | 24,800 | 1,152 | 1,152 | 1,152 | 1,152 | 1,152 |
| overlap | 128 | 12,800 | 125,288 | 9,520 | 1,865 | 9,520 | 3,286 | 1,381 |
| mixed | 64 | 6,400 | 54,400 | 4,352 | 3,904 | 4,352 | 3,980 | 3,908 |
| flip | 32 | 3,200 | 4,800 | 3,072 | 4,096 | 3,072 | 3,072 | 3,328 |

- In **overlap**, 56 detailed subscriptions each need seven of eight
  fields. Two fields are missing at a time for runs of eight inputs.
  Eight status subscriptions use separate checks. No universal check
  exists. Paced uses 1,905 fewer calls than Mask and 484 fewer than Local.
- In **runs** and **cycle**, one universal veto changes every eight inputs
  or every input respectively. Common wins both. In cycle every paced
  probe misses. All-pass data saves no calls over Memo. In **mixed**, one
  of four cohorts passes and demands much of the shared work anyway.
- In **flip**, disjoint pairs alternate which member fails. On every
  second input Paced spends 80 calls against Memo's 64, attaining the
  bound. Use Mask to decline speculation when this risk is unacceptable.
  For disjoint short rules use Memo to avoid compiling masks at all.

`experiment.py` also prints residual entry visits, logical cache lookups
(dictionary reads, verdict tests or a common decision), result writes,
hint reads, hint/order edits, and fresh paced probes and misses. Probes
are already included in calls. Local hint checks go through its memo
table. These units have different costs. They exclude driver assertions
and the identical input/output loop. Memo variants start two empty
dictionaries per input and retire up to P + R entries. Common additionally
counts all E incidences during setup, scans the first rule, and if the
intersection is nonempty partitions E entries once. Local initializes R
hint slots. Shared setup is reported separately as E in the edges column.

For overlap, Paced builds 864 entries into 64 masks and initializes 64
hints. It visits 1,416 residual entries, does 15,856 verdict lookups and
1,381 result writes, reads 338 hints and makes 11,589 hint edits. Of 233
probes, 15 miss. Against Local, if a callback costs C and the total
additional non-callback cost including setup is D, the break-even
condition is 484 C > D for this stream. The synthetic check itself is
just a bit test, so these counts do not establish a wall-time gain.

`check.py` covers 1,200 combinations of two ordered rules over two checks,
two consecutive truth vectors and three budget settings, plus wide masks,
stale hints, repeated asks, old replies and tight-bound examples.
