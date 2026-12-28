# Reusing a byte scanner by incoming state

An edit can change the state entering every later piece of a document.
When a state returns, the editor can reuse work from earlier visits to the
same bytes. It returns the final state and **whole document score** after
each replacement.

## Example

This two-state scanner counts adjacent pairs of lowercase `a`, including
overlapping pairs. State 1 means the preceding byte was an `a`. Run in this
directory with Python 3.10 or later.

```python
from engine import make

def step(data, state):
    score = 0
    for byte in data:
        current = int(byte == 97)
        score += state * current
        state = current
    return state, score

def scan(data):
    return tuple(step(data, q) for q in range(2))

def merge(left, right):
    return tuple((right[q][0], z + right[q][1]) for q, z in left)

e = make(b"baa", scan, merge, step, 2)
assert e.value() == (1, 1)
assert e.replace(1, 1, b"a") == (1, 2)
assert e.replace(2, 3, b"\0") == (1, 0)
assert e.replace(0, 4, b"") == (0, 0)
```

Use plain bytes, 1 to 16 states and valid current byte offsets with an
exclusive stop. Each byte adds the signed cost for its source state and
moves to a new state. Every document starts at state 0 with score 0.
`step(data, q)` returns the exit state and score starting at `q` with zero
score. The API accepts the corresponding all-state `scan` and ordered
`merge` callbacks. This implementation calls only `step`, positionally.

## Where the work goes

Two stacks hold pieces on either side of the last edit. Each piece
remembers its first incoming state and result. A second state opens an
indexed table. Equal neighboring pieces can share bytes and this table,
but their positions have separate summaries.

* The left stack stores actual cumulative answers through each piece.
* A right entry maps an incoming state to the answer **from there to the
  end** with zero initial score. Moving the cut left converts a prefix
  into one such entry without a scan. If the old prefix immediately
  before the piece ended at `(q, z)` and the whole answer was `(t, Z)`,
  entering that suffix at `q` produces `(t, Z - z)`.
* Moving the cut right uses local transitions and drops the crossed
  suffix entries. A change anywhere inside a suffix invalidates that
  suffix, even if the current state and score happen to stay equal.

After scanning the edited range, the editor follows right-hand pieces
until the first cached suffix for the incoming state. Earlier scores
cannot influence later transitions. Adding the saved delta gives the
exact answer. Subtracting each visited prefix score from the new total
fills the missed entries for subsequent visits. Each unchanged piece
needs at most one local transition per state over its lifetime.

A repeated field replacement or successive typing isolates a smaller
range inside the active piece. The editor keeps the bytes and prefix
answer before it and a separate memo for the following bytes. Appends
extend a local buffer. Moving elsewhere reassembles the piece without
scanning it again.

## Bounds and tradeoffs

At rebuild, `R = max(16384, document length)` and `g = 4 * isqrt(R)`.
Pieces target `2g` bytes and range from `g` to `4g` except for a smaller
single piece. Structural edits rebuild beyond four times `R`, or below
a quarter of `R` if above the floor. Local edits can change only one
bounded piece between these checks. Thus for current length `N` there
are `m = O(1 + sqrt(N))` pieces.

Construction sends at most `N` bytes to the scanner. Storage is
`O(N + m * states)` with no revision history. Scores and offsets use
Python integers. `value()` is constant time. A jump can move all `m`
pieces. An ordinary splice handles the inserted bytes, a bounded number
of boundary pieces and any suffix misses. A previously unseen state can
require scanning to the end. A rebuild or broad rewrite can cost a full
pass. Cheap direct scans can beat the bookkeeping.

## Check

Run `python3 -B check.py` here or pass the script path from elsewhere.
The checks compare against fresh table walks, including interleaved
instances, signed extremes, state convergence, edits preserving one
active answer while changing other states, and release after disposal.

One diagnostic cycles a leading selector through 16 states over 64
versions of 9,216 bytes. Eight distinct unchanged blocks require 128
local transitions. A reset in the third reduces this to `3 * 16 + 5 = 53`.
Including setup, the two cases respectively use 208 calls on 149,550
bytes and 133 calls on 72,750 bytes. The 64 direct scans would receive
589,824 bytes. From selector 18 onward each edit sends just the new byte
to `step`. These are callback counts and volumes, with no time measurements.
