# Skipping repeated action cycles

A job executes a sequence of production lots, patrols or work orders.
The input is `(kind, configuration, initial_state, batches)`. Each batch is
`(copies, word)`, with a nonnegative integer repeat count and an ordered
sequence of actions. The result contains **every batch boundary** in order,
including duplicates. Each entry is the state after that batch and the
cumulative event count since the job began. Both carry into the next batch.

| Kind | Configuration and active state | One action and counted event |
|---|---|---|
| `pack` | Positive capacity and current load from zero to capacity | Each byte gives a positive item size at most the capacity. If it would overflow, seal the carton and start another with this item. Count seals. |
| `patrol` | Square side at least two and pose `(x,y,dx,dy)` on a zero-based grid with a cardinal unit heading | ASCII L and R turn 90 degrees left and right with y increasing upwards. F moves one step. If it would leave the grid, count a contact, reverse and step inward. |
| `route` | Worker count and zero-based next worker | A tuple supplies one nonempty eligibility mask per job, using only bits of existing workers. Take the first eligible worker in cyclic order, count a reroute if the first choice failed, and advance past the selected worker. |

For example, eleven items of size three seal three cartons of capacity
ten. The next two items of size four fill and then overflow the open carton.

```python
from trial import direct, strong, optimized

job = ("pack", 10, 0, ((11, b"\x03"), (1, b"\x04\x04")))
assert direct(job) == strong(job) == optimized(job) == ((6, 3), (4, 4))
```

## Controls and shortcut

All methods use the same action loops. The direct control expands each
batch by native sequence repetition and scans it once. The stronger control
tabulates the ending state and count increment of the word for each
encountered entry state. Once a state repeats, all future transitions in
that batch are known. It handles fixed points and two-cycles arithmetically
and follows a table entry per remaining copy for longer cycles.

The optimized method records each state's first copy index and the state
and total before each copy. Suppose index i repeats the state at j. Every
later copy follows the same cycle of length i−j, including its count
increments. Divide `copies - j` by this length to get quotient q and
remainder r. Return the state at j+r and its saved total plus q times
the total gained from j to i. This includes the initial transient and
the previous batches exactly once. All tables are local to a single batch.

For N copies of W actions, direct work and temporary expanded space are
O(NW) for nonempty words. With a repeat found after d copies, both other
methods interpret dW actions and retain O(d) entries. The optimized method
uses O(d) expected table operations and constant arithmetic for the rest.
The stronger control may also perform N−d transition lookups. All three
store one result per batch. These costs assume bounded states and counters.

Both indexed methods scan batches below six copies directly. Otherwise
they try at most `min(128, N // 2)` entry checks, then bulk-scan the
remainder if no recurrence was found. The high-capacity packing case
challenges this overhead with loads that keep changing. Inputs must fit
expanded batch memory. The shortcut requires deterministic transitions
and a passive additive count. It cannot skip required per-action output,
external effects or decisions based on an omitted counter.

Run `python3 -B check.py` here with Python 3.10 or newer. Checks include
independent action rules, seeded jobs, all four-state transition maps,
cutoff boundaries, repeated calls and preservation of earlier replies.
