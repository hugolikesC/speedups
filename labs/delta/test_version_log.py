"""Local differential tests for persistent versioned JSON logs. Python 3.10+."""

import json
import struct
import unittest
from copy import copy, deepcopy
from dataclasses import replace
from hashlib import sha256
from random import Random

if __package__:
    from .version_log import ROOT, common, diff, equal, load, restore, shared
else:
    from version_log import ROOT, common, diff, equal, load, restore, shared


# Independent, flat reference representation. Do not inspect cursor internals.
HEADER = struct.Struct(">4sQ32s32s")


def encode(event):
    return (json.dumps(event, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def lines(events):
    return tuple(map(encode, events))


def identity(encoded):
    digest = sha256(b"JLD1").digest()
    for line in encoded:
        digest = sha256(digest + line).digest()
    return digest


def lcp(a, b):
    for i, (u, v) in enumerate(zip(a, b)):
        if u != v:
            return i
    return min(len(a), len(b))


def event(i):
    text = ("", 'quote " and slash \\', "雪🥝", "é", "e\u0301",
            "\u0000\n\t", "a\u0085b\u2028c\u2029d")[i % 7]
    return {"n": i, "text": text, "detail": [None, False, {"value": i / 2}]}


def branch_positions(n):
    return sorted({0, n, *(i for k in range(n.bit_length() + 1)
                            for i in (2**k - 1, 2**k, 2**k + 1) if i <= n)})


class VersionLogTests(unittest.TestCase):
    def check_cursor(self, cursor, encoded):
        expected = b"".join(encoded)
        self.assertEqual(len(cursor), len(encoded))
        self.assertEqual(cursor.byte_size, len(expected))
        self.assertEqual(cursor.dump(), expected)
        self.assertEqual(lines(cursor.items()), encoded)

    def check_pair(self, base, old, target, new, shared_count):
        keep = lcp(old, new)
        for a, b in ((base, target), (target, base)):
            self.assertEqual(shared(a, b), shared_count)
            self.assertEqual(common(a, b), keep)
            self.assertIs(equal(a, b), old == new)
        patch = diff(base, target)
        header = HEADER.pack(b"JLD1", keep, identity(old), identity(new))
        self.assertEqual(patch, header + b"".join(new[keep:]))
        result = restore(base, patch, max_bytes=sum(map(len, new)))
        self.check_cursor(result, new)
        self.assertIs(result.prefix(keep), base.prefix(keep))
        self.assertTrue(equal(result, target))
        self.assertEqual(diff(base, result), patch)
        self.assertTrue(equal(restore(result, diff(target, base)), base))

    def test_empty_and_snapshots(self):
        self.assertIs(load(b""), ROOT)
        self.check_pair(ROOT, (), ROOT, (), 0)
        values = [event(i) for i in range(12)]
        expected = lines(values)
        cursor = ROOT.extend(v for v in values)
        values[0]["detail"][-1]["value"] = 9
        values.reverse()
        detached = cursor.items()
        detached[1]["detail"].clear()
        detached.clear()
        self.check_cursor(cursor, expected)
        for count in range(len(cursor) + 1):
            self.check_cursor(cursor.prefix(count), expected[:count])
            self.assertIs(cursor.prefix(count).prefix(count), cursor.prefix(count))
        self.assertIs(cursor.prefix(0), ROOT)
        self.assertIs(cursor.prefix(len(cursor)), cursor)
        self.check_pair(cursor, expected, load(cursor.dump()), expected, 0)

    def test_copy_and_distinct_roots(self):
        branch = ROOT.extend({"n": i} for i in range(2049))
        for cursor in (ROOT, branch.prefix(1), branch):
            self.assertIs(copy(cursor), cursor)
            self.assertIs(deepcopy(cursor), cursor)
        fresh = replace(ROOT)
        self.assertIsNot(fresh, ROOT)
        self.check_pair(ROOT, (), fresh, (), 0)
        items = [event(i) for i in range(35)]
        same = lines(items)
        left = ROOT.extend(items)
        right = fresh.extend(items)
        self.check_pair(left, same, right, same, 0)
        self.check_pair(left, same, right.prefix(17), same[:17], 0)
        changed = right.prefix(15).append({"new": 0}).extend(items[16:])
        self.check_pair(left, same, changed, lines(changed.items()), 0)
        self.check_pair(left, same, replace(left), same, len(left) - 1)

    def test_equal_verifies_bytes_after_digest_prefilter(self):
        # Simulate matching metadata without requiring a hash collision.
        left = ROOT.extend([{"x": 0}, {"x": 2}])
        right = ROOT.extend([{"x": 1}, {"x": 2}])
        same_metadata = replace(right, _digest=left._digest)
        self.assertFalse(equal(left, same_metadata))
        self.assertEqual(common(left, same_metadata), 0)

    def test_incremental_source_and_interrupted_extend(self):
        # A streaming producer can reuse one mutable dictionary between yields.
        def source():
            value = {"n": [0]}
            for i in range(10):
                value["n"][0] = i
                yield value

        base = ROOT.extend(source())
        expected = lines({"n": [i]} for i in range(10))
        self.check_cursor(base, expected)

        def interrupted():
            yield event(4)
            raise RuntimeError("simulated producer failure")

        with self.assertRaises(RuntimeError):
            base.extend(interrupted())
        with self.assertRaises((TypeError, ValueError)):
            base.extend([event(5), {"n": [float("nan")]}])
        self.check_cursor(base, expected)
        self.check_cursor(base.append(event(3)), expected + (encode(event(3)),))

    def test_order_types_and_reconvergence(self):
        # Python equality alone cannot distinguish these encodings.
        for left, right in [
                ({"x": True}, {"x": 1}), ({"x": 1}, {"x": 1.0}),
                ({"x": -0.0}, {"x": 0.0}),
                ({"x": 2, "y": 1}, {"y": 1, "x": 2}),
                ({"v": [{"a": 1, "b": 2}]}, {"v": [{"b": 2, "a": 1}]}),
                ({"x": "é"}, {"x": "e\u0301"})]:
            base = ROOT.append({})
            a = base.extend([event(1), left, event(2), event(2)])
            b = base.extend([event(1), right, event(2), event(2)])
            self.check_pair(a, lines(a.items()), b, lines(b.items()), 1)
            self.assertEqual(common(a, b), 2)
            self.assertFalse(equal(a, b))

    def test_forks_and_independent_rebuilds(self):
        records = [event(i % 3) for i in range(67)]
        old = lines(records)
        trunk = ROOT.extend(records)
        for n in range(len(records) + 1):
            prefix = trunk.prefix(n)
            self.check_pair(trunk, old, prefix, old[:n], n)
            tail = records[n:n + 4] + [event(99)] + records[n + 5:]
            target = prefix.extend(tail)
            self.check_pair(trunk, old, target, old[:n] + lines(tail), n)
            copied = load(target.dump())
            self.check_pair(trunk, old, copied, old[:n] + lines(tail), 0)

    def test_deep_log_and_long_truncation(self):
        n = 8193
        old = lines({"i": i} for i in range(n))
        trunk = load(b"".join(old))
        self.check_cursor(trunk, old)
        for pos in branch_positions(n):
            cut = trunk.prefix(pos)
            self.assertEqual(shared(cut, trunk), pos)
            self.assertEqual(common(trunk, cut), pos)
            self.assertEqual(len(diff(trunk, cut)), HEADER.size)
            self.assertIs(restore(trunk, diff(trunk, cut)), cut)
            fork = cut.append({"i": -1})
            self.assertEqual(shared(fork, trunk), pos)
            self.assertEqual(common(fork, trunk), pos)
            self.assertEqual(len(diff(trunk, fork)), HEADER.size + len(encode({"i": -1})))
        copy = load(trunk.dump())
        self.assertEqual(shared(trunk, copy), 0)
        self.assertEqual(common(trunk, copy), n)
        self.assertTrue(equal(trunk, copy))
        # A differing event surrounded by thousands of equal, copied entries.
        changed = copy.prefix(2049).append({"i": -1}).extend(
            {"i": i} for i in range(2050, n))
        self.assertEqual(common(trunk, changed), 2049)
        self.assertFalse(equal(trunk, changed))

    def test_random_branch_replication(self):
        # Integers model the ancestry of individual append operations.
        seen = set()
        for seed in (17, 391, 9217):
            rng = Random(seed)
            versions = [(ROOT, (), ())]
            fresh = iter(range(1_000_000))
            replica = ROOT
            for _ in range(180):
                base, old, ancestry = versions[-1]
                source, data, lineage = rng.choice(versions)
                n = rng.randrange(len(data) + 1)
                op = rng.randrange(6)
                if op == 0:
                    target, new, ids = source, data, lineage
                elif op == 1:
                    target = load(source.dump())
                    new, ids = data, tuple(next(fresh) for _ in data)
                else:
                    if op in (2, 3):
                        source, data, lineage = base, old, ancestry
                        n = len(old) if op == 2 else rng.randrange(len(old) + 1)
                    extra = [event(rng.randrange(8)) for _ in range(rng.randrange(7))]
                    if op == 5:
                        extra = []
                    target = source.prefix(n).extend(extra)
                    new = data[:n] + lines(extra)
                    ids = lineage[:n] + tuple(next(fresh) for _ in extra)
                k = lcp(old, new)
                seen.add("equal" if old == new else "append" if k == len(old)
                         else "truncate" if k == len(new) else "fork")
                self.check_pair(base, old, target, new, lcp(ancestry, ids))
                replica = restore(replica, diff(base, target))
                self.check_cursor(replica, new)
                versions.append((target, new, ids))
                if len(versions) > 40:
                    versions.pop(1)
        self.assertEqual(seen, {"equal", "append", "truncate", "fork"})

    def test_wrong_base_missing_or_corrupt_bytes(self):
        base = ROOT.extend([{"n": 1}, {"n": 2}])
        target = base.prefix(1).append({"n": 3})
        patch = diff(base, target)
        # Same length and retained prefix, differing only in the discarded entry.
        wrong = base.prefix(1).append({"n": 4})
        for other in (ROOT, wrong, target, base.append({})):
            with self.assertRaises(ValueError):
                restore(other, patch)
        for n in range(len(patch)):
            with self.assertRaises(ValueError):
                restore(base, patch[:n])
            for bit in (1, 128):
                altered = patch[:n] + bytes([patch[n] ^ bit]) + patch[n + 1:]
                with self.assertRaises(ValueError):
                    restore(base, altered)
        for extra in (b"\n", b"{}", b"{}\n", patch):
            with self.assertRaises(ValueError):
                restore(base, patch + extra)
        self.check_cursor(base, lines([{"n": 1}, {"n": 2}]))
        self.assertTrue(equal(restore(load(base.dump()), patch), target))

    def test_size_limit_is_final_encoded_size(self):
        base = ROOT.extend([event(i) for i in range(20)])
        for target in (ROOT, base, base.prefix(2), base.prefix(3).append({"雪": "🐟"})):
            patch = diff(base, target)
            size = len(target.dump())
            self.assertTrue(equal(restore(base, patch, max_bytes=size), target))
            if size:
                with self.assertRaises(ValueError):
                    restore(base, patch, max_bytes=size - 1)
        for limit in (-1, True, 1.5, "0"):
            with self.assertRaises((TypeError, ValueError)):
                restore(ROOT, diff(ROOT, ROOT), max_bytes=limit)

    def test_large_record_and_impossible_keep(self):
        big = {"text": "雪" * 65536, "n": 1 << 1024}
        cursor = ROOT.append(big)
        encoded = lines([big])
        self.check_cursor(load(cursor.dump()), encoded)
        delta = diff(ROOT, cursor)
        self.assertIsInstance(delta, bytes)
        count = len(encoded[0])
        with self.assertRaises(ValueError):
            restore(ROOT, delta, max_bytes=count - 1)
        self.assertTrue(equal(restore(ROOT, delta, max_bytes=count), cursor))
        impossible = HEADER.pack(b"JLD1", 2**64 - 1, identity(encoded), identity(()))
        with self.assertRaises(ValueError):
            restore(cursor, impossible)

    def test_nested_record_rebuild(self):
        # Some runtimes impose a lower limit in the JSON codec itself.
        raw = b'{"x":' + b'[' * 1100 + b'0' + b']' * 1100 + b'}\n'
        try:
            self.assertEqual(encode(json.loads(raw)), raw)
        except RecursionError:
            self.skipTest("The standard JSON codec limits nesting on this runtime")
        cursor = load(raw)
        self.assertEqual(ROOT.extend(cursor.items()).dump(), raw)
        self.assertEqual(restore(ROOT, diff(ROOT, cursor)).dump(), raw)

    def test_nested_validation_paths(self):
        # Shared containers are legal outside the current ancestry path.
        leaf = {"v": [None, False, 1, -0.0, "text"]}
        row = {"x": [leaf, {"next": leaf}], "y": leaf}
        self.assertEqual(ROOT.append(row).dump(), encode(row))
        leaf["back"] = row
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            ROOT.append(row)
        # Invalid Python values must still fail before JSON can coerce them.
        for invalid in ({3: "number key"}, (1, 2), b"bytes"):
            for _ in range(1100):
                invalid = [invalid]
            with self.assertRaises(TypeError):
                ROOT.append({"child": invalid})

    def test_exact_type_validation(self):
        class Similar(type):
            def __eq__(cls, other):
                return other is int

        class ForeignTuple(tuple, metaclass=Similar):
            pass

        with self.assertRaises(TypeError):
            ROOT.append({"v": ForeignTuple([1, 2])})

    def test_malformed_input_and_noncanonical_wire(self):
        cyclic = []
        cyclic.append(cyclic)
        for value in (None, True, "event", [], {1: 2}, {"x": {3: "key"}},
                      {"x": b"x"}, {"x": (1, 2)}, {"x": cyclic},
                      {"x": float("inf")}, {"x": [float("nan")]}, {"x": -float("inf")}):
            with self.assertRaises((TypeError, ValueError)):
                ROOT.append(value)
        for bad in (b"{}", b"\n", b"{}\r\n", b'{"a": 1}\n', b'{"x":1,"x":2}\n',
                    b'{"x":NaN}\n', b'{"x":Infinity}\n', b'{"x":1e999}\n',
                    b'{"x":"\\u0061"}\n', b'{"x":"\\ud800"}\n',
                    b'{"x":"\xff"}\n', b"[]\n", b"null\n", b"{}\n{}"):
            with self.assertRaises(ValueError):
                load(bad)
            # Supply a matching chain digest to exercise format checks separately.
            forged = HEADER.pack(b"JLD1", 0, identity(()), identity((bad,))) + bad
            with self.assertRaises(ValueError):
                restore(ROOT, forged)
        for bad in ("{}", bytearray(b"{}\n"), None):
            with self.assertRaises((TypeError, ValueError)):
                load(bad)
            with self.assertRaises((TypeError, ValueError)):
                restore(ROOT, bad)
        for n in (-1, 1, False, 0.0, "0"):
            with self.assertRaises((TypeError, ValueError)):
                ROOT.prefix(n)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(VersionLogTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("version log checks failed")
    return result.testsRun


if __name__ == "__main__":
    run()
