# A cursor for weighted byte scanners

Run `python3 -B check.py` with Python 3.10 or newer. The check locates the engine
next to itself, so the script can also be invoked by path from another directory.
It interleaves independent editors, compares every answer to a new byte walk
and checks retained answers after destruction. On CPython it also checks
immediate release of the editor and scanner by weak reference.

## Example

From this directory, count runs of X. The state records whether the last byte
was X. Each byte contributes one point if it begins a run.

```python
from engine import make

def step(data, state):
    score = 0
    for byte in data:
        new = int(byte == 88)
        score += new * (1 - state)
        state = new
    return state, score

def scan(data):
    return tuple(step(data, s) for s in range(2))

def merge(left, right):
    return tuple((right[t][0], c + right[t][1]) for t, c in left)

editor = make(b"XX..X", scan, merge, step, 2)
assert editor.value() == (1, 2)
assert editor.replace(2, 4, b"X") == (1, 1)
assert editor.replace(0, 4, b"") == (0, 0)
```

The contract assumes valid sequential byte offsets, bytes, deterministic
callbacks and 1 to 16 states. Each step starts with score zero. Charge the cost
for the source state before advancing. The editor starts in state zero and uses
Python integer sums, including for negative scores. Only `step` is needed.

## Reuse and invalidation

A byte window sits between two stacks of immutable byte blocks. A left block
records the cumulative state and score immediately before it. Both stacks
memoize local transitions by entry state. A right block additionally caches the
transformation from its start through the entire remaining document.

On an edit, keep the unchanged left checkpoint, remove covered blocks and
reassemble only the surviving edge fragments and inserted bytes. Nearby edits
narrow a large window around the insertion end. A repeated small replacement
can isolate its own bytes. Appending within the window steps just the addition.
With one state, small internal edits can subtract the removed contribution and
add the new one.

After scanning the window, use its exit state as the suffix key. On a miss,
walk until reaching a known suffix row or the end. Subtract each recorded
running cost from the completed cost to fill the missing suffix rows. All such
rows imply known local rows along their paths. Moving right can therefore
advance via existing local rows. Moving left seeds each new right block from
the previous full answer minus the score at the old boundary, keeping its
final state. This uses the original path through unchanged bytes and needs
no invertibility. Only blocks whose following bytes are unchanged retain
suffix rows. Dropped records hold no links back to the editor.

## Costs and limits

Initialization steps exactly the initial length once. A query returns the
current immutable tuple in constant time. For N document bytes, m frozen
blocks and S states, storage is O(N + m S). Frozen blocks span 64 to 4096
bytes, usually about 2048. The window holds at most 4096 bytes. Tiny windows
join a neighbor on a distant move, splitting once if needed.

An edit with d inserted bytes copies O(d + 4096) bytes. In addition to scanner
work, it visits crossed and discarded blocks, creates new blocks and visits
missing suffix rows. New tables take O(S) each. Pending suffix repairs take
one temporary record per visited miss. A stable local rewrite with a warm
suffix can require only one scan of the small window. A previously unseen
entry state can require the whole suffix. Each unchanged frozen block needs
at most one local scan per entry state over its lifetime. Repartitioning
creates new blocks and resets that bound. Distant jumps can take linear work
in the number of blocks even when no frozen bytes need scanning. Small inputs,
large replacements and very cheap callbacks can favor direct scanning.
