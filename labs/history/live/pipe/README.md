# One local Git process for a stream of requests

[Reader](reader.py) keeps a single `git cat-file --batch` process open
while its caller discovers more objects to read. It needs Python 3.10+
and a trusted local SHA-1 repository with the required objects present.
The repository can be bare. The reader disables replacement objects,
network protocols, lazy fetching and optional locks. It never checks out,
imports or runs archived files.

```python
from pathlib import Path
from reader import Reader


def tree_bytes(root: Path, commit_hex: str) -> bytes:
    with Reader(root) as src:
        tree_id = src.root_tree(commit_hex.encode("ascii"))
        tree, = src.read_many([tree_id], "tree")
        return tree
```

IDs are 40 lowercase ASCII hex bytes. `root_tree` reads one commit and
extracts its first tree header. `read_many(ids, kind)` accepts a list of
IDs and either `"tree"` or `"blob"`. It returns a list of raw Git bodies in
request order, including duplicates. An empty list sends no requests.
The example reads two objects with one Git process. Keep the context
open around more calls when processing a stream. Use a single caller
per reader.

- `calls` counts Git processes started. `requests` counts object IDs
  sent, including duplicates and any pending replies in a failed group.
  Both accumulate if a reader is reopened.
- The reader validates the IDs before sending a list. It checks each
  response header, ID, type, payload length and trailing newline, then
  recomputes the SHA-1 over the canonical Git object header and body.
  Missing objects and malformed replies abort the stream. Open a new
  context to resume. Normal exit checks EOF and Git's exit status.
- A request line takes 41 bytes. Each group fits in the pipe's atomic
  write bound, capped at 64 IDs. Where that bound is unavailable the
  reader sends one ID at a time. It drains all replies before sending
  another group. This avoids blocking on a long request list while Git
  waits for space to write a large reply. The returned bodies still need
  memory proportional to their combined size. The reader caches no data.

## Check offline

From this directory, run `python3 -B check.py` with Git 2.29+.
The checks generate objects in a temporary bare repository and exercise
duplicate IDs, empty and binary blobs, bad frames, missing objects,
wrong types, cleanup on exceptions and 8,194 requests with 2 MiB replies
at both ends of the list. The long-list check uses a subprocess timeout
to catch a deadlock.
