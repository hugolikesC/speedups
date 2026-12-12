# Replaying nested questions

`audit.py` computes a reference reply for every frame using Python 3.10+ and the standard library. The application supplies only its current inputs, the number of questions and a function. Each frame starts with a fresh memo, so the reference can check an implementation that reuses work across frames.

```python
from audit import validate

def compute(q, read, ask):
    if q == 0:
        return read(0) * 2
    if q == 1:
        return read(1) + 1
    return ask(read(2))

frames = [({}, (2,)), ({0: 6}, ()), ({2: 1}, (2, 0, 2)), ({2: 0}, (2,))]
sample = ((2, 7, 0), 3, compute, frames)
assert validate(sample) == [(4,), (), (8, 12, 8), (12,)]
```

## What gets checked

Both `validate(sample)` and `validate_workload(sample)` return a list of exact tuples. The plain tuple `sample` contains `(initial, count, compute, frames)`. Supply a plain tuple of inputs, a nonnegative plain integer question count, a callable and a plain list of frame pairs.

* Each pair is a plain tuple `(edits, requests)`. Every replacement in the plain dictionary `edits` takes effect before the first question. Empty requests still commit edits. The first frame can replace values. Each reply preserves the order and duplicates of the plain request tuple.
* All indices are plain nonnegative integers. Edits and `read(i)` address existing inputs. Requests are below `count`. Each `ask(p)` from question `q` requires `p < q`, even on a memo hit.
* Inputs, replacements and every reached answer must be exact `int` in the inclusive range `-10**18` to `10**18`, exact `str`, exact `bytes` or `None`. Booleans and subclasses are excluded. `None` is an ordinary value.
* The general validator allows zero inputs, questions or frames. Invalid types raise `TypeError`. Invalid bounds, shapes, paths and failing callbacks raise `ValueError`. The validator assumes trusted, deterministic functions that use only their arguments, treat equal values interchangeably and never retain `read` or `ask`. It checks the observed paths. Unrequested, unreachable questions never run.

## Depth with cached descendants

Each memo entry holds the answer and the longest active path starting at that question. A leaf has height one. A parent has height one plus the maximum height of any child it actually asked, including children whose answers it discarded. A repeated child still contributes its entire height. Siblings do not add to one another.

Every edge points to a smaller question number. Induction on that number gives the same answers and heights as expanding the live calls without memoization. All inputs stay fixed during a frame, so the same conditional branches run. A miss stops before a 25th nested call. A hit must satisfy `active ancestors + cached height <= 24`. For a chain ending at zero, asking 23 and then 24 fails just as asking 24 first does. Replacing the memo at the next frame lets a path change even if every answer stays equal.

## Additional workload limits

Only `validate_workload` enforces the following inclusive bounds.

| Quantity | Allowed |
| --- | --- |
| Input slots | 60–800 |
| Possible questions | 150–2,000 |
| Frames | 60–160 |
| Requests per frame | 0–200 |
| Total requests | 2,000–20,000 |
| Each string or byte sequence | Up to 2,048 characters or bytes, measured with `len` |

Request counts include repeated top-level IDs. Nested calls affect the number of reached questions separately. The target of 12,000–120,000 distinct frame and question pairs is advisory.

## Cost and checks

Each reached question runs once per frame. With ordinary dictionary costs, replay work is linear in inputs, frames, edits, requests and actual function work including reads and asks. Beyond the returned history, storage covers the current inputs, one frame of reached answers and heights, and at most 24 nested calls. No table is allocated for unused question numbers.

Run `python3 -B -bb -W error check.py` here or give the script path from another directory. One test expands 30 conditional formulas in ascending order for all 64 assignments of six binary inputs. It checks eight request sequences per assignment and then replays all 64 states with only the changed inputs. Other tests cover exact execution traces, mixed strings and bytes, cached paths of 24 and 25 calls, invalid accesses, payload endpoints and workloads on both sides of the advisory range.
