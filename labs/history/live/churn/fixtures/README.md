# Controlled file size and churn

`make.py` creates a new local bare SHA-1 repository with eight linear
commits on `refs/heads/main`. It does not use a checkout, a remote or an
existing repository. Use Python 3.10+ and a recent Git with SHA-1,
`--initial-branch` and fast-import support.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from make import create

with TemporaryDirectory() as scratch:
    path = Path(scratch) / "history.git"
    commits = create(path, size=4096, width=1)
    assert len(commits) == 8
    # Inspect the local repository here, before the temporary directory closes.
```

Supply a path that does not exist. The function returns full lowercase
commit ID strings from oldest to newest. It refuses existing destinations,
including empty directories. A failed import can leave a partial directory
for inspection. Use a fresh destination for each new run.

## Exact history

Choose a byte size of 4,096, 131,072 or 1,048,576 and an edit width of 1
or 32. Revision numbers `r` run from 0 to 7. All commits contain the same
32 regular files, mode `100644`. File indices `i` run from 0 to 31 with
paths given by `f"group_{i // 4:02d}/module_{i:02d}.py"`. Every folder
contains four files. The first commit writes all files. Each later commit
replaces all files for width 32, or just file `i = 4 * r` for width 1.
Unedited files retain their previous bytes.

At each write the entire source is the following ASCII byte string, also
valid UTF-8. The producer streams the parts separately.

```python
prefix = (f"VALUE = {32 * r + i}\n\n\n"
          f"def function_{i:02d}_v{r}():\n    return VALUE\n\n#").encode("ascii")
module = prefix + b"x" * (size - len(prefix) - 4 - r) + b"\n" * (4 + r)
```

The function starts on line 4. There are exactly `10 + r` LF bytes, zero
tabs and exactly `size` bytes per file. Each edit changes both the function
name and the line count while preserving the lengths of the identifier and
the decimal count. A stale answer is visible in either job. Every write
has a new value and a new function name, giving 39 distinct blobs at
width 1 and 256 at width 32.

Both author and committer are `Fixture <fixture@example.invalid>` with
timestamp `1700000000 + r` in UTC (`+0000`). Commit messages are
`f"Fixture {r}\n"`. One `git fast-import --quiet --depth=0 --date-format=raw`
process takes inline file packets and commit marks 1 through 8. The
generator reuses one padding buffer the size of a single file. The most
demanding case writes 256 MiB of raw source through the pipe.

These are highly compressible fixtures. Padding grows the number of bytes
without growing the number of definitions. The test exercises transfer,
scanning and reuse under controlled edits. It does not represent the range
of parsing costs or pack layouts of real projects.

## Independent check

Run `python3 -B check.py` here. The tests use only 4,096-byte files in
temporary repositories. They reconstruct each complete snapshot from the
last edit of each path, parse its modules, hash the blob, tree and commit
objects independently and compare all returned IDs. They also check Git
object integrity, deterministic recreation, refusal of existing paths and
isolation from inherited Git object locations.
