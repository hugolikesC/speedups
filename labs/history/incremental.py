"""Exact path maps for pure checks on immutable blobs across snapshots."""

import ast
from typing import NamedTuple

PLANS = ("full", "memo", "diff_each", "diff")


def lines(data):
    """Count bytes, physical LF-delimited lines and tabs without decoding."""
    return len(data), data.count(b"\n") + int(bool(data) and data[-1] != 10), data.count(b"\t")


def structure(data):
    """Parse Python without importing or executing it. Return a top-level outline."""
    try:
        tree = ast.parse(data, filename="<blob>")
    except SyntaxError as exc:
        return "syntax", exc.msg, exc.lineno, exc.offset
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    outline = tuple((type(node).__name__, node.name, node.lineno)
                    for node in tree.body if isinstance(node, definitions))
    return "ok", len(tree.body), outline


class Report(NamedTuple):
    snapshots: dict
    stats: dict


def evaluate(source, check, plan):
    """Return {revision: {path: value}}. Equality concerns mappings, not key order.

    Source revisions are unique and chronological. tree(rev) gives path -> blob ID.
    changes(revs, batched) gives successive edits with None indicating deletion.
    blobs(ids) yields payloads in the requested order, preserving duplicates.
    The result of check(bytes) is immutable and independent of path and revision.
    """
    if plan not in PLANS:
        raise ValueError(plan)
    revs = source.revisions()
    if not revs or len(set(revs)) != len(revs):
        raise ValueError("Expected nonempty, distinct revision labels")
    delta = plan in ("diff", "diff_each")
    if delta:
        tables = [source.tree(revs[0]), *source.changes(revs, plan == "diff")]
    else:
        tables = [source.tree(rev) for rev in revs]
    if len(tables) != len(revs):
        raise ValueError("Missing revision data")

    names = (oid for table in tables for oid in table.values() if oid is not None)
    ids = list(names) if plan == "full" else list(dict.fromkeys(names))
    work = 0
    values = []
    for payload in source.blobs(ids):
        work += len(payload)
        values.append(check(payload))
    if len(values) != len(ids):
        raise ValueError("Incorrect number of blobs")

    snapshots = {}
    if plan == "full":
        results = iter(values)
        for rev, table in zip(revs, tables):
            snapshots[rev] = {path: next(results) for path in table}
    else:
        cache = dict(zip(ids, values))
        current = {}
        for rev, table in zip(revs, tables):
            if not delta:
                snapshots[rev] = {path: cache[oid] for path, oid in table.items()}
                continue
            for path, oid in table.items():
                if oid is None:
                    del current[path]
                else:
                    current[path] = cache[oid]
            snapshots[rev] = current.copy()
    stats = dict(paths=sum(map(len, snapshots.values())), entries=sum(map(len, tables)),
                 checks=len(values), payload_bytes=work, git_calls=source.calls)
    return Report(snapshots, stats)
