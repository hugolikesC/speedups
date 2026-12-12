# Updating a directory catalog after a commit

A release tool publishes a file count, an executable count and a content
fingerprint for every monitored directory. A change to a file deep in
one package can affect the package and its ancestors while leaving the
other branches intact. This workload translates that calculation into
a fixed directed acyclic graph.

## Use

With Python 3.10+ and Git, supply a trusted local SHA-1 repository (bare
or checkout) and a nonempty sequence of full lowercase commit IDs. They
may repeat or jump between branches. From this directory, the following
Python code prepares inputs for a graph evaluator with a `make` function.

```python
from catalog import build

case, expected_outputs = build(root, ids)
initial, nodes, targets, frames = case
worker = make(initial, nodes, targets)
for changes, expected in zip(frames, expected_outputs, strict=True):
    assert worker.apply(changes) == expected
```

The first frame is `{}`. Each later frame is an exact dictionary of
replacement input bytes indexed from zero. Equal consecutive catalogs
give empty edits. Always return the complete tuple of target values.
The builder reads Git metadata only, with lazy fetching and replacement
objects disabled. It neither checks out files nor imports their contents.

## What stays fixed

The watchpoints are the root and all ancestors of regular files in the
first commit. A file qualifies in modes `100644` and `100755`, regardless
of extension. Symlinks and gitlinks are excluded. A path is an opaque
byte string, with `/` separating components. Every copy counts even when
several paths have the same blob ID.

Inputs and targets follow raw byte order of watchpoint paths, beginning
with the empty root path. The graph is completely specified before the
next commit is requested. No watchpoint is removed when a directory
empties. A new directory is covered by its nearest watched ancestor,
without creating a new output. An empty initial tree yields just the root.
Rebuild the graph if a different set of watchpoints is required.

Each regular file goes into the input of its deepest watched ancestor.
An input is a sequence of records in raw full-path order. Each line
contains the lowercase path hex, six-digit mode and 40-digit blob hex,
separated by tabs and terminated with LF. The encoding preserves tabs,
newlines, non-UTF-8 names and the distinction between a move and a copy.
An edit is detected by comparing **all bytes** of each input. Neither
a fingerprint match nor an aggregate count can suppress a replacement.

## Four calculations per watchpoint

1. Count local records and add the direct child file counts.
2. Count local executable records and add the child executable counts.
3. Compute SHA-256 of four fields joined with a single NUL byte between
   fields. The fields are ASCII `catalog-v1`, lowercase directory path
   hex, the local input and the concatenation of raw 32-byte child
   digests in ascending raw directory path order.
4. Return a string containing the directory path hex, subtree file count,
   subtree executable count and lowercase SHA-256 hex, separated by tabs.
   The root summary starts with a tab. Counts are decimal.

Each parent reads the three child aggregates, with separate dependencies
for counts and digests. The digest commits to the fixed hierarchy and
selected path records. Compare fingerprints only under the same schema.
The inventory trusts Git's object identities and does not independently
hash file contents. A digest alone cannot reconstruct the underlying manifest.

## Scope of a speed comparison

The builder uses `git ls-tree` on **every** requested snapshot. It sorts
paths, assigns records to inputs and derives exact changes before the
calculation workload begins. It separately reparses each listing to
produce the full expected output. This reference counts each file in
each watched ancestor directly and folds the directory fingerprints
without invoking any graph callback.

A comparison on the returned case measures graph construction by the
evaluator and processing supplied edits. Git access, edit discovery,
record encoding and generation of expected answers are upstream costs.
Timing that comparison alone cannot establish a faster Git scan.
Large new directories folded into one old input increase the size of
a replacement. Many edits can affect nearly every branch. Even sparse
changes require delivery of every summary. The builder retains all
frames and reference answers, whereas the graph itself needs no history
of previous revisions.

Run `python3 -B check.py` for isolated tests using a temporary bare
repository (Git 2.29+). They cover byte names, repeated IDs, mode-only
changes, duplicate content, moves, disappearing watchpoints, empty states,
restoration, ignored types and inputs over 4 KiB. A deliberate constant
digest verifies that changing a blob still produces an edit.
