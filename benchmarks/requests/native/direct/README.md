# Checked native direct control

This optional C11 extension implements the checked `NestedQueries` calculation
protocol with **no input dependency tracking**. Use it to separate the
cost of dispatch and memoization from the effect of reusing unaffected
answers. It never reads ahead.

## Local build

Use a GIL-enabled CPython 3.10–3.15 on macOS or Linux, matching development
headers and a C11 compiler. Build separately for each interpreter. From
this directory run

```sh
python3 -I -B -S -bb -X dev check.py
python3 -B build.py /path/to/new-or-empty-directory
```

The first command builds into temporary storage. Pass `--requests` followed
by the trusted public `benchmarks/requests` directory to run G's differential
audit and release probe plus the independent verification suite. The second
command prints an absolute extension path. Its helper follows the public
native rows build script. Only load trusted builds. With the chosen output
directory on your import path, use

```python
from _fastqueries import make

def quote(q, read, ask):
    return read(q) if q < 3 else ask(ask(2))

engine = make((700, 700, 0), 4, quote)
assert engine.apply({}, (3, 3)) == (700, 700)
assert engine.apply({2: 1}, ()) == ()
assert engine.apply({1: 810}, (3, 0, 3)) == (810, 700, 810)
engine.clear()
assert engine.apply({}, (3,)) == (810,)
```

## What the control pays for

- `make(initial, count, compute)` validates a plain tuple, a nonnegative
  integer count and a callable. Inputs and answers must be plain integers
  in [−10¹⁸, 10¹⁸], strings, bytes or `None`. Booleans and subclasses are
  excluded. Question and input indices must be plain in-range integers.
- `apply(edits, requests)` validates an exact dict and tuple, staging edits
  and root indices before changing anything. While the memo is populated,
  equal replacements preserve it. The first true change discards every
  answer, even when the affected slot has never been read. Subsequent edits
  need no equality check. An empty request still commits the edits.
- Each miss calls the supplied Python function with two checked, callable
  objects. A completed answer occupies one indexed slot. A separate list
  holds exactly the occupied indices. Both a full flush and `clear()` visit
  only populated slots, retaining the allocated storage. No scan over all
  possible questions is needed. `clear()` preserves inputs.
- A child must have a smaller ID. A leaf has height one and each parent
  keeps one plus the largest child height. Thus the path through any
  requested child has length equal to the active depth plus that child's
  height, even on a hit. Lengths greater than 24 raise `ValueError`.
- Invalid batches preserve inputs and answers. On computation failure,
  edits stay committed but the entire memo is dropped. The next call can
  retry. The engine rejects reentry and callback use outside an active
  computation. Read and ask errors caught inside the calculation cause
  failure even if the calculation returns a scalar.
- The engine owns its inputs, populated results, compute callable and two
  callbacks. The callbacks borrow the engine and detach before destruction.
  Engine-owned Python references participate in cyclic collection. Output
  tuples receive their own strong references after all calculations succeed.

Use one caller per engine. The computation must be pure and deterministic,
must not retain callbacks and must not mutate any arguments. Callback
objects are shared across invocations. The engine cannot establish purity
or detect a stored callback invoked in another active calculation on the
same engine and thread. There is no unchecked mode.

For `N` inputs and `Q` possible questions, persistent storage is linear in
`N + Q` plus scalar contents. On a typical 64-bit build the memo, occupied
indices and heights together use 17 bytes per possible question. Additional
batch storage is linear in edits and requests. If `L` entries are live, a
change costs O(`L`) for eviction plus the work needed by the new requests.
Each reachable question runs at most once per uninterrupted state. An
unrelated edit can force all of them to run again. Include setup, batch
validation, callbacks, complete results and engine release in comparisons.
The Python function itself still executes in Python.
