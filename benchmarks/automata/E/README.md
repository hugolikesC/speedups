# Editing a weighted byte scanner

This editor keeps the final state and signed score of a complete document.
Each byte contributes a cost from its source state and moves to the next
state. Every document starts in state zero with score zero.

## Example

Count occurrences of `ab`. The state records whether the last byte was `a`.

```python
from engine import make

def step(data, state):
    total = 0
    for byte in data:
        if state and byte == 98:
            total += 1
        state = int(byte == 97)
    return state, total

def scan(data):
    return step(data, 0), step(data, 1)

def merge(left, right):
    return tuple((right[q][0], c + right[q][1]) for q, c in left)

doc = make(b"aba", scan, merge, step, 2)
assert doc.value() == (1, 1)
assert doc.replace(3, 3, b"b") == (0, 2)
assert doc.replace(1, 3, b"") == (0, 1)
```

Use 1 to 16 states, plain bytes and valid half-open ranges in the current
document. Supply consistent callbacks with the signatures above. Each
answer is an immutable pair of integers.

## Transformations on demand

A page or branch has one slot for each possible entry state. A filled slot
holds the exit and score contribution for that interval. A branch follows
its children in order, passing the exit to the next child and adding the
scores. It caches this one row. Projecting onto the requested state avoids
a full merge at every ancestor.

A page steps its first entry once. On a second distinct entry, it scans the
first 16 bytes from all states. If the known row ends at state `z` with
score `c`, and its header reaches `m` at cost `a`, the remaining bytes take
`m` to `z` at cost `c - a`. Every header ending at `m` shares this suffix.
Each additional distinct header exit needs at most one suffix step.

Edits install fresh pages. Adjacent equal pages can safely share rows.
When a parent and its changed child each had only one row, the parent
necessarily used the child's sole entry. If that entry still gives the
same exit, only the score difference propagates. Otherwise the affected
parent drops all its rows, including any inactive ones. With one state,
small edits can subtract the removed score and add the inserted score.
A complete table can absorb a short edge insertion with one scan and one
ordered merge when the inserted length times the state count is at most
half the old page length.

## Work and limits

- Pages target 1,024 bytes and hold 512 to 2,048 bytes in the tree. Branches
  have three to eight children, with two also allowed at the root. Splits
  spread children evenly. Short boundary nodes pool with a neighbor.
- Reading an answer costs constant time. A local change with cached
  siblings takes logarithmic navigation and a bounded page update.
  A new entry state can still traverse the entire suffix. Insertions
  process new pages and large deletions also release discarded nodes.
- For a page version of length `B` and `n` states, count one unit per byte
  stepped and `n` per byte scanned. With header length `h = 16` and `d`
  distinct header exits, the bound is
  `B + n*h + (d-1)*(B-h) <= n*B + h`. This charges any removed bytes
  stepped for a one-state update to the new version. Copies, merges,
  rebuilding and separate flat scans are outside that bound.
- A tree with `L` pages and `N` bytes takes `O(N + n*L)` storage. No edit
  history is kept. All links point downward. A rebuild may temporarily
  hold both versions.
- Small inputs start flat. Whole rewrites keep the tree if matching end
  pages cover at least half of both versions. Otherwise a nonempty rewrite
  takes one direct step from zero and stays flat. The next partial edit
  of a large flat document can copy and process the whole result. Cheap
  direct scanners and frequent broad changes can favor full rescans.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare
interleaved binary edits with a table walker, exercise converging and
distinct states, count callback calls and check saved answers and release.
