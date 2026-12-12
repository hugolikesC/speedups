"""Run python3 -B check_storage.py to exercise the local SQLite index."""

import json
import math
import os
import sqlite3
import struct
import tempfile
from contextlib import closing
from itertools import product
from pathlib import Path

if __package__:
    from .data import fixture, workload
    from .sparse import SparseBM25
    from .storage import DiskBM25, _crc, save
else:
    from data import fixture, workload
    from sparse import SparseBM25
    from storage import DiskBM25, _crc, save


def _must_fail(error, operation):
    try:
        operation()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def _compare(folder):
    docs, queries = fixture()
    large, groups = workload(513, tokens=17, per_group=3)
    mixed = [query for group in groups.values() for query in group]
    mixed.extend(["the", "the record_0"])
    cases = [
        ([], ["", "missing"], {}),
        (["", "?!"], ["", "absent"], {}),
        (docs, queries, {}),
        (docs, queries, dict(k1=0.0, b=1.0, head_size=0, block_size=1)),
        (large, mixed, dict(block_size=11, head_size=3, packed=False)),
        (large, mixed, dict(block_size=7, k1=0.25, b=0.4, packed=True)),
        (large, mixed, dict(block_size=13, head_size=0, packed=True)),
    ]
    comparisons = 0
    for ordinal, (corpus, questions, options) in enumerate(cases):
        path = folder / f"roundtrip-{ordinal}.sqlite"
        memory = SparseBM25(iter(corpus), **options)
        save(memory, path)
        for single, cache_size in product((False, True), (0, 2, 16)):
            with DiskBM25(path, cache_size=cache_size, single_query=single) as disk:
                for field in ("n", "k1", "b", "block_size", "head_size",
                              "avgdl", "nnz", "nblocks", "packed"):
                    assert getattr(disk, field) == getattr(memory, field)
                assert len(disk.postings) == len(memory.postings)
                assert not disk.postings.cache
                for query in questions:
                    assert disk.terms(query) == memory.terms(query)
                    for k in (0, 1, 5, 17, len(corpus) + 1):
                        expected = memory.explain(query, k)
                        hits, stats = disk.explain(query, k)
                        assert hits == expected[0], (query, k, options, single)
                        if single:
                            assert stats.blocks_examined == 0 and stats.packed_terms == 0
                        else:
                            assert stats == expected[1], (query, k, options)
                        assert disk.search(query, k) == expected[0]
                        assert len(disk.postings.cache) <= cache_size
                        comparisons += 1
                    assert disk.search_unpruned(query) == memory.search_unpruned(query)
                if corpus is large:
                    loaded, original = disk.postings["the"], memory.postings["the"]
                    assert loaded.head == original.head
                    assert original.blocks is not None
                    assert (loaded.blocks is None) == single
                    assert (loaded.packed is not None) == (memory.packed and not single)
                _must_fail(ValueError, lambda: disk.search("a", -1))
            _must_fail(ValueError, lambda: disk.search(""))
            disk.close()
    return comparisons


def _files_and_cache(folder):
    suffix = "?" if os.name != "nt" else ""
    path = folder / f"index %23 # café{suffix}.sqlite"
    docs = ["first shared ALL", "second shared ALL", "third ALL"]
    memory = SparseBM25(docs)
    _must_fail(FileNotFoundError, lambda: DiskBM25(path))
    assert not path.exists()
    save(memory, path)
    original = path.read_bytes()
    assert all(text.encode("utf-8") not in original for text in docs)
    _must_fail(FileExistsError, lambda: save(SparseBM25([]), path))
    assert path.read_bytes() == original
    with DiskBM25(path, cache_size=2, cache_bytes=24) as disk:
        store = disk.postings
        _must_fail(sqlite3.OperationalError, lambda: store.db.execute("DELETE FROM config"))
        assert set(store) == set(memory.postings)
        assert disk.terms("second first all") == ["first", "second", "all"]
        assert disk.search("absent", 2) == [(0, 0.0), (1, 0.0)]
        assert disk.search("first", 0) == []
        assert not store.cache
        for word in ("first", "second", "first", "third"):
            assert disk.search(word) == memory.search(word)
        assert list(store.cache) == ["first", "third"]
        disk.search("shared")
        assert list(store.cache) == ["shared"] and store.used == 24
        disk.search("all")
        assert list(store.cache) == ["shared"]  # Oversized entries bypass the cache.
        raw = store.db.execute("SELECT ids,impacts FROM postings WHERE term='shared'").fetchone()
        assert raw == (struct.pack("<II", 0, 1),
                       struct.pack("<dd", *memory.postings["shared"].impacts))
    assert not store.cache and store.used == 0
    assert path.read_bytes() == original
    _must_fail(ValueError, lambda: DiskBM25(path, cache_bytes=-1))
    _must_fail(ValueError, lambda: DiskBM25(path, cache_size=-1))

    class Interrupted(dict):
        def items(self):
            yield next(iter(super().items()))
            raise OSError("interrupted build")

    memory.postings = Interrupted(memory.postings)
    before = set(folder.iterdir())
    _must_fail(OSError, lambda: save(memory, folder / "interrupted.sqlite"))
    assert set(folder.iterdir()) == before
    return original


def _malformed(folder, original):
    path = folder / "invalid.sqlite"
    path.write_bytes(b"not a SQLite database")
    _must_fail(ValueError, lambda: DiskBM25(path))
    header_changes = (
        "PRAGMA application_id=0",
        "PRAGMA user_version=999",
        "DROP TABLE postings",
        "DELETE FROM config",
        "INSERT INTO config SELECT * FROM config",
        "UPDATE config SET n=-1",
        "UPDATE config SET n=4294967296",
        "UPDATE config SET width=0",
        "UPDATE config SET nnz=0",
        "UPDATE config SET avgdl=NULL",
        "UPDATE config SET packed=2",
    )
    for change in header_changes:
        path.write_bytes(original)
        with closing(sqlite3.connect(path)) as db:
            db.execute(change)
            db.commit()
        _must_fail(ValueError, lambda: DiskBM25(path))

    # Recompute checksums on several bad payloads to exercise semantic checks.
    malformed = [
        (2, (0, 1), (0.5, 1.5), True),
        (2, (0,), (0.5, 1.5), False),
        (4, (0, 1), (0.5, 1.5), False),
        (2, (1, 1), (0.5, 1.5), False),
        (2, (1, 0), (0.5, 1.5), False),
        (2, (0, 3), (0.5, 1.5), False),
        (2, (0, 1), (0.0, 1.5), False),
        (2, (0, 1), (math.inf, 1.5), False),
        (2, (0, 1), (1.5, math.nan), False),
    ]
    for df, ids, weights, corrupt in malformed:
        path.write_bytes(original)
        raw_ids = struct.pack("<" + "I" * len(ids), *ids)
        raw_weights = struct.pack("<" + "d" * len(weights), *weights)
        crc = _crc("shared", raw_ids, raw_weights) ^ int(corrupt)
        with closing(sqlite3.connect(path)) as db:
            db.execute("UPDATE postings SET df=?,ids=?,impacts=?,crc=? WHERE term='shared'",
                       (df, raw_ids, raw_weights, crc))
            db.commit()
        with DiskBM25(path) as disk:
            assert disk.search("first", 1)[0][0] == 0
            _must_fail(ValueError, lambda: disk.search("shared"))
    return 1 + len(header_changes) + len(malformed)


def run() -> dict[str, int]:
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        comparisons = _compare(folder)
        original = _files_and_cache(folder)
        malformed = _malformed(folder, original)
    return {"exact_comparisons": comparisons, "malformed_indexes": malformed}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
