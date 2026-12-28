# Validate updates while one failure blocks approval

A dashboard shows whether every item passes its own check. If one item fails, changing another cannot turn the answer true. Keep just the newest replacement at each affected position and check it when the known failure clears. Repeated edits can cancel work without skipping any replies.

## Example

```python
from trial import validate_updates

initial = ("A", "B")
edits = ((0, ""), (1, "draft"), (1, "later"), (1, ""), (0, "fixed"), (1, "ready"))
answers = validate_updates(bool, initial, edits)
assert answers == (True, False, False, False, False, False, True)
```

Position zero first becomes empty. Both drafts at position one are superseded before they matter. Repairing zero reveals that one is now empty, so approval waits for the last edit. The complete sequence takes six validity checks. Checking every initial value and replacement takes eight.

## Contract

Each edit replaces an entire item at an existing zero-based position. It may repeat a previous position or value. The answer is an immutable tuple of Booleans, one for the initial collection followed by one per edit in arrival order. The empty collection passes.

Use a pure, deterministic, total predicate on stable values. The result for an item must be independent of other items. Cross-item constraints, observable exceptions, callback effects, first-error reports and failure counts need a different contract. If the caller has only full snapshots, it must also account for discovering which items changed.

## What the implementations do

* `direct` applies each edit to a list and rechecks the collection with short-circuiting builtins.
* `strong` checks each version exactly once and maintains the set of all failing positions. Each edit costs one predicate call and a set update.
* `optimized` uses `validate_updates` for every application. It remembers one failing position, keeps the untested suffix of the initial input in a dictionary and replaces pending values by key. Once all items pass, each new edit is checked immediately until the next failure.

When the blocking item changes and passes, the algorithm pops pending items until another fails or the dictionary empties. Every position outside the pending set and the blocker is known to pass. An edit to another position leaves the failure intact. A repair either finds a new failure or exhausts every uncertainty. This invariant gives an exact answer after every edit, even when several items fail at once.

Suppose approval fails on one edit, that item stays untouched through `k` edits to `d` other positions, and repairing it restores approval. Deferral spends `k` dictionary writes and `d` removals to save `k - d` predicate calls. If each new version is opaque and independent, all `d` final versions must be tested. Any one could still prevent approval.

A run of failures after a passing state may buffer several distinct edits and then test every one. On a return to success, if the final nonempty buffer held as many positions as there were intervening edits, each edit must have added a different position. The method then switches to the eager set for the rest of the job. No rescan is necessary because that set starts empty. A later change in editing pattern can make this choice wasteful.

With `n` initial items and `m` edits, there are at most `n + m` predicate calls. Each individual version is tested at most once. The difference is exactly the number of untested versions overwritten or still pending at the end. Dictionary operations take expected constant time apiece. A single repair can cause a burst of up to `n` tests. State costs up to `n` positions plus the `m + 1` results. Cheap checks, frequent approvals or edits spread across distinct positions leave little work to avoid.

## Reproduce

Run `python3 -B check.py` with Python 3.10 or newer. The functions `direct`, `strong` and `optimized` in `trial.py` accept the same `(operation, initial, edits)` payload. For example, `optimized(cases(1)["first"])` returns all replies to a departure board editing session.

The four generated jobs cover tab-expanded terminal rows limited to 56 columns, inventory plans that must never go negative, raster tiles with at most 75% ink and a catalog requiring nonempty labels. The first three deliberately include sustained failures with overlapping revisions. The catalog changes each other label once while a title is missing. All four finish in a passing state, so none leave deferred work outstanding.

The checker compares saved replies to independent rules and verifies that every tested version is current. It enumerates short edit streams and exercises changes of behavior after a switch to eager checking. Its counts include a fourth control, `restart`, that remembers a failure and searches the other items again after a repair. The final columns show pending dictionary writes, removals and peak entries. Predicate counts give no elapsed-time guarantee.
