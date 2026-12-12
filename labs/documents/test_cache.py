"""Local cache checks. Run directly or call run() from another test driver."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

if __package__:
    from . import cache
else:
    import cache


class CacheTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "blocks.sqlite"

    def test_exact_binary_hits_and_reopen(self):
        entries = {b"": b"", b"a": b"\x00\xff", b"a\x00": b"other"}
        ns = b"v1\x00\xff"
        with cache.SQLiteCache(self.path) as store:
            store.put_many(ns, {})
            self.assertEqual(store.get_many(ns, []), {})
            store.put_many(ns, entries)
            store.put_many(ns, entries)
            store.put_many(ns + b"!", {b"a": b"v2"})
        store.close()
        with self.assertRaises(ValueError):
            store.get_many(ns, [])
        with cache.SQLiteCache(self.path) as reopened:
            keys = (key for key in (b"a", b"missing", b"a", b"", b"a\x00"))
            self.assertEqual(reopened.get_many(ns, keys), entries)
            self.assertEqual(reopened.get_many(ns + b"!", entries), {b"a": b"v2"})
            self.assertEqual(reopened.get_many(b"v1", entries), {})

    def test_forced_digest_collision(self):
        prefix = b"same" * 4096
        first, second, missing = (prefix + bytes([n]) for n in range(3))
        with patch.object(cache, "_digest", return_value=b"x" * 16):
            with cache.SQLiteCache(self.path) as store:
                store.put_many(b"", {first: b"one", second: b"two"})
                store.put_many(b"b", {first: b"three"})
            with cache.SQLiteCache(self.path) as store:
                self.assertEqual(store.get_many(b"", [missing]), {})
                self.assertEqual(store.get_many(b"", [second]), {second: b"two"})
                self.assertEqual(
                    store.get_many(b"", [first, missing, second]),
                    {first: b"one", second: b"two"},
                )
                self.assertEqual(store.get_many(b"b", [first, second]), {first: b"three"})

    def test_conflict_rolls_back_every_insert(self):
        ns = b"version"
        with cache.SQLiteCache(self.path) as store:
            store.put_many(ns, {b"key": b"original"})
            with self.assertRaises(cache.CacheConflict):
                store.put_many(ns, {b"new": b"added", b"key": b"changed"})
            self.assertEqual(store.get_many(ns, [b"new", b"key"]), {b"key": b"original"})
            store.put_many(ns, {b"key": b"original", b"new": b"success"})
        with cache.SQLiteCache(self.path) as store:
            self.assertEqual(store.get_many(ns, [b"new"]), {b"new": b"success"})

    def test_binary_types(self):
        with cache.SQLiteCache(self.path) as store:
            with self.assertRaises(TypeError):
                store.put_many(b"v", {b"first": b"ok", b"second": "text"})
            with self.assertRaises(TypeError):
                store.get_many(b"v", ["text"])
            with self.assertRaises(TypeError):
                store.get_many("v", [])
            self.assertEqual(store.get_many(b"v", [b"first"]), {})

    def test_two_writers(self):
        start = Barrier(2, timeout=5)

        def write(identity):
            start.wait()
            with cache.SQLiteCache(self.path) as store:
                try:
                    store.put_many(b"v", {identity: b"won", b"shared": identity})
                except cache.CacheConflict:
                    return None
                return identity

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(write, (b"a", b"b")))
        self.assertEqual(outcomes.count(None), 1)
        winner = next(value for value in outcomes if value is not None)
        with cache.SQLiteCache(self.path) as store:
            self.assertEqual(
                store.get_many(b"v", [b"a", b"b", b"shared"]),
                {winner: b"won", b"shared": winner},
            )

    def test_shared_handle(self):
        start = Barrier(2, timeout=5)
        with cache.SQLiteCache(self.path) as store:
            def write(identity):
                start.wait()
                store.put_many(b"v", {identity: identity, b"shared": b"same"})

            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(write, (b"a", b"b")))
            self.assertEqual(
                store.get_many(b"v", [b"a", b"b", b"shared"]),
                {b"a": b"a", b"b": b"b", b"shared": b"same"},
            )

    def test_batched_read_uses_one_snapshot(self):
        # WAL lets another handle commit deterministically between SELECTs.
        # The first call must observe no hits, the second every hit.
        entries = {i.to_bytes(4, "big"): b"data" for i in range(2 * cache._BATCH + 1)}
        with cache.SQLiteCache(self.path) as reader, cache.SQLiteCache(self.path) as writer:
            db = reader._db
            mode = db.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if mode != "wal":
                self.skipTest("SQLite build lacks WAL")
            selects = 0

            def between_queries(query):
                nonlocal selects
                if query.startswith("SELECT"):
                    selects += 1
                    if selects == 2:
                        writer.put_many(b"v", entries)

            db.set_trace_callback(between_queries)
            try:
                self.assertEqual(reader.get_many(b"v", entries), {})
            finally:
                db.set_trace_callback(None)
            self.assertEqual(selects, 3)
            self.assertEqual(reader.get_many(b"v", entries), entries)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CacheTests)
    result = suite.run(unittest.TestResult())
    if not result.wasSuccessful():
        raise AssertionError("\n".join(error for _, error in result.failures + result.errors))
    return result.testsRun - len(result.skipped)


def compare_indexes():
    """Compare batched reads using temporary databases, excluding setup."""
    from hashlib import blake2b
    from statistics import median
    from time import process_time_ns

    if __package__:
        from .chunking import split_cdc
        from .workloads import transform, workloads
    else:
        from chunking import split_cdc
        from workloads import transform, workloads

    def blake(data):
        return blake2b(data, digest_size=16).digest()

    print("family index revision_read_us empty_namespace_read_us")
    for name, versions in workloads().items():
        groups = [list(dict.fromkeys(split_cdc(data, 1024, 2048, 4096))) for data in versions]
        entries = {block: transform(block) for block in groups[0]}
        for label, digest in (("BLAKE2b", blake), ("SHA256", cache._digest)):
            with TemporaryDirectory() as tmp, patch.object(cache, "_digest", digest):
                with cache.SQLiteCache(Path(tmp) / "index.sqlite") as store:
                    store.put_many(b"v1", entries)
                    times = []
                    for namespace in (b"v1", b"empty"):
                        for keys in groups:
                            expected = {k: entries[k] for k in keys if k in entries}
                            unittest.TestCase().assertEqual(
                                store.get_many(namespace, keys),
                                expected if namespace == b"v1" else {},
                            )
                        samples = []
                        for _ in range(5):
                            start = process_time_ns()
                            for _ in range(3):
                                for keys in groups:
                                    store.get_many(namespace, keys)
                            elapsed = process_time_ns() - start
                            samples.append(elapsed / (3000 * len(groups)))
                        times.append(round(median(samples), 2))
                    print(name, label, *times)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-indexes", action="store_true", help=compare_indexes.__doc__)
    args = parser.parse_args()
    print(f"{run()} cache tests passed")
    if args.compare_indexes:
        compare_indexes()
