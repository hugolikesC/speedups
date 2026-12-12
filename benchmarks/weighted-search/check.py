"""Verify the frozen fixture offline. Optionally replay the original public Git data."""
from __future__ import annotations

import argparse
from fnmatch import fnmatchcase
from hashlib import sha1, sha256
from io import BytesIO
from itertools import accumulate
import json
from pathlib import Path
import tarfile

from baselines import evaluate
from fixture import _git, _match, build, declaration, load


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("expected malformed input to fail")


def verify_metadata(data):
    plan = declaration()
    require(plan["commit"] == data["commit"], "wrong revision")
    rows = [[b["path"], b["bytes"], b["blob"]] for b in data["blocks"]]
    paths = [row[0] for row in rows]
    inventory = plan["inventory"]
    digest = sha256(json.dumps(rows, separators=(",", ":")).encode("ascii")).hexdigest()
    require(inventory["sha256"] == digest and paths == sorted(set(paths)), "inventory")
    costs = data["costs"]
    require(len(rows) == inventory["blocks"] and sum(costs) == inventory["bytes"], "size")
    require(costs == [row[1] for row in rows] and min(costs) > 0, "cost vector")
    require(all(b["offset"] == 0 for b in data["blocks"]), "whole files")
    require(set(data["orders"]) == set(plan["orders"]), "order names")
    by_root = [[i for i, path in enumerate(paths) if path.startswith(root + "/")]
               for root in plan["roots"]]
    for name, spec in plan["orders"].items():
        ids = list(range(len(rows)))
        if spec["sort"] == "component_rank":
            expected = [i for rank in range(max(map(len, by_root)))
                        for i in sorted(group[rank] for group in by_root if rank < len(group))]
        elif spec["sort"] == "preferred":
            preferred = {i for i in ids if any(fnmatchcase(paths[i], pattern)
                         for pattern in spec["include"])}
            for pattern in spec.get("exclude", []):
                preferred.difference_update(i for i in ids if fnmatchcase(paths[i], pattern))
            expected = sorted(preferred) + sorted(set(ids) - preferred)
        elif spec["sort"] == "path":
            expected = ids
        else:
            expected = sorted(ids, key=costs.__getitem__, reverse=spec["sort"] == "-bytes")
        require(data["orders"][name] == expected, name)
    probes = [{k: v for k, v in q.items() if k != "hits"} for q in data["queries"]]
    require(probes == plan["queries"], "query definitions")
    for q in data["queries"]:
        hits = q["hits"]
        require(hits == sorted(set(hits)) and all(0 <= i < len(rows) for i in hits), q["name"])


def verify_scores(data):
    report = evaluate(data)
    costs = data["costs"]
    # Compute completion bytes for every position, then take the earliest
    # matching completion. This does not use the scoring loop's stop rule.
    for name, order in data["orders"].items():
        complete = dict(zip(order, accumulate(costs[i] for i in order)))
        amounts = [min((complete[i] for i in q["hits"]), default=sum(costs))
                   for q in data["queries"]]
        require(amounts == [r["by_order"][name] for r in report["queries"]], name)
        require(sum(amounts) == report["all"]["by_order"][name], name)
    for group, expected in (
        (report["all"], (32, 6, 23443775, 21325276, 16877801, [203197417, 8])),
        (report["families"]["native_shift"], (6, 2, 6556042, 6556042, 5724198, [64307391, 8])),
    ):
        keys = ("queries", "misses", "natural", "best", "best_per_query", "uniform_fraction")
        require(tuple(group[k] for k in keys) == expected, group)


def synthetic():
    probes = [{"name": str(k), "family": "demo", "pattern": term}
              for k, term in enumerate(("a ", "β", "missing", "A "))]
    blocks, frame = [], bytearray()
    for text in ("a ", "βabc", "a b"):
        blob = text.encode()
        n = len(blob)
        oid = sha1(f"blob {n}\0".encode() + blob, usedforsecurity=False).hexdigest()
        blocks.append({"bytes": n, "blob": oid})
        frame.extend(f"{oid} blob {n}\n".encode() + blob + b"\n")
    qs = _match(blocks, probes, frame)
    require([q["hits"] for q in qs] == [[0, 2], [1], [], []], "literal UTF-8 matching")
    rejects(_match, blocks, probes, frame[:-1])
    rejects(_match, blocks, probes, frame + b"x")
    frame[-2] ^= 1
    rejects(_match, blocks, probes, frame)
    data = {"costs": [2, 5, 3], "queries": qs,
            "orders": {"natural": [0, 1, 2], "reverse": [2, 1, 0]}}
    total = evaluate(data, [1, 2, 0])["all"]
    require(total["by_order"] == {"natural": 29, "reverse": 31}, "full-hit cost")
    require(total["uniform_fraction"] == [60, 2] and total["extra"] == 33, "extra order")
    require(total["best"] == total["best_per_query"] == 29, "baseline isolation")
    for bad in ([0, 1], [0, 1, 1], [-1, 0, 1], [True, 0, 2]):
        rejects(evaluate, data, bad)


def verify_repo(repo, data):
    require(build(repo) == data, "Git batch replay differs")
    # A separate Git interface and literal-count pass check every hit.
    paths = [b["path"] for b in data["blocks"]]
    archive = _git(repo, "archive", "--format=tar", data["commit"], "--", *paths)
    with tarfile.open(fileobj=BytesIO(archive)) as tar:
        contents = [tar.extractfile(path).read() for path in paths]
    require([len(c) for c in contents] == data["costs"], "tar sizes differ")
    for q in data["queries"]:
        pattern = q["pattern"].encode("utf-8")
        hits = [i for i, c in enumerate(contents) if c.count(pattern)]
        require(hits == q["hits"], q["name"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="also check the original local Git repository")
    args = parser.parse_args()
    synthetic()
    fixture = load()
    verify_metadata(fixture)
    verify_scores(fixture)
    if args.repo is not None:
        verify_repo(args.repo, fixture)
    print("OK. Metadata, 8 orders, 32 probes and baseline byte counts verified."
          + (" Both Git replays agree." if args.repo is not None else ""))
