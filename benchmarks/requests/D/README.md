# Reusing answers across changing questions

An application can ask different questions after every edit. Each question
can choose its next read or subquestion based on answers so far. The engine
learns the inputs that mattered during evaluation. It needs no declared
graph, fixed output list or application-supplied versions.

```python
from candidate import make

def compute(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return read(1) + 1
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
assert engine.apply({}, (2,)) == (4,)
assert engine.apply({0: 6}, ()) == ()
assert engine.apply({2: 1}, (2, 0, 2)) == (8, 12, 8)
assert engine.apply({2: 0}, (2,)) == (12,)
```

Python 3.10 or later suffices. Supply an initial tuple, the number of
questions and a pure deterministic callback. Each `apply` installs all input
replacements from a dictionary before answering a tuple of question numbers.
The returned tuple includes duplicates in request order. Every `ask(p)` must
target a smaller question number. Live paths have at most 24 calls. Values
are exact integers of absolute value at most `10**18`, strings, bytes or
`None`. Booleans are excluded. Callbacks must treat equal values of the same
type interchangeably and must never retain the accessors. Use one caller
per instance. The implementation assumes valid inputs.

## Flatten each executed path

A read sets the bit for its input. A nested call contributes its full input
mask to its parent, even on a cache hit. A miss saves the outer mask, starts
a fresh mask, then unions the completed mask into the outer one. Both the
mask and the answer are replaced even when a branch change leaves the same
scalar result. Top-level hits skip this union. No links to historical child
calls are traversed.

Answers computed together share a group with a single mask of all inputs
changed since that group began. Empty request frames install writes and
accumulate their bits until the next demand. Edits entirely outside observed
reads can be ignored for invalidation. Type checks precede equality checks.

A disjoint answer mask and group mask certify a hit. If a repeat evaluation
diverged, consider its first different observation. A direct read would
have to involve a changed input. A different child answer would require
a changed transitive read by induction on the question number. Either
would have set an intersecting bit. This also covers conditional paths
whose other branches have stayed dormant. After 1,024 input slots, bit
positions repeat modulo 1,024. Collisions can cause extra evaluations
and cannot hide an actual change.

## Bound the work

Let C be the number of cached questions. Updating G groups takes O(G)
bounded-width mask unions. Once the group limit is reached, one O(C) pass
moves unaffected answers to a fresh group. Stale cells lose their answers
and receive an all-ones edit mask. Their old read masks are nonempty, so
they must miss on next use. The first limit is 24 groups. Subsequent limits
are the larger of 16 and the integer square root of C. For a stable cache
size the amortized bookkeeping is O(√C) per relevant invalidation, plus
the edits, requests and actual computations. Storage includes one current
cell per encountered question. A direct table is used through 16,384
possible questions and a sparse dictionary beyond that.

A second mode avoids tracing during sustained churn. Two consecutive
relevant invalidations must each touch at least a quarter of input bit
positions and intersect at least 60% of a sample of stored traces. The
sample takes every `max(1, C // 32)`th cell. The engine then discards the
traces and memoizes only within an unchanged input state. A nonempty change
to fewer than a quarter of the slots restarts tracing with an empty cache.
The switch affects cost only. No untraced result becomes a traced hit.

## Checks and limits

Run `python3 -B -bb check.py`. The independent reference starts a new memo
on every frame. Tests cover equal-answer branch switches, shared children,
very large IDs, empty frames, the full depth bound and object lifetimes.
In the instrumented example, 64 requested roots initially require 192 calls.
Changing one input needs four calls. Repeating that write needs zero.

Tracing costs memory and adds work to each miss. A change to a widely read
slot can invalidate many expensive paths even if the answers stay equal.
On cheap callbacks, cold starts, broad edits or few reuses, a fresh memo
can be faster. The density thresholds are performance heuristics.
