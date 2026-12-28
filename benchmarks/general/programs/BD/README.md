# Repairing an ordered scan after edits

A deterministic scan maps each input byte and incoming state to a new
state and an integer contribution. An edit often changes the running
total while affecting only a few later states. Save the state at each
byte boundary and stop work when the new scan rejoins the old one.

## Interface

`trial.cases(seed)` provides four entire jobs. Each payload is
`(kind, initial_bytes, edits)`. Each edit `(p, d, added_bytes)` replaces
the valid zero-based slice [p, p+d) of the current input. All three
functions return the tuple of **(total, final state)** pairs for the
initial scan and after every edit, in order. All scans start in state 0.

* `config` counts unescaped commas outside double quotes. A backslash
  escapes one byte. Newline always resets both flags. The state is the
  quote bit plus twice the escape bit. The fourth job repeatedly changes
  quote parity near the start of a long line.
* `kits` counts completed kits. S and F start standard and fragile kits
  in states 1 and 2. P after S or B after F makes the kit ready in state
  3. C counts a ready kit and clears any pending kit. X cancels. Other
  events leave the stage unchanged.
* `meter` sums integer charges. L and M cost 0 and 2 and reset the high
  reading streak. Consecutive H readings cost 3, 4, 6, then 9 each. The
  state is the streak capped at 3. Missing readings leave it unchanged.

For example, changing the second high reading removes its surcharge and
resets the streak. The medium reading still ends the stream in state 0.

```python
from trial import direct, strong, optimized

job = ("meter", b"HHM", ((1, 1, b"L"),))
assert direct(job) == strong(job) == optimized(job) == ((9, 0), (5, 0))
```

## Implementations and costs

All methods build the same transition table and mutable input per call.
`direct` scans the current bytes after every edit. `strong` starts with
16-byte blocks and caches each block's total and exit by entry state.
It moves block ends with splices, invalidates touched blocks, adjusts the
total by differences and stops after the affected span once the old exit
is restored. A block may shrink to zero or grow. With B blocks and S
states, storage for summaries is O(BS). Locating the edit costs O(log B).
Length changes can move O(B) boundaries. Propagation costs one lookup per
visited block plus scans of missing transitions.

`optimized` keeps the incoming states in a byte array with a final sentinel
state. It removes old contributions, inserts new ones and aligns the old
exit with the first untouched byte. While states differ it corrects each
contribution by subtracting the old transition's value and adding the new
one. Equal states at a common suffix imply identical future transitions,
including duplicates. No edits ahead are inspected. After two consecutive
repairs spanning over half the current stream beyond the edit, it rebuilds
the block control for the remaining edits. The switch charges a new scan
and discards opportunities for later short repairs.

For N bytes the initial work and state storage are O(N). Deleting d bytes,
inserting k bytes and repairing r more before convergence takes
O(1 + d + k + r) transition work. A length change can additionally move
O(N) bytes in each affected array. Every method stores all requested
answers. Long-lived state changes, large splices and very short jobs can
erase the benefit. The method requires bounded deterministic state, exact
additive totals and position-independent transitions. It cannot skip
materializing a requested full per-byte trace.

## Check

Run `python3 -B check.py` from this directory with Python 3.10 or later.
It checks both seeds against independent rules and covers empty inputs,
boundary crossings, order changes, full deletion, repeated insertions,
long propagation and retained replies.
