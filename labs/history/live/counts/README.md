# Expected object counts for a stream of Git snapshots

`counts.expected(root, ids)` returns one dictionary of six integer counters
per commit. Pass a `pathlib.Path` to the root of a trusted local SHA-1
repository (bare or working tree), and a list of full lowercase commit
IDs. Commits can arrive in any order, including repeats. An empty list
returns no records. Each call starts cold.

The oracle independently enumerates every snapshot. It asks `git rev-list`
for the exact commit and its root tree, then reads the complete NUL-framed
listing from `git ls-tree -r -t -l -z --full-tree`. Paths remain bytes.
Count each regular or executable file ending in lowercase `.py`, including
all copies. Exclude symlinks and gitlinks. Count every directory tree,
including the root and directories with no Python files. Deduplicate IDs
across all paths and depths within each object type.

| Counter | What it counts |
|---|---|
| `paths` | Current selected path occurrences |
| `checks` | Distinct current selected blob IDs absent from the previous selected set |
| `payload_bytes` | Sum of the sizes of those newly required blobs |
| `trees_read` | Distinct current tree IDs absent from the previous tree set |
| `tree_bytes` | Sum of the sizes of those newly required tree objects |
| `trees_held` | All distinct tree IDs in the current snapshot |

Blob sizes come from the listing. `git cat-file --batch-check` supplies
sizes of new trees. Both counters use uncompressed object body bytes,
excluding Git headers, metadata output and pack overhead. They describe
the expected work of a reader that remembers one generation. The oracle
itself performs a full listing even for an unchanged snapshot. Deleting
the last selected copy loses its result, so a later restoration needs a
new check. Moving a tree to another path, even to the root, preserves its
identity. An empty root still counts as one tree with zero body bytes.

No checkout or execution of archived source is required. Git uses local
objects only, with replacement objects, optional locks, external transports
and lazy fetching disabled. Missing objects or Git failures propagate.
The repository and its object identities must be trusted.

Run `python3 -B check.py` here with Python 3.10+ and Git 2.29+.
The tests build a temporary bare repository, derive raw tree lengths
from entry names, modes and binary SHA-1 lengths, and compare every
counter across eleven requests. They exercise nested duplicate subtrees,
non-UTF-8 and multiline names, removals, repeated and reordered commits,
restored content, excluded file types and empty trees.
