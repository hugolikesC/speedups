# Incremental SHA-1 Git trees

An online reader can discover all regular Python paths without fetching
every tree body again. Supply a tree object ID for the current commit
and a batched reader. No checkout, subprocess or external package is
required by this module.

```python
from trees import advance

cache = {}
for root_id in tree_ids_in_request_order:
    flat, cache, stats = advance(root_id, cache, read_many)
    for path, blob_id in sorted(flat.items()):
        consume(path, blob_id)
```

## Contract

* IDs at the API boundary are 40 lowercase ASCII hex bytes. Pass the
  commit's root **tree** ID, never its commit ID. The helper targets
  SHA-1 repositories. It expects valid, trusted Git object data.
* `parse(body)` reads the raw contents of one tree. Exclude all framing
  such as the Git object header or the newline added by a batch protocol.
  Each entry contains an octal mode, a space, the raw name, NUL and a
  20-byte binary ID. The result is a list of `(name, kind, oid)` in body
  order. Kinds are the strings `"tree"` and `"blob"`. All directories and
  only regular files ending in the exact bytes `b".py"` are selected.
  Executable files count. Symlinks and submodule commits are skipped.
* `read_many(ids)` takes a nonempty list of tree IDs and returns a list
  of raw tree bodies in exactly that order. An empty body represents an
  empty tree. Raise on missing objects. The helper checks the reply count.
  Object type, ID, size and framing checks belong to the reader. This
  parser is not a Git integrity checker.
* `advance(root_id, old, read_many)` takes `{}` initially and returns
  `(flat, new, stats)`. Pass the opaque dictionary `new` unchanged to
  the next request and discard the previous one. The fresh, mutable
  dictionary `flat` maps raw relative paths to blob IDs. Distinct paths
  sharing an ID all remain present. Sort its items for ordered output.
* The integer counters `trees_read` and `tree_bytes` count requested
  bodies and their raw payload bytes for this call. `trees_held` counts
  distinct tree IDs reachable now, including the root and empty trees.
  Counters exclude blobs, protocol overhead and commit resolution.

## Work and limits

Discovery visits distinct trees breadth first. At most one batch is
needed per depth with missing objects. Each reachable ID absent from
the prior cache is read and parsed once. A moved directory can reuse
its contents. An ID absent for one generation is fetched again if it
returns. If the root stays the same, the reader copies the existing
maps with no read or traversal.

Only the current root retains a flat map. After a root change the helper
still follows all reachable tree edges and rebuilds the full path map.
An explicit stack visits a shared subtree at every relevant prefix.
Once a traversal emits no paths, other occurrences of that subtree can
be skipped. This works because selection depends on the entry type and
name alone. No recursion is needed. A tree with many matching paths
can still produce a large result even from very few distinct objects.
During a transition the old and new maps and a batch of bodies may
coexist in memory.

Run `python3 -B check.py` here with Python 3.10+. All fixtures are
synthetic. Checks include binary names and IDs, simultaneous aliases,
reparenting, eviction, empty trees, 1,600 nested directories, a shared
graph with no matches, reader failures and a generated comparison with
an independent uncached traversal.
