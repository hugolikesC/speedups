# Line endings in changing source code

`cases(seed)["source-newlines"]` returns `(scan, merge, documents)`. The list
holds 65 snapshots as `bytes`. Each shows a Python drawing module built from groups of
functions with different line endings. Edits change coordinate digits, wrap
or unwrap argument lists, replace single functions or larger sections, and
normalize line endings across the file. The seed controls coordinates, edit
locations, selection sizes and the endings of pasted code. Generation takes
time and space proportional to the total size of the snapshots.

Each CR or LF counts once, with CRLF counted as one terminator. An unterminated
last line adds zero. Other bytes have no special meaning. The empty input has
summary `None`. Every nonempty input has a tuple
`(count, starts_with_LF, ends_with_CR)`, even if the count is zero.

```python
from workload import merge, scan, special

engine = special(scan, merge)
assert merge(scan(b"x\r"), scan(b"\ny\rz\n")) == (3, False, False)
assert engine.apply(b"x\r\ny\rz\n") == (3, False, False)
assert engine.apply(b"x\r \ny\rz\n") == (4, False, False)
```

`scan` adds CR and LF counts and subtracts the number of CRLF pairs. It takes
linear time and constant extra space. `merge` treats `None` as the identity,
subtracts one for a pair across the join, and keeps the two outer flags.
Only one pair can cross a join, so merging takes constant time and space.

The specialist uses these semantics directly. It retains one snapshot and
its count. For a changed input it tries to verify a matching prefix and
suffix by exact byte comparison. Probes start at half the shorter length
and halve after each match, stopping before going below 1,024 bytes.
If the matching ends cover more than half the old snapshot, it
subtracts the old interior count and adds the new one. Both windows include
one unchanged neighbor where available on each side. This captures all pairs
affected by the edit, so contributions outside the windows cancel. Otherwise
it scans the new input, skipping probes if reuse is impossible under these
rules. Scattered edits can prevent reuse, and even equal
snapshots may require a full comparison. For old and new lengths `n` and `m`,
worst-case work is O(n + m) and temporary slices use O(min(n, m)) space.

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks cover all short sequences of CR, LF and NUL through length six,
arbitrary binary edits, and every revision for seeds 1 and 2.
