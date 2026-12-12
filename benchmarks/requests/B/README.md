# Reusing conditional queries after edits

Use `make(initial, count, compute)` from `candidate.py` on Python 3.10 or
later. Each `apply(edits, requests)` updates the inputs and returns a tuple
in request order, including duplicates. The engine learns dependencies
from calls to `read` and `ask`. Only requested results and their dependencies
need to be checked.

```python
from candidate import make

def quote(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return read(1) + 1
    if q == 2:
        return ask(read(2))
    return 100 + ask(2)

engine = make((4, 7, 0), 4, quote)
assert engine.apply({}, (3,)) == (108,)
assert engine.apply({2: 1}, (3,)) == (108,)
assert engine.apply({0: 99}, ()) == ()
assert engine.apply({1: 9}, (3, 2, 3)) == (110, 10, 110)
```

In the second call, question 2 switches from question 0 to question 1.
Both return 8. The engine keeps the answer to question 3 and updates its
dependency information. That update is essential for the final call.

## Skipping a whole subtree

A question stores a mask of the inputs it read directly and a second mask
covering all reads below it, including its own. It also records when its
answer was last checked and when its value last changed. An epoch advances
only after a real edit reaches a nonempty request. Empty requests apply the
edits immediately and accumulate their mask for the next demand.

How can a question last checked a long time ago tell which inputs changed?
Each input bucket has a latest edit stamp. The engine stores these stamps
by bit position. For example, one Python integer contains the low bit of
every stamp. To find all stamps greater than `s` in parallel, start with a
zero mask and process positions from low to high. For each zero bit of `s`,
OR in the corresponding plane. For each one bit, AND with the plane.
Equal bits preserve the previous comparison. A higher differing bit
decides the result. The engine computes this mask once per distinct old
stamp in the current epoch. The latest edit mask is already available.

If the changed mask misses the question's entire dependency mask, every
previous observation still holds. The engine skips all descendants. A hit
on direct inputs triggers a fresh evaluation. Otherwise the engine checks
children in first-call order and stops at the first output stamp newer
than the parent's last check. A change and later reversion can cause
extra work. With direct inputs and all earlier replies unchanged, the
next child must still be reachable. Following an unordered set of old
branches could instead descend an arbitrarily long chain of stale traces.

A fresh evaluation replaces the trace even when the answer stays equal.
Equality stops the value change from propagating. A parent that keeps its
value still merges the current child masks. Because each question is
settled once per epoch and every visited child is live, the number of
`compute` calls per frame cannot exceed fresh evaluation with per-frame
memoization. The extra bookkeeping still costs time.

## Costs and boundaries

- There are at most 1,024 mask bits. Higher input indices reuse buckets
  modulo 1,024. Collisions can cause extra checks or recomputations.
- Updating stamp planes or deriving one unseen comparison mask takes work
  proportional to the bit length of the epoch. A mask hit can require
  walking the entire requested subgraph. Cheap queries, rapidly changing
  branches or dense edits can favor fresh evaluation.
- Storage includes input and question tables, one answer and trace per
  reached question, current edges, and the stamp data. No sequence of
  frames or prior answers is retained.
- Use deterministic, pure computations over plain integers of magnitude
  at most `10**18`, strings, bytes and `None`. Types are compared before
  values. Each question may ask only smaller question IDs. The supported
  live depth is 24. All changing data must come through `read` or `ask`.

Run `python3 -B -bb check.py`. The checks cover interleaved engines, reused
edit dictionaries, equal-output branch changes, all triples of binary
states for a two-way switch, 24 live levels, colliding input buckets and
a chain of 1,300 stale branches with live depth at most three.
