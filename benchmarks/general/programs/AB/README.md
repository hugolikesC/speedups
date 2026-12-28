# Maintain ordered memberships only for requested groups

A large collection may have thousands of labels while a session repeatedly
queries just a few. Rows can move between groups after every request. Keep
the ordered positions for small groups on demand and patch those lists
directly when a row moves.

## Contract

Each job is `(kind, initial_labels, rows, requests)`. The labels are
integers aligned with a fixed tuple of rows. Every request is
`(edits, target, argument)`. Apply the ordered `(row_index, new_label)`
assignments first, including multiple assignments to one valid position.
Then query the current members of the target label in original row order.
Labels can disappear and return. Each function returns all replies in order.
No operation inspects a future request.

| Kind | Row | Argument and reply |
|---|---|---|
| `notify` | (subscriber, mask) | Return subscriber IDs whose mask intersects the requested event bits. |
| `fill` | (lot, positive quantity) | Quote a positive order in FIFO order. Return the tuple of (lot, amount) picks and unfilled quantity. Quotes do not consume stock. |
| `dispatch` | (vehicle, x, y) | Given integer coordinates, return (Manhattan distance, vehicle) for the closest member. The earliest row wins ties. Return `None` for an empty zone. |

For example, the first request below moves lot 102 into bin 7. The second
moves lot 101 out. Quotes are independent of previous picks.

```python
from trial import direct, strong, optimized

job = ("fill", (7, 9, 7), ((101, 3), (102, 5), (103, 2)),
       ((((1, 7),), 7, 6), (((0, 9),), 7, 9)))
expected = ((((101, 3), (102, 3)), 0), (((102, 5), (103, 2)), 2))
assert direct(job) == strong(job) == optimized(job) == expected
```

## Comparison

All methods copy the N labels once, process the same assignments, and use
the same application code. All state is local to a call.

* **Direct** uses successive `list.index` searches over disjoint parts of
  the current labels. It scans at most N candidates per request and can
  stop early for a filled order. Assignment is constant work.
* **Strong** constructs a full dictionary of sorted row lists in one pass.
  Deletions and insertions use binary search. Shifting positions can cost
  linear work in a changed group's size. Empty groups are removed. Lookups
  have expected constant cost plus the application work.
* **Optimized** searches on a miss and remembers at most eight groups of
  up to 32 positions each, including empty groups. Admission replaces the
  oldest entry when full. Every move removes the position from a tracked
  source and inserts it into a tracked destination in sorted order. If it
  would overflow, drop the destination entry. A search finding 33 members
  streams its prefix and remaining matches directly without admission.
  Each retained list is therefore complete after every edit. There is
  no partially valid list and no cached application result.

For M misses the partial index examines at most MN label positions plus
two dictionary probes per effective assignment and one per query. A patch
can shift up to 32 entries in each affected list. Additional retained
positions are capped at 256, with a temporary prefix of up to 33. Label
storage and output storage are separate. The full index retains N positions
plus a dictionary entry per distinct current label.

Run `python3 -B check.py` here with Python 3.10 or later. Each generated job
has 3072 rows and 32 requests. The first three jobs query three topics,
two bins and three zones respectively. The adverse job queries 32 different
topics, paying for a fresh search on every request. Dense groups, little
reuse and orders satisfied by an early match can favor either control.
The method requires explicit assignments and stable row positions.
