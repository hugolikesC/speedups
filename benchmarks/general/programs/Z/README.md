# Reconstructing overlapping histories

A client asks for many historical values from a frozen, unindexed event log.
The queries can arrive in any order. The useful overlap is between different
slots whose latest assignments and observations are close together in time.

## Input and applications

Each job is `(kind, rows, reads)`, all immutable. A row
`(slot, True, value)` replaces the entire value at an integer slot. A row
`(slot, False, arg)` applies the local update below. A read `(cut, slot)`
observes the state after the first `cut` rows, from zero through the full
length inclusive. All methods return a tuple of full values in original
read order, including ties and duplicates.

| Kind | State and initial value | Update |
|---|---|---|
| `tile` | An 8 by 8 grayscale tile, initially 64 zero bytes | Replace a valid run at a byte offset with the supplied pixels, preserving length. |
| `garage` | Capacity, occupied spaces and cumulative refused arrivals, initially `(50, 0, 0)` | Add a signed vehicle count, clamp occupancy to capacity and zero, and count excess arrivals. |
| `menu` | A tuple of at most six distinct command IDs, initially empty | Move a selected command to the front, evicting the oldest if necessary. |

The first three jobs interleave edits to many slots and request selected
views of pages, shifts and workspaces. The fourth uses the same menu model
with dense changes to two slots and no replacement. Slots may be reassigned
only by an explicit full replacement. Cross-slot effects and hidden state
transfers are outside the contract. Only the queued replies are observable.

## Methods

- `direct` walks backward from each cut until the latest matching replacement,
  then applies the intervening edits forward.
- `strong` groups and sorts reads by slot. Each gap starts with the preceding
  answer. Even when no replacement exists, each log position is inspected
  at most once for a given slot. Both controls hold at most 64 edit arguments
  per search and replay the unread portion forward if that fills.
- `optimized` processes cuts together in descending order. A stack per
  pending slot holds read ordinals and matching update records. When a
  replacement is reached, it supplies the starting value. Traversing the
  stack in reverse now applies edits and records observations in chronological
  order. No earlier row can affect those answers. If all stacks are resolved,
  jump straight to the next cut. At zero, use each slot's initial value.

A singleton uses direct search and a single slot uses grouped search.
For Q reads the shared stacks admit at most 2Q + 64 pending entries.
On overflow a sparse forward sweep restarts the whole batch using the
same sorted ordinals. It drops keys after their last observation. This
can redo work, as in the fourth job. During restart the reverse stacks
and partial answers coexist with the sweep's table and new output.

For K requested slots and maximum cut M, direct inspects at most the sum
of cuts, grouped search at most KM rows, and the shared search at most
M rows plus another M on restart. Grouping or sorting costs O(Q log Q)
in the worst case, with expected constant-time dictionary access. Shared
storage is O(Q + K) references including ordering and output. Each
inspected row triggers at most one local update, with bounded-size states.
The first three jobs deliberately cluster reads after related replacements.
One absent slot can force scanning to the beginning. The dictionary and
stack work can outweigh saved visits for disjoint reads. No index or
internal state survives a call.

## Example and checks

```python
from trial import direct, strong, optimized

rows = ((3, True, (8, 6, 0)), (3, False, 5), (3, True, (9, 0, 0)))
job = ("garage", rows, ((3, 3), (2, 3), (0, 7), (2, 3)))
for method in (direct, strong, optimized):
    assert method(job) == ((9, 0, 0), (8, 8, 3), (50, 0, 0), (8, 8, 3))
```

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
an independent forward oracle, both example seeds, all 1,024 five-row
histories over four record types, overflow boundaries and saved answers.
