#!/usr/bin/env python3
"""Differential, boundary, persistence and command-line tests for exact BM25."""
from __future__ import annotations

import argparse
import io
import json
import math
import random
import sys
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import check_bounds, check_excerpts, check_oracle, check_storage
    from .data import fixture, workload
    from .oracle import BruteBM25
    from .search import main as search_main
    from .sparse import SparseBM25, search_batch, tokenize
else:
    import check_bounds
    import check_excerpts
    import check_oracle
    import check_storage
    from data import fixture, workload
    from oracle import BruteBM25
    from search import main as search_main
    from sparse import SparseBM25, search_batch, tokenize


def _exact(hits, expected) -> None:
    if hits != expected or any(a.hex() != b.hex() for (_, a), (_, b)
                               in zip(hits, expected)):
        raise AssertionError((hits[:8], expected[:8]))


def _reject(error, call) -> None:
    try:
        call()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def _cases():
    yield [], ["", "missing"]
    yield ["", " ", "!"], ["", "missing"]
    yield fixture()
    rng = random.Random(1209)
    vocab = ["ALPHA", "alpha", "apple", "cloud", "β", "k", "π3", "y",
             "space_travel", "naïve", "sum", "yellow", "2023", "ø", "noon"]
    for n in (1, 2, 3, 7, 9, 15, 17, 31, 33, 65, 97, 131, 255, 256, 257, 513):
        docs = []
        for i in range(n):
            if i and i % 7 == 2:
                docs.append(rng.choice(docs))
            else:
                text = rng.choices(vocab, k=rng.randrange(24))
                docs.append(("-" if i % 2 else " ").join(text))
        queries = ["", "unknown", "alpha", "α β", " ".join(vocab)]
        queries.extend(" ".join(rng.choices(vocab + ["missing"], k=rng.randint(1, 9)))
                       for _ in range(6))
        yield docs, queries
    docs, groups = workload(1027, tokens=20, per_group=4, seed=26)
    yield docs, [q for block in groups.values() for q in block]


def _differential() -> dict:
    hits = builds = batch_checks = 0
    plans = Counter()
    for docs, queries in _cases():
        for k1, b, width, head, packed in ((1.2, 0.75, 64, 16, True),
                                           (0.0, 1.0, 5, 0, False),
                                           (3.5, 0.0, 13, 2, True)):
            baseline = BruteBM25(docs, k1=k1, b=b)
            index = SparseBM25(iter(docs), k1=k1, b=b, block_size=width,
                               head_size=head, packed=packed)
            builds += 1
            assert index.n == len(docs)
            assert index.nnz == sum(len(p.ids) for p in index.postings.values())
            for requests in (queries, [queries[-1]], ["alpha ALPHA"], ["missing"], [""]):
                results = search_batch(iter(docs), iter(requests), k=5, k1=k1, b=b)
                for q, ranked in zip(requests, results, strict=True):
                    _exact(ranked, baseline.search(q, 5))
                    batch_checks += 1
            for p in index.postings.values():
                assert all(x < y for x, y in zip(p.ids, p.ids[1:]))
                assert all(0 < w < math.inf for w in p.impacts)
                assert list(p.head) == sorted(zip(p.ids, p.impacts),
                                              key=lambda z: (-z[1], z[0]))[:head]
            for query in queries:
                gold = baseline.search(query, index.n)
                for k in sorted({0, 1, 3, 5, head, head + 1, index.n + 2}):
                    expected = gold[:k]
                    _exact(index.search(query, k), expected)
                    _exact(index.search_unpruned(query, k), expected)
                    ranked, info = index.explain(query, k)
                    _exact(ranked, expected)
                    assert info.scored_docs <= index.n
                    assert info.score_adds <= info.total_postings
                    assert info.blocks_scored <= info.blocks_examined
                    plans[info.plan] += 1
                    hits += len(expected)
                reverse = " ".join(reversed(tokenize(query)))
                _exact(index.search(reverse + " " + reverse), gold[:5])
    assert set(plans) == {"empty", "head", "single", "postings", "selective", "blocks", "packed"}
    # Irrelevant words and empty rows contribute to normalization.
    docs = ["x " * 27 + "target", "target", "", "unrelated"]
    _exact(search_batch(docs, ["target"])[0], BruteBM25(docs).search("target"))
    assert search_batch(docs, []) == []
    assert search_batch(docs, ["target"], 0) == [[]]
    return {"indexes": builds, "top_k_comparisons": sum(plans.values()),
            "batch_queries": batch_checks + 3,
            "checked_positions_per_path": hits, "plans": dict(plans)}


