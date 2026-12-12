# Full Git history reference

From this directory, run the offline self-check with Python 3.10+ and
Git 2.29+.

```sh
python3 -B check.py
```

The check builds a disposable bare repository with generated objects.
It never reads the checkout's history or needs a remote. It covers
empty revisions, repeated and reordered commits, a rename and deletion,
an executable, identical blobs under different names, an invalid Python
file and filenames containing tabs, newlines and non-UTF-8 bytes. It
also checks that symlinks, submodules and uppercase `.PY` paths are skipped.

## Interface

Call `reference(root, commits, job)` from [reference.py](reference.py).
Supply the root of a trusted local SHA-1 Git repository, a list of full
40-hex commit IDs and either `"lines"` or `"structure"`. All objects must
already be present. An empty list returns `[]`. Repeats and arbitrary
commit order are supported. A tag, tree or blob ID is rejected.

The outer list follows the input order. Each snapshot is a list of
`[path_hex, result]` entries sorted by raw path bytes. Decode a name with
`bytes.fromhex(path_hex)`. Every regular file ending in the exact bytes
`.py` is included, with Git modes `100644` and `100755`. Nested tuples in
the result become lists, so a JSON round trip preserves the result.

The reference uses [History](../../git_history.py) to read trees and
stream blob bytes, and [evaluate](../../incremental.py) in full mode to
run the named check on each path at every requested commit. It labels
snapshots by position, with no requirement that commits be consecutive
or even related. It performs no checkouts and never imports or executes
the inspected sources. The complete report is materialized in memory.
Use the same interpreter for structure comparisons because Python's
parser and syntax diagnostics can vary across releases.
