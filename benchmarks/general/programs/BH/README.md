# Editable snapshot programs

Run `python3 -B check.py` here with Python 3.10 or later. The checks use an
independent interpreter, both example seeds, additional splice histories and
cases involving shadowed writes, shifted positions and stale partial states.

`cases(seed)` returns four jobs in the order given by `label()`. Pass any job
to `direct`, `strong` or `optimized`. Each returns the tuple of **all complete
states after each edit**, including the initial load.

## Data and example

A job is `(kind, initial_slots, edits)`. Start with an empty program. Each edit
`(at, drop, added)` replaces `drop` consecutive stages at zero-based position
`at` with the tuple `added`. Each stage contains ordered assignments
`(destination, source_slots, data)`. Read sources from the snapshot entering
that stage. If several writes target a slot, the last wins. The next version
always starts from the original slots. All inputs are valid and immutable.

```python
from trial import direct, strong, optimized

draft = ((0, (), "Start"),)
job = ("sections", ("",), ((0, 0, (draft,)), (0, 0, ((),))))
expected = (("Revision 1 / Start",), ("Revision 2 / Start",))
assert direct(job) == strong(job) == optimized(job) == expected
```

The inserted empty stage changes the surviving draft's revision number.

| Kind | Meaning of an assignment |
|---|---|
| `tiles` | Use equal-length grayscale byte strings. With no source, replace with ink. Otherwise blend ink or the second source over the first, with integer opacity out of 256 and rounding down. |
| `stock` | Start from an explicit count or one store's previous inventory. Add deliveries and subtract sales per item, flooring at zero. Count records move with edits. Sales double on days 5 and 6 of each seven-day cycle by current index. |
| `sections` | Import a numbered draft, reindent nonblank lines of one section, or append a reference to a second section's first line. |
| `poses` | Set a rigid pose or compose a local pose with a parent. Each pose contains quarter-turn cosine and sine followed by integer translation. |

## What gets avoided

Direct replay evaluates the current program after every edit. The strong
control keeps full snapshots, restores the unchanged prefix and stops when
the new state equals the old one at an aligned suffix boundary. Shifts allow
this shortcut only for position-independent tiles and poses.

The optimizer scans backwards from all final slots. In each stage it takes
the last writer for each required destination, then unions those writers'
sources with still-unwritten slots. Delaying this union preserves simultaneous
reads. Forward replay uses the original stage positions and order. It saves
snapshots with masks certifying exactly which slots were required. Reusing
an unchanged prefix requires coverage of the entire current demand.

Zero input demand proves that the selected suffix determines the result
without any earlier slot values. Edits entirely before it preserve the plan,
which stores distances from the end. Reuse the answer if positions have no
effect or did not change. Otherwise replay the plan at the new positions.
This relies on pure, total kernels with explicit dependencies.

## Costs and limits

For N stages and K slots, splicing and realigning caches can cost O(N) per
edit plus handling removed records. Each executed stage copies K references
and pays for its kernels. The strong control also compares full states,
including any element comparisons. Planning visits destinations and selected
source indices with K-bit masks. It stores one reference per retained
assignment. Both cached methods can hold O(NK) slot references plus live
values, the program and answers. All caches are local to one job.

The pose workload permutes all parents and keeps every output live. After
eight consecutive stages from the end without any pruning or demand
reduction the optimizer switches to full forward replay. This still incurs
scan overhead and can miss a useful reset just beyond the cutoff. Cheap
kernels, wide slots and frequent changes may favor the controls.
