# One Git process for successive online tree differences

`Delta` returns the regular Python paths and blob IDs of a committed
tree. Supply the next commit only after the previous answer has arrived.
Each lookup returns a fresh dictionary. Both its keys and values are bytes.
A separate reader must fetch any required source bodies.

```python
from delta import Delta

with Delta(root) as src:
    first = src.tree(first_commit_bytes)
    second = src.tree(next_commit_bytes)
    assert src.calls == 1
```

Use full lowercase 40-hex SHA-1 commit IDs as ASCII bytes, a trusted
local bare repository or checkout with every required object, and one
sequential caller. Any order is allowed, including unrelated commits,
merges, reversals and repeats. `calls` counts successful Git launches
cumulatively. A context with no requests starts no process. A new
context starts with no previous snapshot.

## First answer and later answers

The first lookup starts `git diff-tree --stdin` with the SHA-1 empty
tree and the requested commit as its two command-line operands.
Git performs that comparison before reading stdin. No future revision
is needed. Starting this way also works when the first request is a
merge or has an ordinary parent whose files must be included.

Later requests supply `current previous` on one line of Git input. The
explicit previous ID replaces the actual parents for that comparison.
With `--always` Git emits the current ID even for an empty change set.
We check this header. The initial two-operand comparison has no header.

Git limits its comparison to the Python path pattern. It emits recursive
raw changes with full IDs, rename detection off and NUL field delimiters.
We select only paths ending in the exact bytes `.py` with new mode
`100644` or `100755`, removing paths whose old mode was selected but new
mode is excluded. This includes transitions between files, symlinks,
directories and gitlinks. A move is a deletion and an addition. Every
affected old ID is checked against the preceding map. The first comparison
enumerates all additions from the empty tree. The explicit old-to-new
edits then preserve equality with a complete listing by induction.

## Response framing and lifetime

Each request ends with a nonhex line `!delta-end!` that Git passes through
and flushes. We send that line alone on the initial call. The parser
recognizes it only between complete records, after a required commit
header if applicable. Every raw record consists of a colon-prefixed
header and a path, each terminated by NUL. A path beginning with the
marker, containing newlines, or split immediately after the marker
cannot end the response. The path stays opaque until its terminating NUL.

The request is shorter than a POSIX pipe's minimum atomic write size.
We write one request to an empty input pipe and drain the output before
sending another. The reader waits at most 30 seconds for each new block
by default. `Delta(root, timeout=seconds)` changes that idle limit and
the wait for normal exit. A read, framing or processing failure discards
the private map and closes the worker. Cancellation kills and reaps the
child even with an unread reply. The metadata path trusts Git and does
not verify object hashes. Git runs with external diff, text conversion,
replacement objects, optional locks, filesystem monitoring, network
transports and lazy fetching disabled.

This is a POSIX experiment. It relies on Git's combined command-line
and stdin behavior, explicit parent override and nonhex pass-through.
Check the installed Git before using it. Python retains one selected
path map and makes a copy for every reply. Git may also cache parsed
objects. The method saves repeated listings when edits are sparse.
It can still receive changes for every selected path on full replacement.

## Verify

Run `python3 -B check.py` here. Python 3.10+ and local Git with SHA-1
bare-repository support are required. The suite creates a small temporary
repository and compares each response against `git ls-tree`. It covers
all ordered pairs of eight revisions, a commit created after the first
reply, repeated requests, first requests at merges and empty trees,
unusual path bytes, mode and type changes,
a response exceeding pipe capacity, all split positions of a synthetic
frame, malformed framing, an interrupted read and an idle timeout. A
supervisor places the suite in a separate process group with a 40-second
deadline. No live history, archived code execution or timing data is used.
