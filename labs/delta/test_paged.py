"""Independent, deterministic bytearray checks for fixed-length snapshots."""

import unittest
from dataclasses import replace
from hashlib import sha256
from random import Random
from struct import pack
from zlib import crc32

if __package__:
    from .paged import Snapshot, diff, equal, restore
else:
    from paged import Snapshot, diff, equal, restore


PAGE = 4096
BAD = (TypeError, ValueError)
BOUNDS = (IndexError, ValueError)


def pattern(n):
    return (bytes(range(256)) * ((n + 255) // 256))[:n]


def reference(original, writes):
    result = bytearray(original)
    for start, chunk in writes:
        if not 0 <= start <= start + len(chunk) <= len(result):
            raise ValueError("invalid reference write")
        result[start:start + len(chunk)] = chunk
    return bytes(result)


def positions(n):
    candidates = {0, n, n // 2}
    for mark in (1, 16, 255, 1024, PAGE, PAGE * 2, PAGE * 3, PAGE * 8, PAGE * 16, n):
        for delta in (-2, -1, 0, 1, 2):
            candidates.add(mark + delta)
    return sorted(i for i in candidates if 0 <= i <= n)


def digest(data):
    """Build the PGD1 root from flat bytes, including the empty leaf."""
    layer = [sha256(b"\x00" + data[i:i + PAGE]).digest()
             for i in range(0, max(1, len(data)), PAGE)]
    while len(layer) > 1:
        layer = [sha256(b"\x01" + b"".join(layer[i:i + 16])).digest()
                 for i in range(0, len(layer), 16)]
    return layer[0]


def frame(old, new, body=b"", *, magic=b"PGD1", size=None):
    header = pack(">4sQ32s32s", magic, len(old) if size is None else size,
                  digest(old), digest(new))
    return header + pack(">I", crc32(header + body)) + body


def encoded_run(pos, payload):
    return pack(">QH", pos, len(payload)) + payload


def expected_patch(old, new):
    """Scan only unequal pages byte by byte, independent of the XOR code."""
    body = bytearray()
    for start in range(0, len(old), PAGE):
        stop = start + PAGE
        if old[start:stop] == new[start:stop]:
            continue
        first = last = None
        for i in range(start, min(stop, len(old))):
            if old[i] == new[i]:
                continue
            if last is not None and i - last - 1 > 10:
                body.extend(encoded_run(first, new[first:last + 1]))
                first = None
            if first is None:
                first = i
            last = i
        body.extend(encoded_run(first, new[first:last + 1]))
    return frame(old, new, bytes(body))


class PageTests(unittest.TestCase):
    def verify(self, node, expected):
        self.assertIsInstance(node, Snapshot)
        self.assertEqual(len(node), len(expected))
        self.assertIsInstance(node.dump(), bytes)
        self.assertEqual(node.dump(), expected)
        self.assertIsInstance(node.read(), bytes)
        self.assertEqual(node.read(), expected)
        self.assertEqual(node.read(len(expected)), b"")
        self.assertEqual(node.read(len(expected), len(expected)), b"")
        self.assertEqual(node.read(0, 0), b"")

    def check_delta(self, source, old, target, new):
        self.assertIs(equal(source, target), old == new)
        self.assertIs(equal(target, source), old == new)
        patch = diff(source, target)
        self.assertIsInstance(patch, bytes)
        self.assertEqual(patch, expected_patch(old, new))
        independent = Snapshot.from_bytes(bytes(bytearray(old)))
        rebuilt = Snapshot.from_bytes(bytes(bytearray(new)))
        self.assertTrue(equal(source, independent))
        self.assertTrue(equal(target, rebuilt))
        self.assertEqual(diff(independent, rebuilt), patch)
        self.assertEqual(diff(source, rebuilt), patch)
        result = restore(independent, patch, max_bytes=len(new))
        self.verify(result, new)
        self.assertTrue(equal(result, target))
        self.assertEqual(diff(source, result), patch)
        self.verify(restore(result, diff(target, source)), old)
        self.verify(source, old)
        self.verify(independent, old)

    def test_empty_and_page_tails(self):
        lengths = {0, 1, 2, 3, 15, 16, 17, 255, 256, 257}
        for pages in (1, 2, 3, 4, 8, 16):
            lengths.update((PAGE * pages - 1, PAGE * pages, PAGE * pages + 1))
        for n in sorted(lengths):
            with self.subTest(length=n):
                data = pattern(n)
                base = Snapshot.from_bytes(data)
                self.verify(base, data)
                self.check_delta(base, data, base.write(n, b""), data)
                self.assertTrue(equal(base, base.update(iter(()))))
                for start in positions(n):
                    for count in (0, 1, 7, PAGE, PAGE + 1):
                        stop = min(n, start + count)
                        self.assertEqual(base.read(start, stop), data[start:stop])
                if n:
                    changed = bytes([data[-1] ^ 255])
                    self.check_delta(base, data, base.write(n - 1, changed),
                                     data[:-1] + changed)

    def test_overlaps_reverts_and_identical_pages(self):
        n = 4 * PAGE + 13
        data = pattern(n)
        base = Snapshot.from_bytes(data)
        edits = [
            (n, b""), (PAGE - 2, b"ABCDEF"), (PAGE - 1, b"xy"),
            (2 * PAGE, b"\x00" * PAGE), (2 * PAGE - 3, b"Z" * (PAGE + 8)),
            (PAGE, b"overlap"), (PAGE, b"short"), (0, b"first"),
            (n - 13, b"last-13-bytes"), (n - 4, b"tail"),
            (2 * PAGE + 37, b"1"), (2 * PAGE + 37, b"2"), (n, b""),
        ]
        new = reference(data, edits)
        together = base.update(iter(edits))
        direct, frame_bytes = base.transact(iter(edits))
        self.assertTrue(equal(together, direct))
        self.assertEqual(frame_bytes, expected_patch(data, new))
        single = base
        for at, body in edits:
            single = single.write(at, body)
        self.verify(together, new)
        self.verify(single, new)
        self.assertTrue(equal(together, single))
        self.assertEqual(diff(base, together), diff(base, single))
        self.check_delta(base, data, together, new)
        self.check_delta(base, data, together.write(0, data), data)
        # The same bytes on different pages must never alias writable buffers.
        sibling = base.write(PAGE + 8, b"X")
        self.assertEqual(sibling.read(8, 9), data[8:9])
        self.assertEqual(sibling.read(2 * PAGE + 8, 2 * PAGE + 9), data[8:9])
        self.assertEqual(sibling.read(PAGE + 8, PAGE + 9), b"X")
        self.verify(base, data)

    def test_branch_content_determines_patch(self):
        data = b"\x00" * (3 * PAGE + 7)
        base = Snapshot.from_bytes(data)
        # Widely separated one-byte edits within a page, boundary-crossing
        # changes, a one-byte final write, and a reverted intermediate edit.
        edits = [(1, b"a"), (PAGE - 9, b"b"), (PAGE - 1, b"AB"),
                 (2 * PAGE + 11, b"c"), (len(data) - 1, b"d")]
        expected = reference(data, edits)
        left = base.update(edits)
        right = base.update(reversed(edits)).write(PAGE + 7, b"x").write(PAGE + 7, b"\x00")
        self.assertTrue(equal(left, right))
        self.assertEqual(diff(base, left), diff(base, right))
        self.check_delta(left, expected, right, expected)
        self.check_delta(base, data, right, expected)
        fork = base.write(PAGE - 1, b"AC")
        self.check_delta(left, expected, fork, reference(data, [(PAGE - 1, b"AC")]))
        moved = base.update([(start + 1, chunk) for start, chunk in edits[:-1]])
        self.assertFalse(equal(moved, left))

    def test_large_sparse_document(self):
        boundary = 16**2 * PAGE
        for n in (boundary - 1, boundary, boundary + 1, 257 * PAGE + 19):
            with self.subTest(length=n):
                data = bytes(n)
                base = Snapshot.from_bytes(data)
                updates = [(0, b"!"), (31 * PAGE - 1, b"two"),
                           (128 * PAGE, b"test"), (n - 1, b"\xff")]
                if n > boundary:
                    updates.insert(1, (boundary - 2, b"xyz"))
                target = base.update(updates)
                expected = reference(data, updates)
                self.check_delta(base, data, target, expected)
                self.assertEqual(target.read(31 * PAGE - 4, 31 * PAGE + 4),
                                 expected[31 * PAGE - 4:31 * PAGE + 4])
                self.assertEqual(target.read(n - 5, None), expected[-5:])

    def test_gap_threshold_and_dense_patch(self):
        data = bytes(2 * PAGE + 1)
        base = Snapshot.from_bytes(data)
        for gap in (0, 1, 9, 10, 11, 12, 13, PAGE - 2):
            with self.subTest(unchanged_bytes=gap):
                edits = [(0, b"\x80"), (gap + 1, b"\x01"),
                         (PAGE, b"\x01"), (PAGE + gap + 1, b"\x80")]
                new = reference(data, edits)
                self.check_delta(base, data, base.update(edits), new)
        # Full replacement reaches the decoder's inclusive size limit.
        dense = b"\xff" * len(data)
        self.check_delta(base, data, base.write(0, dense), dense)
        self.assertEqual(len(expected_patch(data, dense)), 80 + len(data) + 3 * 10)

    def test_digest_match_is_only_a_prefilter(self):
        base = Snapshot.from_bytes(pattern(17 * PAGE + 5))
        other = base.write(16 * PAGE, b"!")
        # Simulate an equal root digest without modifying either hierarchy.
        forged = replace(other, _root=other._root._replace(digest=base._root.digest))
        self.assertFalse(equal(base, forged))
        self.assertFalse(equal(forged, base))
        self.assertTrue(diff(base, forged)[80:])

    def test_random_branches_and_replica(self):
        for n in (0, 1, 257, PAGE - 1, PAGE, PAGE + 1, 3 * PAGE + 7, 9 * PAGE + 3):
            rng = Random(31017 + n)
            original = rng.randbytes(n)
            trunk = Snapshot.from_bytes(original)
            versions = [(trunk, original)]
            replica = Snapshot.from_bytes(original)
            edges = positions(n)
            for step in range(48):
                source, old = versions[-1]
                stem, content = rng.choice(versions)
                if step % 5 == 0:
                    stem = Snapshot.from_bytes(content)
                updates = []
                for _ in range(rng.randrange(6)):
                    pos = rng.choice(edges) if rng.randrange(2) else rng.randrange(n + 1)
                    size = min(n - pos, rng.choice([0, 1, 2, 15, 73, PAGE - 1, PAGE + 3]))
                    payload = rng.randbytes(size) if rng.randrange(3) else bytes(size)
                    updates.append((pos, payload))
                target = stem.update(iter(updates))
                direct, patch = stem.transact(iter(updates))
                self.assertTrue(equal(target, direct))
                self.assertEqual(diff(stem, target), patch)
                expected = reference(content, updates)
                self.verify(target, expected)
                self.verify(stem, content)
                start = rng.choice(edges)
                stop = rng.randrange(start, n + 1)
                self.assertEqual(target.read(start, stop), expected[start:stop])
                if step % 6 == 0:
                    self.check_delta(source, old, target, expected)
                replica = restore(replica, diff(source, target))
                self.assertTrue(equal(replica, target))
                self.verify(replica, expected)
                versions.append((target, expected))
                if len(versions) > 10:
                    versions.pop(1)
            self.verify(trunk, original)

    def test_strict_read_write_bounds(self):
        for n in (0, 5, PAGE + 1):
            data = pattern(n)
            base = Snapshot.from_bytes(data)
            for start, stop in ((-1, 0), (0, n + 1), (1, 0), (n + 1, n + 1),
                                (0, -1), (n + 1, None), (0, 2**80)):
                with self.assertRaises(BOUNDS):
                    base.read(start, stop)
            for pos, body in ((-1, b""), (-1, b"X"), (n + 1, b""),
                              (n, b"x"), (0, b"x" * (n + 1)), (2**80, b"")):
                with self.assertRaises(BOUNDS):
                    base.write(pos, body)
            for wrong in (True, 1.0, "0", None):
                with self.assertRaises(BAD):
                    base.read(wrong)
                with self.assertRaises(BAD):
                    base.write(wrong, b"")
            for wrong in (1, [1], "x", bytearray(b"x"), None):
                with self.assertRaises(BAD):
                    Snapshot.from_bytes(wrong)
                with self.assertRaises(BAD):
                    base.write(0, wrong)
            self.verify(base, data)

    def test_atomic_update_failure(self):
        data = pattern(PAGE + 1)
        base = Snapshot.from_bytes(data)
        sibling = base.write(0, b"!")
        prior = diff(base, sibling)

        def interrupted():
            yield (0, b"change in first page")
            yield (PAGE - 1, b"xx")
            raise RuntimeError("simulated producer failure")

        with self.assertRaises(RuntimeError):
            base.update(interrupted())
        with self.assertRaises(RuntimeError):
            base.transact(interrupted())
        for bad in ((-1, b"x"), (PAGE, b"xx"), (0, "text"), (0,), (0, b"a", b"b"), None):
            with self.assertRaises((IndexError, ValueError, TypeError)):
                base.update([(0, b"new"), bad])
        self.verify(base, data)
        self.verify(sibling, b"!" + data[1:])
        self.assertEqual(diff(base, sibling), prior)
        self.verify(base.update([(PAGE, b"q")]), data[:-1] + b"q")

    def test_lengths_and_limits(self):
        for n in (0, 1, PAGE + 5):
            base = Snapshot.from_bytes(bytes(n))
            other = Snapshot.from_bytes(bytes(n + 1))
            self.assertFalse(equal(base, other))
            with self.assertRaises(ValueError):
                diff(base, other)
            target = base.write(n - 1, b"X") if n else base
            patch = diff(base, target)
            self.assertTrue(equal(restore(base, patch, max_bytes=n), target))
            with self.assertRaises(ValueError):
                restore(other, patch)
            if n:
                with self.assertRaises(ValueError):
                    restore(base, patch, max_bytes=n - 1)
            for limit in (-1, True, 4.5, "50"):
                with self.assertRaises(BAD):
                    restore(base, patch, max_bytes=limit)

    def test_corruption_truncation_and_stale_base(self):
        data = b"a" * (PAGE + 1)
        base = Snapshot.from_bytes(data)
        target = base.update([(0, b"X"), (PAGE, b"Y")])
        patch = diff(base, target)
        for wrong in (base.write(50, b"b"), base.write(0, b"z"), target):
            with self.assertRaises(ValueError):
                restore(wrong, patch)
        for n in positions(len(patch))[:-1]:
            with self.assertRaises(ValueError):
                restore(base, patch[:n])
            for bit in (1, 128):
                edited = patch[:n] + bytes([patch[n] ^ bit]) + patch[n + 1:]
                with self.assertRaises(ValueError):
                    restore(base, edited)
        for extra in (b"\x00", b"\n", patch):
            with self.assertRaises(ValueError):
                restore(base, patch + extra)
        for wrong in (None, 0, "delta", bytearray(patch)):
            with self.assertRaises(BAD):
                restore(base, wrong)
        self.verify(base, data)
        self.assertTrue(equal(restore(base, patch), target))

    def test_checked_malformed_frames(self):
        # Recompute every checksum so damaged fields reach the decoder.
        old = bytes(PAGE + 3)
        base = Snapshot.from_bytes(old)
        prefix = encoded_run(3, b"A")
        new = reference(old, [(3, b"A")])
        valid = frame(old, new, prefix)
        self.verify(restore(base, valid), new)
        for label, patch in (
            ("magic", frame(old, new, prefix, magic=b"PGD0")),
            ("length", frame(old, new, prefix, size=2**64 - 1)),
            ("wrong base", frame(new, new, prefix)),
            ("wrong result", frame(old, old, prefix)),
            ("omitted writes", frame(old, new)),
            ("short header", frame(old, new, prefix + bytes(9))),
            ("short payload", frame(old, new, prefix + pack(">QH", 7, 2) + b"X")),
            ("empty write", frame(old, new, prefix + encoded_run(5, b""))),
            ("duplicate", frame(old, new, prefix + prefix)),
            ("overlap", frame(old, new, encoded_run(2, b"\x00A") + prefix)),
            ("descending", frame(old, new, prefix + encoded_run(0, b"\0"))),
            ("crossing", frame(old, new, prefix + encoded_run(PAGE - 1, b"\0\0"))),
            ("past end", frame(old, new, prefix + encoded_run(len(old), b"A"))),
            ("huge start", frame(old, new, prefix + encoded_run(2**64 - 1, b"A"))),
            ("huge length", frame(old, new, prefix + pack(">QH", 9, 65535))),
        ):
            with self.subTest(invalid=label):
                with self.assertRaises(ValueError):
                    restore(base, patch)
                self.verify(base, old)
        # Sorted, disjoint writes with correct digests, but too much overhead.
        tiny = bytes(32)
        body = b"".join(encoded_run(i, b"X") for i in range(32))
        with self.assertRaises(ValueError):
            restore(Snapshot.from_bytes(tiny), frame(tiny, b"X" * 32, body))
        self.verify(restore(base, valid), new)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PageTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("paged snapshot checks failed")
    return result.testsRun


if __name__ == "__main__":
    run()
