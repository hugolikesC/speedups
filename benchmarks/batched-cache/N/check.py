"""Verify the pinned request order, identities, and every output, without a cache."""

import argparse
from hashlib import sha256
from io import BytesIO
from itertools import chain
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo

import cases

# Derived from individual Git tree snapshots and ZIP central directory entries.
EXPECTED = {
    "n-review-lines": "1a358e5bd6e0223e355626835960a928375b0be92d93eee6545d3edf1abfd6eb",
    "n-guide-crc": "ee5d48cb53ace5098bb7807ff7e62a427f30a2a55c577e417adf10d7b28123ee",
}


def require(condition, where):
    if not condition:
        raise AssertionError(where)


def polynomial(byte):
    for _ in range(8):
        byte = (byte >> 1) ^ (0xEDB88320 if byte & 1 else 0)
    return byte


TABLE = tuple(map(polynomial, range(256)))


def reference_crc(data):
    state = 0xFFFFFFFF
    for byte in data:
        state = (state >> 8) ^ TABLE[(state ^ byte) & 255]
    return state ^ 0xFFFFFFFF


def reference_lines(data):
    pieces = data.split(b"\n")
    return len(pieces) - int(pieces[-1] == b"")


def synthetic():
    # An addition, an edit, a deletion and identical bytes at multiple paths.
    blobs = {"a": b"one\ntwo", "b": b"\r\n", "c": b"", "d": b"123456789", "e": b"\n\n"}
    history = [
        ("first", [("docs/file.md", "", "a"), ("labs/README.md", "", "b"),
                   (cases.CATALOG, "", "d")]),
        ("edit", [("labs/README.md", "b", "c")]),
        ("last", [("docs/file.md", "a", ""), (cases.CATALOG, "d", "e"),
                  ("labs/x/SUMMARY.md", "", "b")]),
    ]
    (_, lines, pages), (_, crc, packages) = cases._streams(history, blobs)
    require(pages == [["a", "b", "b", "c", "a", "b"]], "review order")
    require(packages == [["b", "d"], ["c", "e", "b"]], "archive order")
    frozen = blobs.copy()
    blobs.clear()
    for key, body in frozen.items():
        require(lines(key) == reference_lines(body) and crc(key) == reference_crc(body), key)
    require(crc("d") == 0xCBF43926 and crc("c") == 0, "CRC check vectors")
    require(lines("a") == 2 and lines("e") == 2 and lines("c") == 0, "last line")
    require(lines("missing") is crc("missing") is None, "unknown ID")


def audit_trees(root, blobs):
    """Reconstruct both streams from complete snapshots instead of Git change records."""
    pick = re.compile(r"README\.md|(?:docs|reports)/[^/]+\.md|"
                      r"labs/(?:README\.md|catalog\.json|[^/]+/(?:README|SUMMARY)\.md)")
    commits = cases._git(root, "rev-list", "--first-parent", cases.TIP).splitlines()
    require(len(commits) == 86, "commit count")
    previous, revisions, archives = {}, [], []
    for commit in reversed(commits):
        raw = cases._git(root, "ls-tree", "-r", "-z", "--full-tree", commit.decode(),
                         "--", "README.md", "docs", "reports", "labs")
        files = {}
        for row in raw.split(b"\0"):
            if row:
                header, path = row.decode("utf-8").split("\t", 1)
                if pick.fullmatch(path):
                    files[path] = header.split()[-1]
        rows = []
        for path in sorted(files.keys() | previous.keys()):
            pair = previous.get(path), files.get(path)
            if path.endswith(".md") and pair[0] != pair[1]:
                rows.append([oid for oid in pair if oid])
        revisions.append(rows)
        if files.get("labs/catalog.json") != previous.get("labs/catalog.json"):
            names = [p for p in sorted(files) if p.startswith("labs/")]
            archives.append([files[p] for p in names])
            with ZipFile(BytesIO(), "w") as archive:
                for path in names:
                    archive.writestr(ZipInfo(path), blobs[files[path]])
                for info in archive.infolist():
                    require(info.CRC == reference_crc(blobs[files[info.filename]]), "ZIP CRC")
        previous = files
    rows = [row for revision in reversed(revisions) for row in revision]
    pages = [list(chain.from_iterable(rows[i:i + 25])) for i in range(0, len(rows), 25)]
    return {"n-review-lines": pages, "n-guide-crc": archives}


def verify(root, trees=False):
    history = cases._history(root)
    blobs = cases._blobs(root, history)
    require(len(history) == 60 and len(blobs) == 255, "inventory size")
    require(sum(map(len, blobs.values())) == 1635629, "payload size")
    snapshots = audit_trees(root, blobs) if trees else None
    seen = set()
    for seed in (131047, 700823):
        streams = list(cases.cases(seed, repo=root))
        require([s[0] for s in streams] == list(EXPECTED), "names or order")
        for name, evaluate, batches in streams:
            require(type(batches) is list and batches, "batch list")
            require(all(type(b) is list for b in batches), "request lists")
            if snapshots is not None:
                require(batches == snapshots[name], "snapshot reconstruction")
            ids = {key for b in batches for key in b}
            require(all(type(key) is str and key in blobs for key in ids), "blob ID")
            seen.update(ids)
            reference = reference_lines if name == "n-review-lines" else reference_crc
            want = {key: reference(blobs[key]) for key in ids}
            answers = [[evaluate(key) for key in b] for b in batches]
            for requests, results in zip(batches, answers, strict=True):
                for key, answer in zip(requests, results, strict=True):
                    require(type(answer) is int and answer == want[key], (name, key))
            for key in sorted(ids, reverse=True):
                require(evaluate(key) == want[key], "order dependence")
            record = json.dumps([name, batches, answers], separators=(",", ":")).encode("ascii")
            require(sha256(record).hexdigest() == EXPECTED[name], "stream digest")
            if seed == 131047:
                print("PASS", name, len(batches), "batches,", sum(map(len, batches)),
                      "requests,", len(ids), "distinct")
    require(seen == set(blobs), "unrequested blob")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--synthetic", action="store_true", help="offline fixtures only")
    mode.add_argument("--repo", type=Path, help="full local speedups checkout")
    parser.add_argument("--trees", action="store_true", help="audit all historical trees and ZIPs")
    args = parser.parse_args()
    if args.synthetic and args.trees:
        parser.error("--trees requires Git history")
    synthetic()
    print("PASS synthetic history and boundary cases")
    if not args.synthetic:
        try:
            verify(args.repo.resolve() if args.repo else Path(__file__).resolve().parents[3],
                   trees=args.trees)
        except RuntimeError as error:
            raise SystemExit(str(error)) from None
        print("PASS both seeds and complete pinned inventory")
        if args.trees:
            print("PASS 86 Git snapshots and ZIP checksum audit")
