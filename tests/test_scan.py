"""Exact differential, admission and ownership tests for the integrated byte scanner."""

import random
import unittest
from unittest.mock import patch

from speedups import _scan
from speedups._scan import Scan, ScanStats


def literal(table, weights, start, doc):
    state, total = start, 0
    for byte in doc:
        before = state
        state = table[before][byte]
        if weights is not None:
            total += weights[before][byte]
    return state, total


def line_machine():
    after_cr = bytes(i == 13 for i in range(256))
    weight = tuple(tuple(int(i == 13 or i == 10 and not q) for i in range(256))
                   for q in (0, 1))
    return (after_cr, after_cr), weight


def machine(n):
    huge = 1 << 300
    rows = tuple(bytes((i + 7 * s) % n for i in range(256)) for s in range(n))
    costs = tuple(tuple((s % 3 - 1) * huge + i - s for i in range(256)) for s in range(n))
    return rows, costs


def unexpected(*args):
    raise AssertionError("invalid input invoked user code")


class BadBytes(bytes):
    __len__ = __iter__ = __eq__ = unexpected


class BadTuple(tuple):
    __len__ = __iter__ = __eq__ = unexpected


class BadInt(int):
    __index__ = __eq__ = __le__ = __ge__ = unexpected


class ScanTests(unittest.TestCase):
    def test_construction(self):
        t, w = line_machine()
        for table in (None, [], list(t), BadTuple(t), (bytearray(256),), (BadBytes(t[0]),)):
            with self.assertRaises(TypeError):
                Scan(table)
        for table in ((), (b"",), (bytes(255),), (bytes(257),), (t[0],), t * 129):
            with self.assertRaises(ValueError):
                Scan(table)
        for weights in (list(w), BadTuple(w), (w[0], list(w[0])), (w[0], BadTuple(w[1])),
                        ((True,) * 256, w[0]), (w[1], (BadInt(0),) * 256)):
            with self.assertRaises(TypeError):
                Scan(t, weights)
        for weights in ((), (w[0],), (w[0], (0,) * 255), (w[1], (0,) * 257)):
            with self.assertRaises(ValueError):
                Scan(t, weights)
        for bad in (dict(start=True), dict(start=BadInt(1)), dict(strategy=b"auto"),
                    dict(strategy=None), dict(verify=1)):
            with self.assertRaises(TypeError):
                Scan(t, **bad)
        for bad in (dict(start=-1), dict(start=2), dict(strategy="AUTO")):
            with self.assertRaises(ValueError):
                Scan(t, **bad)

    def test_lines_noops_and_clear(self):
        scan = Scan(*line_machine(), strategy="indexed", verify=True)
        with self.assertRaises(RuntimeError):
            scan.edit(0, 0, b"")
        self.assertEqual(scan.apply(b""), (0, 0))
        self.assertEqual(scan.edit(0, 0, b"A\rB\n"), (0, 2))
        saved = scan.edit(2, 3, b"")
        self.assertEqual(saved, (0, 1))
        self.assertEqual(scan.edit(1, 3, b"\r\n"), saved)
        self.assertEqual(scan.apply(b"A\r\n"), saved)
        self.assertEqual(scan.edit(1, 1, b""), saved)
        self.assertEqual(scan.edit(3, 3, b"\r"), (1, 2))
        old = scan.stats
        self.assertIs(type(old), ScanStats)
        self.assertEqual((old.calls, old.edits, old.unchanged), (7, 5, 3))
        self.assertEqual(old.direct_bytes, old.verified_bytes)
        scan.clear()
        scan.clear()
        self.assertEqual(scan.stats, old._replace(length=0, indexed=False))
        with self.assertRaises(RuntimeError):
            scan.edit(0, 0, b"")
        self.assertEqual(scan.apply(b"\r"), (1, 1))
        self.assertEqual(saved, (0, 1))

    def test_invalid_change_is_atomic(self):
        scan = Scan(*line_machine())
        self.assertEqual(scan.apply(b"x" * 8192), (0, 0))
        self.assertEqual(scan.edit(4093, 4096, b"\r"), (0, 1))
        prior = scan.stats
        for bad in (bytearray(b"\n"), memoryview(b"\n"), BadBytes(), 1, None):
            with self.assertRaises(TypeError):
                scan.apply(bad)
            with self.assertRaises(TypeError):
                scan.edit(0, 1, bad)
        for a, b in ((False, 1), (1.0, 1), (BadInt(1), 2), (1, None)):
            with self.assertRaises(TypeError):
                scan.edit(a, b, b"")
        for a, b in ((0, 8191), (-1, 0), (512, 511), (0, 1 << 300)):
            with self.assertRaises(ValueError):
                scan.edit(a, b, b"")
        self.assertEqual(scan.stats, prior)
        self.assertEqual(scan.edit(4094, 4095, b"\n"), (0, 1))
        self.assertEqual(scan.edit(4094, 4094, b"x"), (0, 2))

    def test_interrupted_repair_and_verification(self):
        scan = Scan(*line_machine(), verify=True)
        doc = b"\r\n" * 3500
        old = scan.apply(doc)
        before = scan.stats
        original = _scan._walk

        def rejected(*args):
            with self.assertRaises(RuntimeError):
                scan.apply(doc)
            with self.assertRaises(RuntimeError):
                scan.clear()
            raise InterruptedError

        with patch.object(_scan, "_walk", rejected), self.assertRaises(InterruptedError):
            scan.edit(1024, 1025, b"x")

        def wrong(table, weights, data, state):
            return (0, -1) if len(data) == len(doc) else original(table, weights, data, state)

        with patch.object(_scan, "_walk", wrong), self.assertRaises(AssertionError):
            scan.edit(2000, 2001, b"\n")
        self.assertEqual(scan.stats, before)
        self.assertEqual(scan.apply(doc), old)
        self.assertEqual(scan.edit(2000, 2001, b"\n"), (0, 3501))

    def test_local_reuse_and_one_state_deltas(self):
        for editing in (False, True):
            scan = Scan(*line_machine())
            doc = b"x" * 65536
            scan.apply(doc)
            for i in range(60):
                new = b"x" if i % 2 else b"\r"
                doc = doc[:32768] + new + doc[32769:]
                answer = scan.edit(32768, 32769, new) if editing else scan.apply(doc)
                self.assertEqual(answer, (0, 1 - i % 2))
            s = scan.stats
            self.assertEqual((s.patches, s.full_scans), (60, 1))
            self.assertGreater(s.cache_hits, 0)
            self.assertLess(s.scanned_bytes * 50, s.direct_bytes)
        total = Scan((bytes(256),), (tuple(range(256)),))
        total.apply(bytes(4096))
        self.assertEqual(total.edit(2091, 2092, b"\x01\x02"), (0, 3))
        self.assertEqual(total.stats.scanned_bytes, 4096 + 3)
        self.assertEqual(total.edit(4097, 4097, b"\x04"), (0, 7))
        self.assertEqual(total.stats.scanned_bytes, 4096 + 4)

    def test_adaptive_fallback_and_reentry(self):
        # The leading byte chooses a different state for the entire suffix.
        table = tuple(bytes((s + i) % 256 for i in range(256)) for s in range(256))
        scan = Scan(table, start=255)
        scan.apply(bytes(8192))
        for i in range(1, 9):
            self.assertEqual(scan.edit(0, 1, bytes([i])), (i - 1, 0))
            self.assertEqual(scan.stats.indexed, not 5 <= i <= 7)
        self.assertEqual(scan.stats.scanned_bytes, scan.stats.direct_bytes)
        self.assertEqual(scan.apply(b"a" * 8192), (255, 0))
        self.assertFalse(scan.stats.indexed)
        self.assertEqual(scan.edit(0, 1, b"b"), (0, 0))
        self.assertTrue(scan.stats.indexed)

    def test_random_edits_and_snapshots(self):
        rng = random.Random(83019)
        for n in (1, 4, 17, 256):
            table, weights = machine(n)
            if n == 17:
                weights = None
            engines = [Scan(table, weights, start=n - 1, strategy=mode, verify=True)
                       for mode in ("auto", "indexed", "direct")]
            raw = rng.randbytes(5149)
            held = []
            for i in range(100):
                a = rng.randrange(len(raw) + 1)
                b = min(len(raw), a + rng.choice((0, 1, 127, 128, 257, 1023)))
                part = rng.randbytes(rng.choice((0, 1, 128, 255, 256, 1024)))
                if i:
                    raw = raw[:a] + part + raw[b:]
                expected = literal(table, weights, n - 1, raw)
                for engine in engines:
                    answer = engine.edit(a, b, part) if i % 3 else engine.apply(raw)
                    self.assertIs(type(answer), tuple)
                    self.assertTrue(all(type(x) is int for x in answer))
                    self.assertEqual(answer, expected)
                    held.append((answer, expected))
                    s = engine.stats
                    self.assertEqual(s.length, len(raw))
                    self.assertEqual(s.direct_bytes, s.verified_bytes)
                    self.assertLessEqual(s.scanned_bytes, s.direct_bytes)
                    self.assertEqual(s.full_scans + s.patches + s.unchanged, s.calls)
            self.assertEqual(engines[-1].stats.scanned_bytes, engines[-1].stats.direct_bytes)
            for answer, expected in held:
                self.assertEqual(answer, expected)

    def test_fragmentation_and_whole_document_replacement(self):
        t, w = line_machine()
        doc = b"A" * 4096
        s = Scan(t, w, strategy="indexed")
        s.apply(doc)
        for i in range(1500):
            byte = b"\r" if i % 2 else b"\n"
            pos = len(doc) if i % 3 else 0
            doc = doc[:pos] + byte + doc[pos:]
            answer = s.edit(pos, pos, byte)
            if i % 71 == 0:
                self.assertEqual(answer, literal(t, w, 0, doc))
        self.assertEqual(s.apply(doc), literal(t, w, 0, doc))
        self.assertEqual(s.edit(0, len(doc), b""), (0, 0))
        self.assertEqual(s.edit(0, 0, b"\r\n" * 4097), (0, 4097))
        self.assertEqual(s.edit(1, 8194, b""), (1, 1))


if __name__ == "__main__":
    unittest.main()
