# Online filtering with one changing condition

A fixed collection of rows must satisfy every condition. Each edit replaces
one condition, and consumers need a complete answer after every edit. The
same update algorithm handles these applications.

* A production plan reserves time on each machine. A set bit denotes a
  time slot. A plan fails if any reservation overlaps machine downtime.
* A log line fails if it contains any excluded literal byte sequence.
* A candidate depot must be within every customer's circular service area.
  A point exactly on the boundary qualifies. The adverse job moves those
  boundaries around a cluster where most points qualify.

## Contract and example

A payload is `(kind, rows, initial_rules, edits)`. Each edit is a valid
zero-based rule index and its replacement value. Rows, rules and edits
are immutable tuples. A machine row has one mask per rule. Log lines
and phrases are bytes. A depot row is an integer pair and each rule is
`(center_x, center_y, squared_radius)`.

Each result is a tuple of byte strings, initially and after each edit.
Byte i is 1 if row i qualifies and 0 otherwise. Rows retain their order.
The algorithm requires pure tests independent of evaluation order. It
cannot report the first failed rule or reuse this proof when one edit
changes multiple conditions.

```python
from trial import optimized

job = ("exclude", (b"red", b"red blue", b"green"), (b"red", b"gray"),
       ((1, b"blue"), (0, b"gold")))
assert optimized(job) == (bytes([0, 0, 1]), bytes([0, 0, 1]), bytes([1, 0, 1]))
```

The second row stays hidden when the first exclusion is removed. Its
other exclusion changed while it was hidden and must be checked again.

## Implementations

**Direct** scans each row until one condition rejects it. **Strong**
computes each distinct column of results once, memoizing by rule value
and also by index for machine-specific reservations. It represents each
column by an integer with one byte per row. Integer AND combines the
columns. An edit replaces just one mask.

**Optimized** stores rejected row IDs in buckets by one observed failure.
At the start of a run of edits to condition k, its bucket loses its
proof. For each such row, search all other conditions until a different
failure is found, trying the least recently edited conditions first.
Rows with no other failure join the previously accepted rows. These
active rows pass every condition except possibly k. Only k needs testing
on them throughout the run. Every other bucket retains a valid rejection.
When the edited index changes, partition the active rows using the last
answer, then open the new bucket. This maintains the invariant without
looking ahead. If at least six of the first eight rows initially pass,
the implementation switches to Strong, including the sample cost.

## Costs and limits

With R rows, M conditions and E edits, Direct makes up to R M (E+1)
tests. Strong makes R tests per distinct cached column and performs
M-1 integer intersections per answer on integers up to 8R bits wide.
It keeps up to M+E column masks. Optimized needs O(R+M) working storage
on its bucket path. Initial classification takes at most R M tests.
Switching to a new condition costs O(M) for the order list, one visit
per previously active row and up to M-1 tests per row losing its proof.
Each edit then tests one condition per active row. All three materialize
R (E+1) bytes of answers.

The approach favors selective filters and several edits to one condition.
Changing the only rejection for many rows can force repeated rescans.
The initial sample can mispredict later density or reflect biased row
ordering. Repeated rule values favor the column cache. All storage is
local to one call.

Run `python3 -B check.py` here on Python 3.10 or later. Checks include
the four jobs at seeds 1 and 2, consecutive and interleaved edits,
hidden failures, boundary equality, duplicate rows, empty inputs,
input stability and retained answers.
