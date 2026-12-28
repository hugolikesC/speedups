# Switch to a persistent failure during repeated repair attempts

A collection passes only if every current item passes its own check. One failed item proves rejection. A costly pattern arises when someone keeps editing that item while another failure stays untouched. Checking every attempted repair of the first item can then be unnecessary.

In a two-item example, both items start valid. A fails, B fails, A receives 96 more failing replacements, then A and B are repaired in order. Both previous deferred methods test 102 versions. The two-generation method tests seven, including both initial items. This count held for board pages, inventory plans and raster tiles. The original generated streams tell a different story. The deque method already meets a lower bound on item tests in all eight visible jobs. This method ties it there.

## Interface and assumptions

`improved(payload)` accepts an operation, an initial collection and ordered whole-item replacements at existing zero-based positions. It returns an immutable tuple of plain Booleans covering the initial state and every edit. The empty collection passes. The four operations are `board`, `stock`, `ink` and `label`.

The reusable function `approvals(test, initial, edits)` consumes edits in order. Each test must be pure, deterministic, total and independent of other items. Values must remain stable. For example, a publishing tool could require each diagram in a manual to fit its own page. Repeated revisions of one oversized diagram can be deferred while another oversized diagram awaits correction. A report of every bad page, checks spanning pages, or observable callback effects would require different semantics. Full snapshots also require a way to detect replacements.

## Two generations of pending edits

The original deferred dictionary and the competing dense array with a deque both coalesce writes while a failure blocks approval. Both test the replacement of that failure before considering pending items. Here the order can change.

1. Stop the initial scan at the first failure. Leave the unread suffix in its iterator. Store only the latest replacement at each edited position.
2. When an attempted repair fails, keep the older pending dictionary and direct subsequent writes to a fresh dictionary.
3. At the next edit of the failing position, discard older candidates superseded by newer writes. Test at most one surviving candidate before testing the incoming replacement. If it fails, transfer responsibility for rejection to that position, save the untested replacement and immediately answer false. The displaced position can take over again if it stays untouched.
4. If the original position passes, merge outstanding writes and check unresolved positions until another fails or none remain. Immediately after a failure reached from approval, the first successful repair tries the earliest dirty position first. Other removals take unread positions in order, then the most recently inserted dictionary entries.

To bound unsuccessful speculation, the first failed repair grants up to one passing probe per pending dictionary entry, with a minimum of one. Passing probes spend this allowance. Superseded versions cost no predicate call. When the allowance runs out, the method coalesces writes until the failure clears. A transfer starts a new failure episode.

In the example, the first unsuccessful repair of A separates B from subsequent writes. At the second attempt, B is still current and fails. All further edits of A now replace one pending value. Repairing B finally requires checking only the latest A.

## Why this works

The failing position holds a tested failure. Every other current value is known to pass or is represented by the unread suffix or a pending entry. A newer write takes precedence over the older dictionary, which takes precedence over the initial value. Taking an unread position removes its older entry if present. A newer entry at that position cancels the candidate and stays pending. No stale version is tested.

A transfer establishes a current failure before deferring the incoming replacement. If no transfer occurs, the replacement itself is checked. A successful repair can yield approval only after all remaining unknowns pass. These cases preserve the invariant after every edit.

Suppose a failure starts from approval and its first failed repair leaves d other pending positions, including an untouched second failure. If attempted repairs keep failing, that second failure or another survivor that fails will be found within the next d attempts. There is no unread suffix, newer writes cannot jump ahead of this group, and each probe removes at least one older candidate. For fixed d this avoids arbitrarily many expensive checks when the new failure persists. Reading the edits and returning the answers still takes linear work.

With n initial items and m updates, each version is tested at most once. Every discarded older entry is charged to its insertion. A newer entry can be merged into the older dictionary once before removal or replacement. Expected bookkeeping work is O(n + m) with ordinary dictionary costs. State uses at most two entries per position plus the initial iterator and m + 1 answers. A single repair can still demand O(n) tests.

The label specialization eagerly tracks one missing position and a set of additional missing positions. It avoids a full Boolean array when few labels are empty. The board rule uses the deque competitor's tab bound. Each tab adds at most seven characters beyond its original width. Only ambiguous rows need expansion. Stock and ink use the original running balance and ink count rules.

## A checkable limit on skipped tests

Treat each version as an independent unknown Boolean. Every version present at any approval must be checked. Each rejection needs at least one checked failure whose lifetime covers it. A minimum certificate can be computed in hindsight. At the first uncovered rejection, choose the live failed version ending latest. Any cover needs a failure at that point. Replacing its choice with the latest-ending one preserves coverage from that point forward, and earlier points are already covered. Repeating this exchange proves minimality.

This calculation uses the answers and future replacements only in the checker. It bounds opaque version tests. Shared values, domain-specific proofs and the costs of the predicates themselves are outside that model.

| Job | Direct | Eager | Deferred dictionary | Deque rival | Two generations | Certificate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Board 1 | 3994 | 298 | 84 | 84 | 84 | 84 |
| Board 2 | 4701 | 288 | 87 | 87 | 87 | 87 |
| Stock 1 | 2878 | 262 | 84 | 69 | 69 | 69 |
| Stock 2 | 2464 | 274 | 84 | 68 | 68 | 68 |
| Ink 1 | 4163 | 409 | 118 | 118 | 118 | 118 |
| Ink 2 | 4330 | 394 | 115 | 115 | 115 | 115 |
| Label 1 | 4128 | 263 | 263 | 263 | 263 | 263 |
| Label 2 | 3478 | 265 | 265 | 265 | 265 | 265 |
| Two persistent failures | 104 | 102 | 102 | 102 | 7 | 6 |
| Second initial item fails throughout | 97 | 194 | 97 | 97 | 3 | 1 |
| Passing probe overwritten | 150 | 149 | 101 | 101 | 102 | 101 |
| Earlier failure hidden by new edits | 313 | 111 | 9 | 11 | 15 | 8 |

A passing probe may be overwritten before it helps. Taking recent entries first can hide a longer-lived failure. Large sweeps can expire an entire generation, adding lookups, removals and allocation with no test savings. A cheap predicate may favor eager checking. These counts include initial checks and omit bookkeeping, output construction and the work inside each test. They establish no elapsed speedup.

Run `python3 -B check.py trial.py competitor.py` with the two reviewed modules as arguments. The checker compares five full replies against independent rules, tracks live version numbers for the generic policies and checks retained answers. Direct counts use the first failed index, eager and specialized label counts use one truth per version. Tests include two visible seeds, boundary and adverse jobs, 6,872 enumerated short histories and 4,096 retry histories. Exhaustive subset search independently verifies 256 small certificate counts.
