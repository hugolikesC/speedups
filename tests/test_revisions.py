"""Value, exception, admission and ownership checks for SnapshotReducer."""
import gc
import random
import unittest
from weakref import ref

from speedups.revisions import SnapshotReducer


class _Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("inspected summary truth")

    def __eq__(self, other):
        raise AssertionError("compared summaries")

    __ne__ = __eq__


class _Reverse:
    """Reversing concatenation forces order-sensitive merges."""

    def __init__(self):
        self.sizes = []
        self.joins = 0

    def scan(self, data):
        if type(data) is not bytes:
            raise AssertionError("expected plain bytes")
        self.sizes.append(len(data))
        return _Opaque((data[::-1],))

    def merge(self, left, right):
        self.joins += 1
        return _Opaque((right[0] + left[0],))

    def reset(self):
        self.sizes.clear()
        self.joins = 0


def _sequence(seed):
    rng = random.Random(seed)
    data = rng.randbytes(24000)
    yield data
    for i in range(140):
        if i % 29 == 0:
            data = rng.randbytes(rng.randrange(8192, 90000))
        elif i % 17 == 0:
            data = data[997:] + data[:997]
        elif i % 9 == 0:
            data = rng.randbytes(200) + data[93:-171] + rng.randbytes(45)
        elif i % 7:
            for _ in range(1 + i % 4):
                p = rng.randrange(len(data) + 1)
                width = rng.choice((1, 255, 513, 1291, 2051))
                data = data[:p] + rng.randbytes(rng.randrange(width + 1)) + data[p + width // 2:]
        yield data


def _tiles():
    tile = bytes(range(256)) * 5
    for n in (4095, 4096, 4097, 8192, 32768, 32769, 65536, 131073):
        row = (tile * (n // len(tile) + 1))[:n]
        yield row
        for delta in (1, 511, 512, 513, 1024, 1536, 3000):
            p = n // 2
            yield row[:p] + bytes(delta) + row[p:]
            yield row
            yield row[:p] + row[p + delta:]
            yield row
        yield b""


class SnapshotReducerTests(unittest.TestCase):
    def exercise(self, documents):
        op = _Reverse()
        reverse = SnapshotReducer(op.scan, op.merge)
        parity = SnapshotReducer(lambda b: None if b.count(0) % 2 else True,
                                 lambda a, b: True if a is b else None)
        saved = []
        for i, data in enumerate(documents):
            op.reset()
            answer = reverse.apply(bytes(bytearray(data)))
            bit = parity.apply(data)
            self.assertIs(type(answer), _Opaque)
            self.assertEqual(answer[0], data[::-1])
            self.assertIs(bit, None if data.count(0) % 2 else True)
            self.assertLessEqual(sum(op.sizes), len(data))
            self.assertLessEqual(len(op.sizes), 128)
            self.assertLessEqual(op.joins, 127)
            if i % 9 == 0:
                saved.append((answer, data))
        reverse.clear()
        del reverse, parity
        for answer, data in saved:
            self.assertEqual(answer[0], data[::-1])

    def test_order_boundaries_and_opaque_values(self):
        self.exercise(_tiles())
        for seed in (1, 2):
            self.exercise(_sequence(seed))

    def test_empty_and_absorbing_none(self):
        def scan(data):
            return None if b"!" in data else data

        def merge(a, b):
            return None if a is None or b is None else a + b

        r = SnapshotReducer(scan, merge)
        base = b"u" * 16384
        for data in (b"", b"!", b"!", base, base[1:] + b"v", base, base[:8000] +
                     b"!" + base[8001:], base + b"!", base, b""):
            self.assertEqual(r.apply(data), scan(data))

    def test_extension_whole_reuse_and_clear(self):
        op = _Reverse()
        r = SnapshotReducer(op.scan, op.merge)
        base = b"abc" * 2000
        old = r.apply(base)
        self.assertEqual(op.sizes, [len(base)])
        op.reset()
        self.assertEqual(r.apply(bytes(bytearray(base)))[0], base[::-1])
        self.assertEqual(op.sizes, [])
        large = base + b"tail"
        self.assertEqual(r.apply(large)[0], large[::-1])
        self.assertEqual(r.apply(b"h" + large)[0], (b"h" + large)[::-1])
        self.assertEqual((op.sizes, op.joins), ([4, 1], 2))
        r.clear()
        r.clear()
        op.reset()
        self.assertEqual(r.apply(b"h" + large)[0], (b"h" + large)[::-1])
        self.assertEqual(op.sizes, [len(large) + 1])
        self.assertEqual(old[0], base[::-1])

    def test_real_shift_and_replacements(self):
        op = _Reverse()
        r = SnapshotReducer(op.scan, op.merge)
        base = random.Random(8).randbytes(32767) + b"Z"
        for data in (base, base[:-1] + b"A", base[:-1] + b"B"):
            self.assertEqual(r.apply(data)[0], data[::-1])
        op.reset()
        shifted = b"new!" * 400 + data[2048:-2000] + b"other" * 407
        self.assertEqual(r.apply(shifted)[0], shifted[::-1])
        self.assertLess(sum(op.sizes), len(shifted) // 3)
        self.assertLess(op.joins, 25)

        # Entirely new content should not be tiled on every change.
        for c in range(80):
            raw = bytes([c]) * 33000
            op.reset()
            self.assertEqual(r.apply(raw)[0], raw[::-1])
            self.assertEqual((op.sizes, op.joins), ([len(raw)], 0))

    def test_misleading_samples_and_recovery(self):
        op = _Reverse()
        r = SnapshotReducer(op.scan, op.merge)
        indexed = 0
        for c in range(24):
            # All documents agree throughout one probe and nowhere else.
            data = bytes([c]) * 4096 + b"X" * 256 + bytes([c]) * (12288 - 256)
            op.reset()
            self.assertEqual(r.apply(data)[0], data[::-1])
            indexed += bool(op.joins)
        self.assertGreater(indexed, 0)
        self.assertLessEqual(indexed, 4)
        for c in range(14):
            data = data[:-1] + bytes([c])
            op.reset()
            self.assertEqual(r.apply(data)[0], data[::-1])
        self.assertLess(sum(op.sizes), len(data) // 3)

    def test_shifted_admission_and_active_rollback(self):
        # Neither end nor an aligned probe survives. The old middle moves.
        rng = random.Random(715)
        op = _Reverse()
        fail = False

        def combine(a, b):
            if fail:
                raise ArithmeticError("injected")
            return op.merge(a, b)

        r = SnapshotReducer(op.scan, combine)
        base = rng.randbytes(32768)
        for _ in range(3):
            base = base[750:] + rng.randbytes(750)
            self.assertEqual(r.apply(base)[0], base[::-1])
        next_data = base[750:] + rng.randbytes(750)
        fail = True
        with self.assertRaises(ArithmeticError):
            r.apply(next_data)
        op.reset()
        self.assertEqual(r.apply(base)[0], base[::-1])
        self.assertEqual(op.sizes, [])
        fail = False
        self.assertEqual(r.apply(next_data)[0], next_data[::-1])
        self.assertLess(sum(op.sizes), len(base) // 4)

    def test_invalid_inputs_and_single_caller(self):
        class Other(bytes):
            pass

        for fn, join in ((None, max), (len, 3)):
            with self.assertRaises(TypeError):
                SnapshotReducer(fn, join)

        second = SnapshotReducer(len, int.__add__)

        def scan(data):
            with self.assertRaises(RuntimeError):
                first.apply(b"")
            with self.assertRaises(RuntimeError):
                first.clear()
            return second.apply(data)

        first = SnapshotReducer(scan, int.__add__)
        self.assertEqual(first.apply(b""), 0)
        for bad in (None, False, "abc", Other(b""), memoryview(b""), bytearray()):
            with self.assertRaises(TypeError):
                first.apply(bad)
        self.assertEqual(first.apply(b"abc"), 3)

    def test_failed_partial_scan_or_merge_does_not_publish(self):
        for site in ("scan", "merge"):
            events = []

            def step(kind):
                events.append(kind)
                if kind == site and events.count(kind) == 2:
                    raise LookupError(site)

            def scan(data):
                step("scan")
                return data

            def combine(a, b):
                step("merge")
                return a + b

            r = SnapshotReducer(scan, combine)
            base = b"x" * 8192
            r.apply(base)
            events.clear()
            before = base[:-1] + b"a"
            wanted = base[:-1] + b"b"
            self.assertEqual(r.apply(before), before)
            events.clear()
            with self.assertRaisesRegex(LookupError, site):
                r.apply(wanted)
            events.clear()
            self.assertEqual(r.apply(before), before)
            self.assertEqual(events, [])
            events.extend([site] * 3)
            self.assertEqual(r.apply(wanted), wanted)

    def test_callback_stop_and_interrupt(self):
        effects = []
        def scan(data):
            effects.append(data)
            if data == b"x":
                raise StopIteration
            if data == b"y":
                raise KeyboardInterrupt
            return data
        r = SnapshotReducer(scan, bytes.__add__)
        self.assertEqual(r.apply(b"ok"), b"ok")
        with self.assertRaises(RuntimeError):
            list(map(r.apply, (b"x", b"never")))
        with self.assertRaises(KeyboardInterrupt):
            r.apply(b"y")
        self.assertEqual(r.apply(b"ok"), b"ok")
        self.assertEqual(effects, [b"ok", b"x", b"y"])

    def test_release(self):
        class Token:
            __slots__ = ("__weakref__",)

            def __eq__(self, other):
                return type(other) is Token

        r = SnapshotReducer(lambda b: Token(), lambda a, b: Token())
        old = ref(r.apply(b"first"))
        r.apply(b"second")
        gc.collect()
        self.assertIsNone(old())
        saved = ref(r.apply(b"second"))
        r.clear()
        gc.collect()
        self.assertIsNone(saved())


if __name__ == "__main__":
    unittest.main()
