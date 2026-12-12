# Checking complete scalar reports

`audit.validate(sample)` checks one report stream and its writer. It returns a list of independently computed reference bytes after two successful replays. It uses only the Python 3.10+ standard library.

```python
from audit import validate

replies = validate((names, frames, writer_factory))
```

## Data contract

Supply a plain tuple of three fields.

* `names` is a plain tuple of distinct plain strings in input order.
* `frames` is a plain list of plain tuples. Each tuple has one value per label in the same order. Values are `None`, exact `str`, or exact `int` from `-10**18` through `10**18`. This excludes booleans and subclasses.
* `writer_factory(names)` returns a fresh object with an `encode(values)` method. Each call must immediately return the entire reply as plain `bytes`.

| Quantity | Allowed |
| --- | --- |
| Labels | 4–800 |
| Frames | 40–200 |
| Labels times frames | 1,000–30,000 |
| Each label or string value | At most 2,048 Unicode code points |
| All replies for one pass | Strictly under 4,194,304 bytes |

The count bounds apply together. Five labels and 200 frames reach the smallest slot count. At 40 frames, 750 labels reach the largest. Every occurrence of a repeated line counts toward the byte budget, including its final newline.

## Reference and replay

For each frame the reference uses the following expression.

```python
rows = sorted(zip(names, values))
wire = (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        + "\n").encode("ascii")
```

Names are distinct and sorted as Python strings before JSON escaping. A single `"\U00010000"` and the two code points in `"\ud800\udc00"` are distinct names with identical JSON escapes. Both rows must survive. Comparing exact bytes also catches altered whitespace, escape spelling, type substitutions and missing newlines.

The validator checks the entire case and its byte budget before constructing either writer. The first writer runs from the first frame to the last. The second factory call must return a different object, which receives the same sequence from the beginning. Each writer gets only the names and one value tuple at a time. The validator checks each answer immediately and rechecks retained replies at the end.

The names, value tuples and their contents are immutable. The validator snapshots the outer list and checks its length and frame identities after each construction and encode call. This detects replacement of a frame by an equal copy through an outside alias. It cannot see a write undone before a check, prove independence of hidden state, detect every form of lookahead, or establish correctness on untested schema values.

Data errors raise `TypeError` or `ValueError`. Writer failures and observable mutations raise `AssertionError`. A byte mismatch identifies the writer run, zero-based frame and zero-based byte offset. The validator sorts each frame, scans the frame list at every call and retains the reference and both output histories. Use it outside timing measurements.

## Standalone checks

Run `python3 -B -bb -W error check.py` from this directory or pass the script path from another working directory. The tests include a hand-written wire, local synthetic data for seeds 1 and 2, a writer that formats individual fields, and deliberate failures on both replays. Boundary fixtures produce exactly one byte below, at and one byte above 4 MiB.
