# Independent answers for changing Git snapshots

Use [reference.py](reference.py) with a local, generated bare repository
and its ordered list of eight full lowercase SHA-1 commit IDs.

```python
from reference import reference

expected = reference(root, ids, size=4096, width=1)
first_outline = expected["structure"][0]
first_counts = expected["lines"][0]
```

Both keys contain eight byte strings. Each is one compact JSON array plus
a final LF. Each entry is a pair of the hex-encoded path and its answer,
in raw path order. Counts describe bytes, LF-delimited lines and tabs.
Outlines contain the number of top-level statements and the kind, name
and line of each top-level class, function or async function. Syntax errors
are encoded with the parser's message and location. Use the same interpreter
as the worker when comparing parser output.

The reference requires 32 distinct regular Python files under eight
directories, each exactly 4,096, 131,072 or 1,048,576 bytes as specified.
Every transition must keep the same paths and replace exactly one or
32 blobs according to `width`. An edited blob must be new across the whole
sequence. The supplied order defines the transitions. The check makes
no assumptions about which path changes or how the generator names a
function.

For every commit the reference reads a fresh recursive `git ls-tree`
listing and invokes `git cat-file --batch` once for the commit and all
32 files. It reconstructs Git tree IDs from the listing and verifies
the root against the commit. It rehashes every commit and blob with its
canonical Git object header. It streams one source body at a time, computes
both jobs afresh and retains the encoded answers. It never imports or
executes archived code. It shares no evaluation or reader code with the
measured worker.

## Offline self-check

From this directory, run `python3 -B check.py` with Python 3.10+ and
Git 2.29+. The tests use disposable bare repositories and 4 KiB files.
They compare every encoded answer at both edit widths against expectations
built from the fixture, including Unicode names, a non-UTF-8 path and a
missing final newline. They also check rejection of a revert, a renamed
file, incorrect parameters and an object digest mismatch.
