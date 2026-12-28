"""Check complete snapshots, block joins and pure post-processing against full scans."""
from random import Random
from struct import pack, unpack
import sys
import unittest
import weakref

from speedups._documents import Documents, DocumentStats


def lines(data):
    return len(data), data.startswith(b"\n"), data.endswith(b"\r"), data.count(b"\r\n")


def join(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    return a[0]+b[0], a[1], b[2], a[3]+b[3]+int(a[2] and b[1])


def histogram(raw):
    return tuple(raw.count(i) for i in range(8))


def plus(a, b):
    return tuple(x+y for x, y in zip(a, b))


class TestDocuments(unittest.TestCase):
    def test_transformation_suffix_and_branching(self):
        docs = (b"aa", b"zz", b"foo", b"hello world", b"hello world")
        for strategy in ("auto", "reuse", "direct"):
            calls = []
            base = Documents(len, int.__add__, strategy=strategy)
            self.assertEqual(base.apply(b"before"), 6)
            child = base.then(lambda size: size//10)

            def label(bucket):
                calls.append(bucket)
                return ("short", "long")[bucket]

            stream = child.then(label)
            self.assertEqual(stream.stats.requests, 0)
            saved = tuple(map(stream.apply, docs))
            self.assertEqual(saved, ("short", "short", "short", "long", "long"))
            if strategy == "direct":
                self.assertEqual(stream.stats, DocumentStats(5, 5, 29, 0, 10, 0))
                self.assertEqual(calls, [0, 0, 0, 1, 1])
            else:
                # On the third call the size changes but the bucket survives.
                self.assertEqual(stream.stats, DocumentStats(5, 4, 18, 0, 5, 5))
                self.assertEqual(calls, [0, 1])
            snap = stream.stats
            self.assertEqual(base.stats.requests, 1)
            self.assertEqual(child.stats.requests, 0)
            self.assertEqual(child.apply(b""), 0)
            self.assertIsNone(stream.clear())
            stream.clear()
            self.assertEqual(stream.stats, (0, 0, 0, 0, 0, 0))
            self.assertEqual(snap.requests, 5)
            with self.assertRaises(AttributeError):
                snap.scans = 1
            self.assertEqual(stream.apply(b""), "short")
            self.assertEqual(saved[-1], "long")

    def test_extension_cost_and_split_pairs(self):
        raw = b"."*4095 + b"\r"
        more = raw + b"\nx"
        for verify in (False, True):
            engine = Documents(lines, join, verify=verify)
            for doc in (raw, bytes(bytearray(raw)), more, b"!\n"+more):
                self.assertEqual(engine.apply(doc), lines(doc))
            self.assertEqual(engine.stats, (4, 3, 4100, 2, 0, 0))
            self.assertEqual(engine.apply(b""), (0, False, False, 0))

    def test_sparse_dense_and_shifted_edits(self):
        rng = Random(10887)
        raw = bytes(range(8))*4096
        engine = Documents(histogram, plus, verify=True).then(max).then(str)
        self.assertEqual(engine.apply(raw), "4096")
        for index in (31, 37, 41):
            before = engine.stats.bytes_scanned
            raw = raw[:index] + b"!" + raw[index+1:]
            self.assertEqual(engine.apply(raw), str(max(histogram(raw))))
        # After admission the last one-byte edit did not require another complete scan.
        self.assertLess(engine.stats.bytes_scanned - before, len(raw))
        self.assertGreater(engine.stats.merges, 0)
        self.assertGreater(engine.stats.reused_transforms, 0)
        for step in range(60):
            if step % 12 == 0:
                raw = raw[:3111] + b"new" + raw[3111:]
            elif step % 12 == 11:
                raw = rng.randbytes(18000)
            else:
                for _ in range(1 + step%3):
                    pos = rng.randrange(len(raw)+1)
                    raw = raw[:pos] + rng.randbytes(rng.randrange(32)) + raw[pos+rng.randrange(33):]
            self.assertEqual(engine.apply(raw), str(max(histogram(raw))))
        self.assertEqual(engine.stats.transforms + engine.stats.reused_transforms, 2*engine.stats.requests)

    def test_exact_typed_keys(self):
        nan = unpack("!d", bytes.fromhex("7ff8000000000001"))[0]
        other = unpack("!d", bytes.fromhex("7ff8000000000002"))[0]
        values = (None, False, 0, -0.0, 0.0, 0, True, 1, 1.0, b"x", "x", nan, nan, other, 7, 7)

        def scan(raw):
            return (((values[raw[0]],),),) if raw else ()

        def describe(summary):
            v = summary[0][0][0]
            return type(v).__name__, pack("!d", v) if type(v) is float else v

        engine = Documents(scan, lambda a, b: a or b, verify=True).then(describe)
        for i in range(len(values)):
            raw = bytes([i])
            self.assertEqual(engine.apply(raw), describe(scan(raw)))
        self.assertEqual(engine.stats.reused_transforms, 1)
        self.assertEqual(engine.stats.transforms, len(values)-1)

    def test_opaque_objects_and_lifetime(self):
        class Opaque:
            def __init__(self, size):
                self.size = size

            def forbidden(self, *args):
                raise AssertionError("no value hook is available")

            __eq__ = __hash__ = __bool__ = forbidden

        def scan(raw):
            return Opaque(len(raw))

        def merge(a, b):
            return Opaque(a.size + b.size)

        engine = Documents(scan, merge).then(lambda item: item.size).then(str)
        self.assertEqual(engine.apply(b"cat"), "3")
        self.assertEqual(engine.apply(b"dog"), "3")
        self.assertEqual(engine.stats.transforms, 3)
        self.assertEqual(engine.stats.reused_transforms, 1)
        engine = Documents(scan, merge)
        saved = engine.apply(b"first")
        self.assertEqual(engine.apply(b"second").size, 6)
        self.assertEqual(saved.size, 5)
        if sys.implementation.name == "cpython":
            previous = weakref.ref(engine.apply(b"second"))
            engine.apply(b"third")
            self.assertIsNone(previous())
            current = weakref.ref(engine.apply(b"third"))
            engine.clear()
            self.assertIsNone(current())
        with self.assertRaises(TypeError):
            Documents(scan, merge, verify=True).apply(b"sample")

    def test_deep_shared_tuple(self):
        def nest(n):
            for _ in range(1500):
                n = (n, n)
            return n

        def leaf(n):
            for _ in range(1500):
                n = n[0]
            return n

        engine = Documents(lambda raw: nest(len(raw)), lambda a, b: nest(leaf(a)+leaf(b)),
                           verify=True).then(leaf)
        self.assertEqual(tuple(map(engine.apply, (b"a", b"b", b"cc"))), (1, 1, 2))
        self.assertEqual(engine.stats.reused_transforms, 1)

    def test_validation_and_failed_input(self):
        for args in ((len, None), ([], plus)):
            with self.assertRaises(TypeError):
                Documents(*args)
        for opts in (dict(verify=1), dict(verify=None), dict(strategy=b"auto")):
            with self.assertRaises(TypeError):
                Documents(len, int.__add__, **opts)
        with self.assertRaises(ValueError):
            Documents(len, int.__add__, strategy="other")

        class Raw(bytes):
            pass

        engine = Documents(len, int.__add__)
        engine.apply(b"abc")
        with self.assertRaises(TypeError):
            engine.then(None)
        for bad in ("abc", Raw(b"abc"), None, bytearray(b"abc"), memoryview(b"abc")):
            with self.assertRaises(TypeError):
                engine.apply(bad)
        self.assertEqual(engine.apply(b"abc"), 3)
        self.assertEqual(engine.stats, (2, 1, 3, 0, 0, 0))

    def test_verification_before_and_after_posts(self):
        raw = b"a"*4096
        # A constant post would hide a broken merge if only the final result were checked.
        engine = Documents(len, lambda a, b: 0, verify=True).then(lambda n: None)
        self.assertIsNone(engine.apply(raw))
        prior = engine.stats
        with self.assertRaises(AssertionError):
            engine.apply(raw+b"!")
        self.assertEqual(engine.stats, prior)
        self.assertIsNone(engine.apply(raw+b"!"))
        self.assertEqual(engine.stats.bytes_scanned, 8193)
        ticks = iter((1, 2))
        bad = Documents(len, int.__add__, verify=True).then(lambda n: next(ticks)).then(lambda n: None)
        with self.assertRaises(AssertionError):
            bad.apply(b"")
        self.assertEqual(bad.stats.requests, 0)

    def test_callback_failure_clears_reusable_state(self):
        raw = b"."*4096
        for problem in ("scan", "merge", "post"):
            def check(where, value):
                if where == problem and fail:
                    raise ValueError("failed callback")
                return value

            fail = False
            engine = Documents(lambda data: check("scan", len(data)),
                               lambda a, b: check("merge", a+b)).then(lambda n: check("post", n))
            saved = engine.apply(raw)
            fail = True
            before = engine.stats
            with self.assertRaisesRegex(ValueError, "failed callback"):
                engine.apply(raw+b".")
            self.assertEqual(engine.stats, before)
            fail = False
            self.assertEqual(engine.apply(raw), saved)
            self.assertEqual(engine.stats, (2, 2, 8192, 0, 2, 0))
            self.assertEqual(engine.apply(raw+b"."), 4097)

    def test_none_is_a_value(self):
        engine = Documents(lambda _: None, lambda a, b: None, verify=True).then(lambda _: None)
        self.assertIsNone(engine.apply(b""))
        self.assertIsNone(engine.apply(b"next"))
        self.assertEqual(engine.stats, (2, 2, 4, 0, 1, 1))

    def test_reentry_interruption_and_retry(self):
        for strategy in ("auto", "direct"):
            fail = [True]

            def post(size):
                for f, args in ((item.apply, (b"",)), (item.clear, ()), (item.then, (str,))):
                    with self.assertRaises(RuntimeError):
                        f(*args)
                if size == 4097 and fail.pop():
                    raise KeyboardInterrupt
                return size

            item = Documents(len, int.__add__, strategy=strategy).then(post)
            raw = b"x"*4096
            self.assertEqual(item.apply(raw), 4096)
            snap = item.stats
            with self.assertRaises(KeyboardInterrupt):
                item.apply(raw+b".")
            self.assertEqual(item.stats, snap)
            fail.append(False)
            self.assertEqual(item.apply(raw+b"."), 4097)
            self.assertEqual(item.stats.bytes_scanned, 8193)
            for stream in (Documents(lambda _: next(iter(())), plus, strategy=strategy),
                           Documents(len, int.__add__, strategy=strategy).then(lambda _: next(iter(())))):
                with self.assertRaises(RuntimeError):
                    next(map(stream.apply, (b"a", b"b")))
                self.assertEqual(stream.stats.requests, 0)


if __name__ == "__main__":
    unittest.main()
