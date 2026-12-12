# Checking edits from input to JSON

`audit.py` provides a full replay oracle and a checker for a direct implementation. Both use only the Python 3.10+ standard library. They run outside timed work.

```python
from audit import validate, exercise

expected = validate(case)
observed = exercise(case, direct)
```

Each call returns a list of ordinary `bytes`, one complete reply per frame. Use either call independently. `exercise` computes its own reference once before constructing the implementation.

## Case contract

Pass a plain tuple `(initial, nodes, targets, names, frames)`. Its first four fields are plain tuples. The last is a plain list of plain dictionaries beginning with `{}`.

| Quantity | Inclusive range |
| --- | --- |
| Input slots | 30–1,200 |
| Calculation nodes | 150–2,600 |
| Targets and paired names | 32–180 |
| Frames | 70–160 |
| Nodes times frames | 20,000–160,000 |

All bounds apply together. For example, with 70 frames, 2,285 nodes give 159,950 evaluations and 2,286 would exceed the total limit.

* Indices are nonnegative plain integers. For `m` inputs, an edit can replace any slot below `m`. A frame leaves unmentioned slots unchanged. Equal replacements are legal. `None` is a value.
* A node at position `j` is a plain pair `(fn, parents)`. Every index in the plain tuple `parents` must be below `m + j`. After applying all replacements, the oracle starts with a fresh copy of the inputs. It calls each function once in node order, passing one positional argument per parent in the given order, and appends the result at `m + j`. This includes empty parent tuples, repeated indices, unused nodes and unchanged frames.
* Every input, replacement and intermediate result must be `None`, an exact `str`, or an exact `int` from `-10**18` through `10**18`. Booleans, subclasses, bytes and floats are invalid.
* Each target can refer to any input or node. Repeated targets are legal. Pair each one with a distinct plain string in `names`. The oracle sorts the pairs by their original Python names before escaping them. It uses `json.dumps` with `ensure_ascii=True`, `separators=(",", ":")` and `allow_nan=False`, appends one newline and encodes as ASCII.

The oracle keeps both rows when two distinct Python names produce identical JSON escapes. For example, the single character `"\U00010000"` sorts after `"\ue000"`, while the two surrogate code points in `"\ud800\udc00"` sort before it. Converting the decoded rows to a dictionary would lose one of the two entries.

Invalid types raise `TypeError`. Invalid lengths, indices, numeric ranges, duplicate names and a nonempty first frame raise `ValueError`. Callback exceptions are chained to a `ValueError` with the frame and slot. A late invalid edit can be found after earlier frames have run.

## Checking a direct implementation

`exercise(case, direct)` calls `direct(initial, names)` once and gives its `.apply` method one fresh plain edit dictionary per frame. All other supplied inputs are deeply immutable. It compares the type and exact bytes of every reply, including the final newline. An incorrect byte reports the zero-based frame and first differing byte offset. An exception from `.apply`, a wrong answer or an observed edit mutation raises `AssertionError`. Constructor exceptions propagate.

Each call checks every dictionary exposed so far against the original ordered key and value identities. This detects delayed writes, key reordering and substitutions such as `True` for `1`. Copies protect the caller's dictionaries. The checker also verifies the original frame list and dictionaries at the end. It cannot observe writes that leave exactly the same objects in the same order at each check, or retention alone.

Full replay pays for every node call and parent reference plus sorting, encoding and storing each reply. The direct check also keeps both sets of replies and snapshots of the edits. With `F` frames and `E` total edit entries, repeated mutation checks cost at most `O(F² + F E)`. The checker assumes trusted, pure graph functions. It cannot establish general determinism, realistic callback cost, moderate payload size or the absence of hidden caching.

## Standalone tests

Run `python3 -B -bb -W error check.py` in this directory or pass the path to `check.py` from any working directory. The tests include hand-written wire bytes for Unicode and control characters, arithmetic call traces, a deep chain, exact bounds and invalid unused results. Deliberately broken implementations exercise stale replies, last-frame truncation, wrong result types, reordered keys and delayed mutation.
