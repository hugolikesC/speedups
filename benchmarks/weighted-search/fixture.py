"""Build an offline weighted-search fixture from a pinned, public Git tree."""
from __future__ import annotations

import argparse
from fnmatch import fnmatchcase
from hashlib import sha1, sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import subprocess


HERE = Path(__file__).resolve().parent
PLAN_SHA256 = "4288912c311668d426000a6f37de9b78475941f6ae8536de3ae0ed7688b9d301"
FIXTURE_SHA256 = "8e6c649b279f503da90af14a576d7e7f056f06fb1adaa3d314458bd06264fe06"


def _read(filename, digest):
    raw = (HERE / filename).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"unexpected digest for {filename}")
    return json.loads(raw)


def declaration():
    """Read the original query and order definitions."""
    return _read("plan.json", PLAN_SHA256)


def load():
    """Read the archived results without a checkout or Git executable."""
    return _read("fixture.json", FIXTURE_SHA256)


def _git(repo, *args, stdin=b""):
    return subprocess.run(
        ["git", "--no-optional-locks", "--no-replace-objects", "-C", os.fspath(repo), *args],
        input=stdin, check=True, stdout=subprocess.PIPE,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"),
    ).stdout


def _inventory(repo, plan):
    listing = _git(repo, "ls-tree", "-r", "-l", "-z", plan["commit"], "--", *plan["roots"])
    rows = []
    for item in listing.split(b"\0"):
        if not item:
            continue
        header, path = item.decode("utf-8").split("\t", 1)
        mode, kind, oid, size = header.split()
        if (mode in ("100644", "100755") and kind == "blob"
                and PurePosixPath(path).suffix in plan["suffixes"]):
            rows.append([path, int(size), oid])
    rows.sort()
    frozen = plan["inventory"]
    digest = sha256(json.dumps(rows, separators=(",", ":")).encode("ascii")).hexdigest()
    if (digest != frozen["sha256"] or len(rows) != frozen["blocks"]
            or sum(r[1] for r in rows) != frozen["bytes"]):
        raise ValueError("tree inventory differs from the declaration")
    return [{"path": path, "bytes": size, "offset": 0, "blob": oid}
            for path, size, oid in rows]


def _orders(blocks, plan):
    paths = [b["path"] for b in blocks]
    sizes = [b["bytes"] for b in blocks]
    ranks = []
    counts = dict.fromkeys(plan["roots"], 0)
    for path in paths:
        root, = (p for p in counts if path.startswith(p + "/"))
        ranks.append(counts[root])
        counts[root] += 1

    def preferred(path, spec):
        return (any(fnmatchcase(path, p) for p in spec["include"])
                and not any(fnmatchcase(path, p) for p in spec.get("exclude", ())))

    orders = {}
    for name, spec in plan["orders"].items():
        mode = spec["sort"]
        if mode == "path":
            keys = paths
        elif mode == "bytes":
            keys = sizes
        elif mode == "-bytes":
            keys = [-x for x in sizes]
        elif mode == "component_rank":
            keys = ranks
        elif mode == "preferred":
            keys = [not preferred(p, spec) for p in paths]
        else:
            raise ValueError(f"unknown order {mode}")
        # Input block IDs already follow path order, so stable sorting breaks ties.
        orders[name] = sorted(range(len(paths)), key=keys.__getitem__)
    return orders


def _match(blocks, probes, batch):
    """Consume Git's binary batch framing without decoding file contents."""
    source = BytesIO(batch)
    queries = [dict(q, hits=[]) for q in probes]
    needles = [q["pattern"].encode("utf-8") for q in probes]
    for i, block in enumerate(blocks):
        size, oid = block["bytes"], block["blob"]
        if source.readline() != f"{oid} blob {size}\n".encode("ascii"):
            raise ValueError("unexpected blob header")
        blob = source.read(size)
        frame = f"blob {size}\0".encode("ascii")
        if (len(blob) != size or source.read(1) != b"\n"
                or sha1(frame + blob, usedforsecurity=False).hexdigest() != oid):
            raise ValueError("invalid blob body")
        for needle, query in zip(needles, queries):
            if needle in blob:
                query["hits"].append(i)
    if source.read(1):
        raise ValueError("unexpected trailing Git output")
    return queries


def build(repo):
    """Return the complete JSON-ready fixture using a local Git checkout."""
    plan = declaration()
    blocks = _inventory(repo, plan)
    orders = _orders(blocks, plan)
    request = "".join(b["blob"] + "\n" for b in blocks).encode("ascii")
    batch = _git(repo, "cat-file", "--batch", stdin=request)
    return {
        "commit": plan["commit"],
        "blocks": blocks,
        "costs": [b["bytes"] for b in blocks],
        "orders": orders,
        "queries": _match(blocks, plan["queries"], batch),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="local Git repository with the declared commit")
    print(json.dumps(build(parser.parse_args().repo), indent=2))
