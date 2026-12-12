"""Read the regular .py files of one SHA-1 Git tree, reusing the prior scan."""

from binascii import hexlify


def parse(body: bytes) -> list[tuple[bytes, str, bytes]]:
    """Select immediate directories and regular .py entries in Git body order."""
    entries = []
    pos = 0
    while pos < len(body):
        space = body.index(b" ", pos)
        end = body.index(b"\0", space + 1)
        mode = int(body[pos:space], 8) & 0o170000  # Keep only the file type.
        name = body[space + 1:end]
        pos = end + 21  # NUL and the 20 raw bytes of a SHA-1 object name.
        if pos > len(body) or not name or b"/" in name or name in (b".", b".."):
            raise ValueError("truncated Git tree entry or invalid name")
        if mode == 0o040000:
            kind = "tree"
        elif mode == 0o100000 and name.endswith(b".py"):
            kind = "blob"
        else:
            continue  # In particular, skip symlinks and submodule commits.
        entries.append((name, kind, hexlify(body[end + 1:pos])))
    return entries


def _split(body):
    # Cache direct edges separately so a tree hit never has to scan its files
    # merely to find children. Only the current root also caches a flat map.
    dirs, files = [], []
    for name, kind, oid in parse(body):
        if kind == "tree":
            dirs.append((name + b"/", oid))
        else:
            files.append((name, oid))
    return dirs, files, None


def _flatten(root, trees):
    flat = {}
    parts = []
    active = {}
    empty = set()
    stack = [(b"", root)]
    while stack:
        part, oid = stack.pop()
        if part is None:  # Return from a directory.
            if active.pop(oid) == len(flat):
                empty.add(oid)
            parts.pop()
        elif oid not in empty:
            if oid in active:
                raise ValueError("cycle in tree responses")
            active[oid] = len(flat)
            parts.append(part)
            dirs, files, _ = trees[oid]
            if files:
                prefix = b"".join(parts)
                for name, blob in files:
                    flat[prefix + name] = blob
            stack.append((None, oid))
            stack.extend(dirs)
    return flat


def advance(root_id: bytes, old: dict, read_many) -> tuple[dict[bytes, bytes], dict, dict]:
    """Return a fresh path map, opaque next cache and integer tree-read counters."""
    prior = old.get(root_id)
    if prior is not None and prior[2] is not None:
        return prior[2].copy(), old.copy(), dict(trees_read=0, tree_bytes=0, trees_held=len(old))

    new = {root_id: None}
    frontier = [root_id]
    count = size = 0
    while frontier:
        missing = [oid for oid in frontier if oid not in old]
        if missing:
            count += len(missing)
            for oid, body in zip(missing, read_many(missing), strict=True):
                new[oid] = _split(body)
                size += len(body)

        following = []
        for oid in frontier:
            if new[oid] is None:
                node = old[oid]
                new[oid] = node if node[2] is None else (node[0], node[1], None)
            for _, child in new[oid][0]:
                if child not in new:
                    new[child] = None
                    following.append(child)
        frontier = following

    flat = _flatten(root_id, new)
    dirs, files, _ = new[root_id]
    new[root_id] = dirs, files, flat.copy()
    return flat, new, dict(trees_read=count, tree_bytes=size, trees_held=len(new))
