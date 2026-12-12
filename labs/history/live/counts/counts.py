"""Offline work oracle for one-generation reuse over SHA-1 Git snapshots."""

import os
from pathlib import Path
import re
import subprocess


def _reader(root):
    root = Path(root).resolve()
    command = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def read(*args, data=b""):
        return subprocess.run([*command, *args], input=data, env=env,
                              stdout=subprocess.PIPE, check=True).stdout

    return read


def _snapshot(read, commit):
    # -t prints subtrees but omits the root. Also verify this is a commit
    # itself, rather than a tag or tree that peels to the same contents.
    pair = read("rev-list", "--max-count=1", "--no-commit-header", "--format=%H%x20%T",
                commit, "--").split()
    if len(pair) != 2 or pair[0] != commit.encode("ascii"):
        raise ValueError("expected one exact commit ID")
    root = pair[1]
    trees = {root}
    sizes = {}
    paths = 0
    records = read("ls-tree", "-r", "-t", "-l", "-z", "--full-tree", "--abbrev=40",
                   root.decode("ascii")).split(b"\0")
    if records.pop():
        raise ValueError("truncated tree listing")
    for entry in records:
        header, path = entry.split(b"\t", 1)
        mode, kind, oid, size = header.split()
        if kind == b"tree":
            trees.add(oid)
        elif kind == b"blob" and mode in (b"100644", b"100755") and path.endswith(b".py"):
            paths += 1
            sizes[oid] = int(size)
    return paths, sizes, trees


def _tree_bytes(read, added):
    if not added:
        return 0
    ids = sorted(added)
    lines = read("cat-file", "--batch-check", data=b"\n".join(ids) + b"\n").splitlines()
    total = 0
    for oid, line in zip(ids, lines, strict=True):
        name, kind, size = line.split()
        if name != oid or kind != b"tree":
            raise ValueError("unexpected tree object")
        total += int(size)
    return total


def expected(root: Path, ids: list[str]) -> list[dict]:
    """One integer counter dictionary per supplied commit, starting empty.

    The full listing is a reference calculation. Reported work describes a
    reader that remembers just the preceding snapshot's distinct objects.
    """
    if any(type(c) is not str or not re.fullmatch("[0-9a-f]{40}", c) for c in ids):
        raise ValueError("expected full lowercase SHA-1 commit IDs")
    read = _reader(root)
    previous_blobs, previous_trees = set(), set()
    rows = []
    for commit in ids:
        paths, sizes, trees = _snapshot(read, commit)
        new_blobs = sizes.keys() - previous_blobs
        new_trees = trees - previous_trees
        rows.append(dict(paths=paths, checks=len(new_blobs),
                         payload_bytes=sum(sizes[b] for b in new_blobs),
                         trees_read=len(new_trees), tree_bytes=_tree_bytes(read, new_trees),
                         trees_held=len(trees)))
        previous_blobs, previous_trees = set(sizes), trees
    return rows
