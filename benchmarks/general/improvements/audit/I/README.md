# Approval under repeated failed repairs

## A board row that breaks compatibility

The smallest failing job has one page, one empty byte string and no edits.

```python
payload = ("board", ((b"",),), ())
```

The reference and all three original methods return `(True,)`. The proposed
method raises `TypeError`. The original tab expansion accepts both text and
bytes. For a row of at most 56 characters the new check calls
`line.count("\t")`, which supplies a text argument to a byte string. Even a
row without tabs reaches this operation. A longer row fails the length test
before the incompatible call. Removing the row or replacing it with an
empty text string removes the error.

The generated board examples use text. The stated contract requires stable
values with a pure, total, independent check and gives no text-only
restriction. This audit includes immutable byte rows because the original
check handles them, as might a terminal receiving fixed-width byte records.
If the interface is narrowed to text, none of the observed mismatches
apply.

The audit's `compatible_fits` uses the length bound only on plain text and
falls back to the original expansion for other rows. It passes all the
board checks when supplied to the unchanged two-generation routine.
This isolates the defect to the row predicate.

## Where the second failure stays hidden

One known failure proves that approval is impossible. The two-generation
policy can test another position before rechecking the failing one. A
second failure lets it skip repeated attempts at the first position.
However, the first failed repair fixes the number of passing probes
allowed during that failure. Once exhausted, this allowance stays at zero
even if new evidence arrives.

Consider three inventory plans. A fails on its final balance, B passes
immediately and C fails immediately. The initial scan stops at A. The
first failed retry has an empty pending dictionary, so the allowance is
one. On the next retry B passes and spends it. C remains unread while
every subsequent version of A gets checked. The test finishes by fixing A
and C so the final approval still has to be justified.

For R retries of A, each with L changes and a failure at the last change,
the policy makes (R + 1)(L + 1) + 4 balance comparisons including setup
and cleanup. The late-failure case reproduces the problem with two items
that initially pass. A fails, B receives a passing edit, two retries of A
fail, then B becomes invalid. The passing probe of B has already exhausted
the allowance.

## A different way to limit speculation

The audit implements `funded`. Each failed retry adds its actual work to
a budget. On a later retry the policy can check one other unresolved item
if its cost bound fits. A stock plan costs at most its number of changes
plus the opening balance check. An unaffordable item goes to the back of
the queue. A completed probe spends its actual cost. A transfer or a
successful repair resets the budget.

Every optional check is therefore paid for by prior failed retries in the
same episode. A probe that fails becomes the new witness and the incoming
edit remains unresolved. Otherwise the incoming repair is checked. When
the witness passes, the policy drains unresolved items until another
failure appears or all pass. Replacements shadow unread versions. This
preserves the answer independently of the budget.

The table counts balance comparisons for the largest examples, with R
equal to 32 and L equal to 256. Counts include the initial checks and all
edits. The direct count follows each scan up to its first failure. The
other counts come from the two policies with version-tagged checks.

| Inventory stream | Direct | Two generations | Funded |
|---|---:|---:|---:|
| Unread third failure | 8,487 | 8,485 | 775 |
| Late second failure | 9,515 | 9,001 | 777 |
| Long passing probe overwritten | 6 | 262 | 5 |
| Loose upper bound | 39 | 7 | 38 |

In the unread case the alternative spends 3(L + 1) + 4 comparisons for
R at least three. It reaches C on the third retry. In the overwritten
case a long passing plan is superseded before it matters. Direct and
two generations both check six versions, yet their comparison counts
differ by L. The loose-bound case reverses the benefit. A long plan
fails on its second change and its length keeps it out of budget. A
resumable prefix check could spend only the available budget and retain
its balance and offset until the next retry or replacement.

The same issue arises when checking batches of documents of very
different sizes. A count of checked documents can conceal most of the
parsing work. The budget method requires a cheap upper bound and a way
to account for actual checks. It still consumes the edit stream and
produces every reply. The counts omit input construction, arithmetic
width, queue maintenance, bound lookups and output allocation. They give
no elapsed-time comparison.

## Reproduction

Run `python3 -B audit.py TRIAL.py IMPROVED.py` with the reviewed modules.
The reference counts failures from scratch using explicit tab stops,
prefix minima, counts of unmarked dots and label lengths. The audit
enumerates all 1,024 truth assignments to three initial items and seven
edits in a fixed order, then repairs every position. It permutes the
positions across four applications and requires identical replies.
Additional jobs cover thresholds, empty collections, byte rows and their
text counterparts, and three sizes of each inventory stream.

Of 4,131 jobs, four byte-row jobs raised the error above. All remaining
replies agreed, including their order and exact tuple and Boolean types.
The audit rechecked 16,531 retained replies and found no stale or repeated
version checks in the instrumented policies. It lists every failing job
and exits with a nonzero status on the reviewed implementation.
