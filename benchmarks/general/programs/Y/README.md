# Share state transitions across live channels

A display wall can play the same clip in several windows. Computing the
current frame separately in each window repeats work even when their display
IDs differ. The same reduction applies to players on a common reward ladder
and parts with the same consumption and pack sizes.

## Interface

`cases(seed)` returns four complete jobs in the order given by `label()`.
`direct`, `strong` and `optimized` accept a job `(kind, initial, rows)`.
Initial slots are pairs `(id, rule)`. Each row `(advance, edit)` first adds
a nonnegative integer amount to all live slots. Then an optional edit
`(position, id, rule)` resets one slot at its existing position. Use `None`
for no edit. Rows and positions start at zero. Only live slots are indexed.

The result is `(events, final)`. Changes appear as `(row, id, notice)` in
row order and then slot order. Final entries are `(id, progress_since_reset,
state)` in slot order. Both sequences are tuples.

| Kind | Rule and progress | State and change notice |
|---|---|---|
| `frames` | Nonempty tuple of positive frame durations, advancing by elapsed units | Index of the frame visible at the sample. Only a different visible index is reported, including a return to zero. |
| `levels` | Positive scale s, advancing by experience points | Largest j with s × j × (j + 1) / 2 at most the points earned. Report a tuple of every newly reached level. |
| `parts` | Positive usage and pack size with nonnegative starting inventory, given as `(usage, stock, pack)`. Advance by units built. | Cumulative packs purchased to prevent a shortage. Report `(units_purchased_now, inventory_after_batch)` only on a purchase. |

The fourth job replaces one player per encounter. Different starting points
destroy sharing even when some players have the same ladder.

```python
from trial import optimized

job = ("levels", ((91, 2), (7, 2), (8, 2), (5, 2)),
       ((2, (1, 20, 2)), (4, None)))
events, final = optimized(job)
assert events[:2] == ((0, 91, (1,)), (0, 7, (1,)))
assert events[4:6] == ((1, 91, (2,)), (1, 20, (1,)))
assert final[1] == (20, 4, 1)
```

## Methods and limits

* Direct recomputes the current state at each positive advance. It uses
  cumulative frame endpoints and binary search, integer square roots for
  levels, and ceiling division for replenishment.
* Strong stores the next possible change for each slot and the minimum of
  those boundaries. Before the minimum it skips the whole scan. At a scan
  it recomputes only due slots. A replaced minimum can cause one extra scan.
* Optimized uses the same boundaries once per exact pair of rule and
  starting progress. Equal pairs always see the same local progress, so
  their transitions and immutable notices coincide. It emits an entry per
  recipient using sorted positions for a single changed group or a pass
  over slots for concurrent changes. Equal next boundaries alone do not
  imply equal future states.

Setup includes rule discovery and compilation. Fewer than four slots or
more than one distinct rule per two slots selects strong immediately.
If the number of live groups later exceeds half the slot count, the method
transfers current states and boundaries to strong once and continues on
the remaining iterator. This heuristic can pay for both representations
during churn. No future edits or previous runs are consulted.

With A slots and G live groups, direct evaluates A states per positive row.
Strong checks A boundaries at a wake. Optimized checks G, with up to A
additional position checks on simultaneous changes. Group membership edits
can shift O(A) entries. Indexing uses O(A + G) references plus compiled
rules. Rule hashing and compilation depend on rule size. All methods
consume every row, return all A final entries and construct every event.
Reporting several levels costs space for the listed levels. Grouping can
share an immutable inner tuple. Per-slot inputs affecting the transition
must be included in the grouping key or handled separately.

## Checks

From this directory run `python3 -B check.py` with Python 3.10 or newer.
An independent simulation checks both seeds, small mixed traces, full
animation cycles, simultaneous changes, replacements and saved answers.
For the four jobs it also counts calls to the state, boundary and notice
functions in that order, separately for direct, strong and optimized.
