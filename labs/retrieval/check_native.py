"""Check the optional scorer against the independent full-scan implementation.

    python3 check_native.py LIBRARY [--build]

Pass --build to create a new .dylib or .so before testing. Omit it to reuse
an existing library.
"""
from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

if __package__:
    from .native import NativeBM25, build_library
    from .oracle import BruteBM25
    from .sparse import SparseBM25
else:
    from native import NativeBM25, build_library
    from oracle import BruteBM25
    from sparse import SparseBM25


def _check(actual, expected):
    # Compare both order and binary64 values, including the sign of zero.
    if actual != expected or any(
        a.hex() != b.hex() for (_, a), (_, b) in zip(actual, expected)
    ):
        raise AssertionError((actual, expected))


def _check_build_paths():
    # Each failure must happen before invoking a compiler.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        saved = root / "existing.so"
        saved.write_bytes(b"unchanged")
        link = root / "link.dylib"
        link.symlink_to(saved)
        dangling = root / "dangling.so"
        dangling.symlink_to(root / "absent.so")
        for path, error in [(root / "data.db", ValueError), (saved, FileExistsError),
                            (link, FileExistsError), (dangling, FileExistsError)]:
            try:
                build_library(path)
            except error:
                continue
            raise AssertionError("unexpected build destination accepted")
        if (saved.read_bytes() != b"unchanged" or not link.is_symlink()
                or not dangling.is_symlink() or dangling.exists()):
            raise AssertionError("build changed an existing path")


def _cases():
    basic = ["", "!?", "unknown", "a", "A b a", "b a", "a b c", "c", "c d"]
    yield [], basic, 1.2, 0.75
    yield ["", "", "?!"], basic, 1.2, 0.75
    yield ["b", "a", "c", "b", "d", "c", "a", ""], basic, 0.0, 0.0
    yield ["Straße CAFÉ", "café", "Αθήνα", "東 西 東", "_", "123", "a"], (
        basic + ["STRASSE", "CAFÉ straße", "αθήνα", "東_西", "西 東 123 _"]
    ), 1.0, 1.0
    # Prefix posting volumes just below, at and above N/2. Include the same
    # volume split across two terms with overlapping and disjoint documents.
    limits = {"below": 63, "at": 64, "above": 65, "partial": 127,
              "full": 128, "quarter": 32, "overlap": 32}
    docs = [" ".join(t for t, limit in limits.items() if i < limit)
            + (" disjoint" if 32 <= i < 64 else "") for i in range(128)]
    queries = [f"{prefix} {tail}" for tail in ("full", "partial")
               for prefix in ("below", "at", "above", "quarter overlap",
                              "quarter disjoint")]
    yield docs, queries, 1.2, 0.75
    yield docs, queries, 0.0, 0.0
    rng = random.Random(9424)
    words = [f"word{i}" for i in range(31)]
    docs = []
    for i in range(137):
        terms = rng.choices(words, k=i % 17)
        if i % 4:
            terms += ["common"] * (1 + i % 5)
        docs.append(" ".join(terms + [f"unique{i}", "all_docs"]))
    queries = ["", "absent", "unique136", "unique3 common",
               "all_docs", "unique3 all_docs", "unique136 common",
               "unique1 common", "common all_docs", "word2 word3 all_docs",
               "common", " ".join(words), " ".join(reversed(words))]
    queries += [
        " ".join(rng.choices(words + ["absent", "common"] * 3, k=i % 11))
        for i in range(29)
    ]
    for k1, b in [(1.2, 0.75), (0.0, 1.0), (8.5, 0.0)]:
        yield docs, queries, k1, b


def run(library_path: Path) -> dict:
    _check_build_paths()
    corpora = singles = batched = 0
    for docs, queries, k1, b in _cases():
        corpora += 1
        index = SparseBM25(docs, k1=k1, b=b, head_size=0 if k1 == 0 else 16)
        fast = NativeBM25(index, library_path)
        ref = BruteBM25(docs, k1=k1, b=b)
        for k in sorted({0, 1, 3, 5, 17, len(docs), len(docs) + 1}):
            expected = [ref.search(q, k) for q in queries]
            batch = fast.search_many(iter(queries), k)
            scan = fast.search_many_scan(iter(queries), k)
            for q, actual, full, target in zip(queries, batch, scan, expected, strict=True):
                _check(fast.search(q, k), target)
                _check(fast.search_scan(q, k), target)
                _check(actual, target)
                _check(full, target)
                singles += 1
                batched += 1

    # Cross the 256-query boundary and alternate no-hit and dense queries.
    repeated = (queries * 10)[:300]
    expected = [ref.search(q) for q in repeated]
    for actual, full, target in zip(fast.search_many(repeated),
                                    fast.search_many_scan(repeated), expected, strict=True):
        _check(actual, target)
        _check(full, target)
        batched += 1
    for many in (fast.search_many, fast.search_many_scan):
        # Match search_batch even when no query would be evaluated.
        for scalar in ("ab", "", b"ab", b""):
            for k in (0, 1):
                try:
                    many(scalar, k)
                except TypeError:
                    pass
                else:
                    raise AssertionError(("scalar batch accepted", scalar, k))
        for requests in (["unique0"], ["unique0", "unique1"]):
            if many(iter(requests), 1) != [ref.search(q, 1) for q in requests]:
                raise AssertionError(("valid batch", requests))
        if many(iter(())) != []:
            raise AssertionError("empty batch")
        zeros = many(["", "unseen", "?!"])
        zeros[0].clear()
        _check(zeros[1], ref.search(""))
        _check(zeros[2], ref.search(""))

    class Seven:
        def __index__(self):
            return 7

    _check(fast.search("common", Seven()), ref.search("common", 7))
    _check(fast.search_scan("common", Seven()), ref.search("common", 7))
    singles += 1
    for k, error in [(-1, ValueError), (1.5, TypeError)]:
        for method, arg in [(fast.search, "word"), (fast.search_many, []),
                            (fast.search_scan, "word"), (fast.search_many_scan, [])]:
            try:
                method(arg, k)
            except error:
                pass
            else:
                raise AssertionError((method, k))

    barrier = Barrier(2)

    def reader(reverse):
        pairs = list(zip(repeated, expected))
        if reverse:
            pairs.reverse()
        barrier.wait(timeout=10)
        for q, target in pairs:
            _check(fast.search(q), target)
            _check(fast.search_scan(q), target)
        return len(pairs)

    with ThreadPoolExecutor(max_workers=2) as readers:
        concurrent = sum(readers.map(reader, [False, True]))
    return {"corpora": corpora, "single_queries": singles,
            "batch_queries": batched, "concurrent_queries": concurrent,
            "scan_single_queries": singles, "scan_batch_queries": batched,
            "scan_concurrent_queries": concurrent, "invalid_k_checks": 8}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    try:
        library = build_library(args.library) if args.build else args.library
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(run(library), sort_keys=True))
