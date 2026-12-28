# Reuse the output history as a checkpoint at every event

Many sequential computations already publish their entire state after each
event. When an earlier event is corrected, the preceding output gives the
starting state for replay. An exact match with the old state after the last
correction lets the remaining history stand.

## Interface

`cases(seed)` supplies four jobs. Each payload is `(operation, snapshots)`,
where snapshots is a tuple of complete byte strings in arrival order.
`direct`, `strong` and `optimized` each return one tuple of immutable byte
strings. Output byte i gives the state **after** input byte i, starting
afresh on each snapshot. Each generated job has 40 snapshots of 512 events.

| Operation | Initial state | Event rule |
|---|---:|---|
| `stock` | 12 | Add the byte minus 128 and clamp inventory to 0 through 24. |
| `columns` | 0 | Track the cursor in 128 columns. LF and CR reset it. Backspace stops at zero. Tab advances to the next multiple of eight. Other bytes advance one column. Forward motion wraps. |
| `light` | 0 | Set bright mode at 168 or higher and dim mode below 88. Between thresholds keep the previous mode. |

The first three jobs change one to three adjacent events per revision.
The adverse job uses the same stock computation. A change in the first
movement shifts every balance. Opposing later movements keep the inventory
away from either limit, so the old and new states never meet.

## Example

```python
from trial import direct, strong, optimized

job = ("stock", (bytes([130, 150, 126]), bytes([129, 150, 126])))
expected = (bytes([14, 24, 22]), bytes([13, 24, 22]))
assert direct(job) == strong(job) == optimized(job) == expected
```

Both histories reach capacity after the second event. The third balance
can be reused.

## Methods and costs

- **Direct** runs a specialized loop over every snapshot.
- **Strong** remembers exact 32-byte blocks and their entering states,
  including short final blocks. Each hit supplies every output byte for
  the block and the next entering state. The dictionary lasts for one job
  and grows with distinct block/state pairs. Lookup still requires slicing,
  hashing and checking bytes. Repeated snapshots can reuse whole answers.
- **Optimized** keeps a working copy of the previous trace. For equal-length
  snapshots, it packs the input into a little-endian integer and takes the
  bitwise difference (XOR) with the previous packed input. The lowest and
  highest differing bits locate the first and last changed bytes exactly.
  A length change always triggers a fresh scan. For a narrow edit, replay
  starts at the first difference. After the last difference, matching the
  prior state proves that the remaining input and starting state agree.
  Wide edits go straight to a bulk suffix scan. After 32 individual steps
  without convergence the same bulk loop finishes the suffix.

For n events, packing, comparing and copying a changed answer still take
linear work. Replay can skip most Python event processing. The optimized
method uses O(n) scratch space beyond the returned histories. No method
retains a cache across jobs. The two 32-event settings are fixed heuristics.
Long propagation, dense changes or frequent length changes can favor the
direct loop. Repeated blocks across distant snapshots can favor the memo.

The shortcut requires deterministic transitions and a complete state at
each output position. A visible value that hides a pending counter or other
history cannot certify convergence. Such a computation would need to save
and compare the missing state as well.

## Replay

Run `python3 -B check.py` in this directory on CPython 3.10+. The checks
cover both seeds, every one-step state and byte combination, changing lengths,
zero suffixes, separated edits, the replay cutoff, dense replacements and
saved answers. No external packages are required.