def _invalid() -> int:
    invalid = [(TypeError, lambda: SparseBM25("single")),
               (TypeError, lambda: SparseBM25([b"bad"])),
               (TypeError, lambda: search_batch(["rain"], "rain")),
               (ValueError, lambda: search_batch(["rain"], [], -1)),
               (ValueError, lambda: SparseBM25([], block_size=0)),
               (ValueError, lambda: SparseBM25([], head_size=-1)),
               (ValueError, lambda: SparseBM25(["x x"], k1=sys.float_info.max)),
               (ValueError, lambda: SparseBM25(["x", ""], k1=sys.float_info.max, b=1))]
    for args in ({"k1": -1}, {"k1": math.nan}, {"k1": math.inf}, {"b": math.nan},
                 {"b": -0.4}, {"b": 1.01}, {"k1": 10**400}):
        invalid.append((ValueError, lambda opts=args: SparseBM25([], **opts)))
    index = SparseBM25(["hello", "world"])
    for method in (index.search, index.explain, index.search_unpruned):
        invalid.extend([(TypeError, lambda fn=method: fn(None, 0)),
                        (TypeError, lambda fn=method: fn("hello", 1.5)),
                        (ValueError, lambda fn=method: fn("hello", -1))])
    for error, call in invalid:
        _reject(error, call)
    return len(invalid)


def _cli() -> dict:
    def invoke(*args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            search_main(list(args))
        return [json.loads(line) for line in buf.getvalue().split("\n") if line]

    with TemporaryDirectory() as folder:
        root = Path(folder)
        plain, records, queries, db = [str(root / name) for name in
                                       ("local.txt", "items.jsonl", "queries.txt", "index.db")]
        docs = ["cold weather", "", "hot rain", "hot rain", "Café ☂", "Straße"]
        questions = ["rain", "STRASSE", "unseen", ""]
        Path(plain).write_text("\n".join(docs) + "\n", encoding="utf-8")
        Path(records).write_text("\n".join(json.dumps({"body": d}) if i % 2 else json.dumps(d)
                                           for i, d in enumerate(docs)), encoding="utf-8")
        Path(queries).write_text("\n".join(questions) + "\n", encoding="utf-8")
        fresh = invoke("--text", plain, "--queries", queries, "--save-index", db)
        supplied = [arg for query in questions for arg in ("-q", query)]
        assert fresh == invoke("--text", plain, *supplied)
        assert fresh[:1] == invoke("--index", db, "-q", questions[0])
        assert fresh == invoke("--jsonl", records, "--field", "body", "--queries", queries)
        assert fresh == invoke("--index", db, "--queries", queries)
        assert [x["query"] for x in fresh] == questions
        assert [x["id"] for x in fresh[0]["hits"][:2]] == [2, 3]
        assert fresh[1]["hits"][0]["id"] == 5
        _reject(FileExistsError, lambda: invoke("--text", plain, "--save-index", db))
        row, = invoke("--text", plain, "--query", "rain", "--positive-only",
                      "--explain", "--excerpt-bytes", "60")
        assert [x["id"] for x in row["hits"]] == [2, 3]
        assert row["work"]["plan"] == "head"
        assert len(row["excerpt_jsonl"].encode("utf-8")) == row["excerpt_bytes"] <= 60
        assert json.loads(row["excerpt_jsonl"])["id"] == 2
        Path(records).write_text("12\n", encoding="utf-8")
        _reject(ValueError, lambda: invoke("--jsonl", records, "-q", "rain"))
    return {"input_modes": 3, "queries_per_mode": len(questions)}


def run(native_library: Path | None = None) -> dict:
    if not __debug__:
        raise RuntimeError("run the checks without -O or PYTHONOPTIMIZE")
    report = {
        "oracle": check_oracle.run(),
        "differential": _differential(),
        "boundary": check_bounds.run(),
        "invalid_inputs": _invalid(),
        "excerpts": check_excerpts.run(),
        "storage": check_storage.run(),
        "cli": _cli(),
    }
    if native_library is not None:
        if __package__:
            from .check_native import run as native_run
        else:
            from check_native import run as native_run
        report["native"] = native_run(native_library)
    else:
        report["native"] = "optional, skipped"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-library", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.native_library), sort_keys=True, indent=2))
