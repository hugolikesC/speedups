# Check nested queries when dependencies change

Run the self-check from the repository root with Python 3.10+.

```sh
python3 -B -bb benchmarks/requests/verification/review.py
```

The [review](review.py) generates its own deterministic inputs. It reads
no study cases or recordings. Importing it defines `check(make)` without
loading an implementation. To check one trusted Python file that exports
`make(initial, count, compute)`, supply the path explicitly.

```sh
python3 -B -bb benchmarks/requests/verification/review.py path/to/engine.py
```

The engine receives edits and an ordered tuple of question numbers in
each `apply(edits, requests)` call. The reference applies all changes to
a separate list and recursively recomputes every requested occurrence
from scratch, including repeated child questions. It checks the exact
tuple type and every scalar's type before comparing values. This also
works under `-bb`, which makes accidental comparisons between bytes and
text an error.

## Why an unchanged answer can matter

Question 3 asks question 0 which branch to use, then asks question 1
or 2. Initially both branches return `None`. Switching the driver from 0
to 1 leaves the answer unchanged, but subsequent changes to input 2
now matter. The deliberately defective engine keeps its old input set
when a recomputation ties. It misses the next update to `b"x"` and
must fail on zero-based frame 2. The self-check then runs a correct
control that caches answers within each frame only.

## Coverage

- Two engines share a calculation object and initial inputs. They take
  turns processing the frames in opposite orders. The caller reuses one
  edits dictionary, checks that it was left intact, then clears it after
  each call. Earlier replies are checked again at the end.
- A switch visits every ordered pair of 18 small branch states. Later
  questions use a child's answer or type to choose another dependency.
- Nine layered programs use unhashable callable objects. They switch
  paths, update several levels at once, make repeated reads and asks,
  and reactivate an edited branch after 37 intervening frames.
- Moving stopping points allow all edges from 68 down to 1 to appear
  across frames. Each actual path visits at most 23 positive questions
  plus driver 0. Another case reaches 24 levels with no inputs.
- Cases include zero questions, empty requests containing edits, unused
  inputs, duplicate requests, both integer limits, nulls, bytes, Unicode
  and distinct strings with identical ASCII JSON escapes.

A passing run checks 4,008 frames and 16,482 ordered answers. A mismatch
identifies the case, engine and frame using zero-based indices. These
finite checks exercise the public result contract. They do not establish
a memory bound, count skipped work or measure speed.
