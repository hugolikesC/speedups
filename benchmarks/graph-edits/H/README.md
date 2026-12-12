# Full replay after a graph edit

`audit.py` is a standalone reference for a fixed graph of pure Python functions. It computes every node on every frame, so a cached implementation can be checked against complete answers without sharing its update logic. Python 3.10 or newer is sufficient. There are no third-party dependencies.

```python
from audit import validate

case = (
    (8, 3),
    ((max, (1, 0)), (lambda x: x + 4, (2,))),
    (3, 2, 0, 3),
    [{}, {0: 2}, {}],
)
assert validate(case) == [(12, 8, 8, 12), (7, 3, 2, 7), (7, 3, 2, 7)]
```

## Input and output

Pass a plain tuple `(initial, nodes, targets, frames)`. The first three fields are plain tuples. The last is a nonempty plain list of plain dictionaries starting with `{}`.

* The `m` inputs have indices from zero through `m - 1`. Each dictionary replaces the listed inputs before evaluation. Omitted inputs keep their previous values. Replacing a value with itself is legal and `None` is a value.
* Each entry in `nodes` is a plain pair `(fn, parents)`. At zero-based position `j`, the new index is `m + j`. Every index in the plain tuple `parents` must be smaller than the new index. The oracle calls `fn` once with one positional argument per parent in order. Repeated parents supply repeated arguments. An empty tuple gives a call with no arguments.
* All indices are nonnegative plain integers. Input values, replacements and every node result must be `None`, exact `str` or `bytes`, or exact `int` in the range `-2**63` through `2**63 - 1`. This excludes booleans and subclasses. Any input or node can be a target. Empty targets, duplicate targets and unused nodes are legal.
* `validate(case)` returns a list of complete tuples in frame order. Each tuple follows target order. The oracle reads edits one frame at a time, leaves caller data untouched and keeps no state between calls.

Wrong types raise `TypeError`. Invalid sizes, indices, integer ranges and first frames raise `ValueError`. A callback exception is chained to a `ValueError` identifying the frame and node. Earlier frames may already have run when a bad edit is detected. Use trusted, total, deterministic functions that depend only on their argument values and types. The oracle cannot establish these properties.

## Optional workload bounds

`validate_workload(case)` performs the same replay with additional checks. It requires 10–600 inputs, 200–3,000 nodes, 1–160 targets, 36–160 frames and 20,000–120,000 node calls in total. Each individual payload must occupy fewer than 4,096 bytes. Bytes count directly. For text the convention is UTF-8 with `surrogatepass`. This measures content, excluding Python object overhead. It does not assess reachability, callback cost, or how representative a workload is.

## Cost and checks

Each frame copies all inputs, visits all nodes and parent references, and gathers all targets. Add the work of applying edits, running the callbacks and, in bounded mode, measuring text. Working space covers one frame of values and the largest argument tuple. Returning every answer also retains one tuple per frame and its referenced values.

Run `python3 -B -bb -W error check.py` in this directory. The tests check exact call traces, arbitrary callback reuse, empty graphs, a 3,000-node chain, a 1,024-argument call, type changes, malformed cases and workload boundaries. For two synthetic graphs they also expand each affine operation into coefficients of the original inputs modulo 1,009. Evaluating those expressions independently supplies an expected value for every node after every edit.
