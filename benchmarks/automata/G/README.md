# Auditing editable finite-state scanners

Use Python 3.10+ with the standard library. Run the standalone self-test
from this directory or give Python the full path to `check.py`.

```sh
python3 -I -B -S -bb -W error check.py
```

For a small example, try the included step-only control from this directory.

```python
from audit import exercise
from check import Direct

counts = exercise(Direct)
print(counts["edits"], counts["replies"])  # 853 1697
```

Pass your own `make(initial, scan, merge, step, states)` to `exercise`.
It returns an integer count dictionary or raises `AssertionError` with
the failing case. Each engine receives bytes and positional callbacks.
`step(data, start_state)` starts with score zero. `scan(data)` returns
one such pair per possible start state. `merge(left, right)` combines
these summaries in document order. Each byte charge fits signed 32 bits.
The engine must provide `value()` and `replace(start, stop, data)`. Replacements
use half-open byte offsets in the current document. Every reply must be
a plain pair of integers giving final state and total score.

## Independent checks

A bytearray receives each edit by slice assignment. The reference starts
in state zero, adds the charge in the source state's row, then follows
the transition. The callbacks instead use byte-indexed pairs. If a left
summary maps state `s` to `(t, x)` and the right maps `t` to `(u, y)`,
their composition maps `s` to `(u, x+y)`.

- For every state count from 1 to 16, an Euler circuit visits each
  source-state and byte pair exactly once. Reset bytes connect all states.
  Other bytes permute them. Each state has 256 incoming and 256 outgoing
  edges. The 34,816 visited cells are checked directly in the self-test.
- One scanner uses `t` to toggle state, `x` to charge the current state,
  `r` to reset it and `.` to do nothing. Both `tt` and `..` have the same
  effect from every start state. Inserting `x` in the middle gives `txt`
  a score of one and `.x.` a score of zero from state zero. Other edits
  move reset points and shift a repeated prefix by one byte.
- Interleaved instances use both shared callbacks and unrelated tables on
  identical bytes. The tests include empty starts, repeated reads, edits
  without intervening reads, arbitrary binary bytes and large offsets.
- Two odd scores beyond the consecutive integer range of binary64 exercise
  both signs. The negative case keeps one byte of the previous document.
  A separate callback check uses 32 doublings to verify score bounds at
  a virtual length of 2³² bytes. Engine inputs peak at 4,194,306 bytes.

## Cost and limits

One pass uses 31 engines, 853 replacements and 844 reads. It retains all
1,697 replies and checks them again after release. Initial and post-edit
documents total 10,936,806 bytes. Reference scanning is linear in this sum.
Reference space scales with the live documents, tables and saved replies.
For `n` states and `m` bytes, `step` costs `O(m+1)`, `scan` costs
`O(n(m+1))` and `merge` costs `O(n)`. The engine chooses how to use them.

The self-test runs three complete controls and a cached interleaving check.
It rejects 36 deliberate faults on GIL CPython. Two lifetime controls and
28 final-owner callback checks depend on prompt reference counting there.
Weak references cannot detect every retained copy or prove a space bound.
The audit does not impose a cache strategy, invocation count or speed target.
