# Repairing interleaved histories after edits

An edit can move thousands of events while changing the state of just one
product, pixel or workstation. The reusable shortcut is to keep a byte per
event naming its state slot. After a splice, search those bytes for the
predecessors and consumers of the affected values. Replay stops separately
for each slot as soon as its state agrees with the old history.

## Contract

`cases(seed)` supplies four jobs. Each function takes one job
`(kind, initial, events, edits)`. The initial tuple holds 1–256 integer
states. Each event `(slot, argument)` reads and writes just that slot,
numbered from zero. Its emission is the new value. All arithmetic must stay
within the benchmark integer bounds.

| Job kind | Initial state | Meaning of the argument |
|---|---|---|
| `stock` | Nonnegative on-hand quantity | Signed quantity change. Reject the entire change if stock would become negative. |
| `paint` | Packed 24-bit RGB | `(rgb, alpha)` blends the new color over the old with opacity 0–255 and nearest-integer channel rounding. |
| `schedule` | Next available time | `(release, duration)` starts the job at the later of release and availability. Emit its finish time. |

An edit `(pos, remove, insert)` replaces the indicated range in the current
event tuple. Each new tape has the same initial state. The answer contains
`(all emissions in event order, final states in slot order)` for the initial
run and each successive edit. Every version is a complete immutable result.

```python
from trial import optimized

job = ('stock', (5, 3), ((0, -4), (1, 2), (0, -3)), ((0, 1, ()),))
assert optimized(job) == (((1, 5, 1), (1, 5)), ((5, 2), (2, 5)))
```

Removing the first order allows the last order to fill. The receipt on the
other product moves to a new position with its value intact.

## What the comparison includes

* `direct` reapplies each version from scratch.
* `strong` also repairs incrementally. It scans backward once for previous
  values of all changed slots and forward once, recomputing only active
  slots. It retires a slot on exact agreement with its old state.
* `optimized` builds and edits a parallel byte array. A reverse search per
  affected slot finds its last value before the edit. Forward searches jump
  directly to each dependent event. The fourth job changes early requests in
  a single backlogged queue, leaving few events to skip.

Splicing the saved emissions alongside the tape preserves suffix alignment.
New entries receive a sentinel distinct from every state. Consequently a
match can occur only at a surviving event in the unchanged suffix. Its
later consumers see the same input as before. If no match occurs, replace
the final slot value, including when deleting its last event. Independent
slots can be repaired in any order. Cross-slot reads, hidden position
dependence and externally visible intermediate effects violate this model.

## Costs and replay

For N events and S slots, every method pays for the initial N transitions
and O(N + S) working storage, plus the full returned history. Each edit
incurs splice costs including moved suffix references, and each snapshot
copies N + S references at the current length. Both repair methods identify
changed slots from deleted and inserted events and execute the same
transitions. The scanning control can inspect the whole tape in Python.
For D affected slots and R recomputed events, byte search adds O(D + R)
search calls, potentially scanning O(DN) bytes. The extra byte array and
repeated searches can lose on dense edits or long propagation chains.
There is no cross-job cache.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare all versions with an independent replay, including
duplicates, empty tapes, full replacements, slot 255 and saved answers.
