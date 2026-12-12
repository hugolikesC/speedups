"""Compile a fixed directory catalog from the first of several Git snapshots."""

from binascii import hexlify
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess


def _listing(root, commit):
    if type(commit) is not str or not re.fullmatch("[a-f0-9]{40}", commit):
        raise ValueError("expected a full lowercase SHA-1 commit ID")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    command = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false",
               "ls-tree", "-r", "-z", "--full-tree", "--abbrev=40", commit]
    raw = subprocess.check_output(command, env=env)
    if raw and not raw.endswith(b"\0"):
        raise ValueError("truncated tree listing")
    return raw


def _files(raw):
    files = {}
    for record in raw.split(b"\0")[:-1]:
        header, path = record.split(b"\t", 1)
        mode, kind, oid = header.split()
        if kind == b"blob" and mode in (b"100644", b"100755"):
            if not re.fullmatch(rb"[a-f0-9]{40}", oid):
                raise ValueError("expected a SHA-1 object ID")
            files[path] = mode, oid
    return files


def _watchpoints(files):
    dirs = {b""}
    for name in files:
        parent = name.rpartition(b"/")[0]
        while parent not in dirs:
            dirs.add(parent)
            parent = parent.rpartition(b"/")[0]
    return tuple(sorted(dirs))


def _inputs(files, slots):
    groups = [bytearray() for _ in slots]
    for path in sorted(files):
        parent = path.rpartition(b"/")[0]
        while parent not in slots:
            parent = parent.rpartition(b"/")[0]
        mode, oid = files[path]
        groups[slots[parent]].extend(path.hex().encode("ascii") + b"\t" + mode + b"\t" + oid + b"\n")
    return tuple(map(bytes, groups))


def _count(records, *subtotals):
    return records.count(b"\n") + sum(subtotals)


def _executables(records, *subtotals):
    return records.count(b"\t100755\t") + sum(subtotals)


def _fingerprint(folder):
    prefix = b"catalog-v1\0" + folder.hex().encode("ascii") + b"\0"

    def fingerprint(records, *children):
        h = sha256(prefix)
        h.update(records)
        h.update(b"\0")
        h.update(b"".join(children))
        return h.digest()

    return fingerprint


def _summary(folder):
    label = folder.hex()

    def summary(files, executable, digest):
        return f"{label}\t{files}\t{executable}\t{digest.hex()}"

    return summary


def _graph(slots):
    children = {folder: [] for folder in slots}
    for folder in slots:
        if folder:
            children[folder.rpartition(b"/")[0]].append(folder)

    nodes = []

    def add(fn, parents):
        index = len(slots) + len(nodes)
        nodes.append((fn, parents))
        return index

    # A proper prefix precedes every descendant in raw byte order.
    outputs = {}
    for folder in reversed(slots):
        local = slots[folder]
        branches = [outputs[d] for d in children[folder]]
        counts = add(_count, (local, *(child[0] for child in branches)))
        modes = add(_executables, (local, *(child[1] for child in branches)))
        digest = add(_fingerprint(folder), (local, *(child[2] for child in branches)))
        target = add(_summary(folder), (counts, modes, digest))
        outputs[folder] = counts, modes, digest, target
    return tuple(nodes), tuple(outputs[d][3] for d in slots)


def _reference(raw, folders):
    """Re-enumerate all files. Count ancestor memberships directly, with no graph."""
    totals = {d: [0, 0] for d in folders}
    local = {d: [] for d in folders}
    branches = {d: [] for d in folders}
    for record in raw.split(b"\0")[:-1]:
        if not record.startswith((b"100644 blob ", b"100755 blob ")):
            continue
        head, _, path = record.partition(b"\t")
        mode, oid = head[:6], head[12:]
        parts = path.split(b"/")
        owner = b""
        for depth in range(len(parts)):
            ancestor = b"/".join(parts[:depth])
            if ancestor not in totals:
                break
            totals[ancestor][0] += 1
            totals[ancestor][1] += int(mode == b"100755")
            owner = ancestor
        line = b"\t".join((hexlify(path), mode, oid)) + b"\n"
        local[owner].append(line)

    replies = {}
    for folder in reversed(folders):
        manifest = b"".join(sorted(local[folder]))
        hashes = b"".join(digest for _, digest in sorted(branches[folder]))
        payload = b"\0".join((b"catalog-v1", hexlify(folder), manifest, hashes))
        digest = sha256(payload).digest()
        if folder:
            parent = b"/".join(folder.split(b"/")[:-1])
            branches[parent].append((folder, digest))
        files, modes = totals[folder]
        replies[folder] = "%s\t%d\t%d\t%s" % (folder.hex(), files, modes, digest.hex())
    return tuple(replies[d] for d in folders)


def build(root: Path, ids: list[str]) -> tuple[tuple, list[tuple]]:
    """Return (initial, nodes, targets, frames) and full per-commit answers."""
    commits = iter(ids)
    try:
        first = next(commits)
    except StopIteration:
        raise ValueError("a first commit is required to fix the directory schema") from None
    root = Path(root).resolve()
    raw = _listing(root, first)
    files = _files(raw)
    folders = _watchpoints(files)
    slots = {folder: i for i, folder in enumerate(folders)}
    initial = _inputs(files, slots)
    del files
    nodes, targets = _graph(slots)
    frames = [{}]
    answers = [_reference(raw, folders)]
    previous = initial
    for commit in commits:
        raw = _listing(root, commit)
        current = _inputs(_files(raw), slots)
        frames.append({i: data for i, data in enumerate(current) if data != previous[i]})
        answers.append(_reference(raw, folders))
        previous = current
    return (initial, nodes, targets, frames), answers
