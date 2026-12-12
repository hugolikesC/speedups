"""Synthetic SHA-1 tree bodies only. No Git installation or checkout needed."""

from binascii import unhexlify
from hashlib import sha1
from random import Random
import unittest

from trees import advance, parse


BLOB = b"00202f0a" + b"fc" * 16  # NUL, space, slash and LF inside the raw ID.
OTHER = b"af" * 20
DIR, FILE, EXEC, LINK, MODULE = b"40000", b"100644", b"100755", b"120000", b"160000"


def encode(entries):
    return b"".join(mode + b" " + name + b"\0" + unhexlify(oid)
                    for mode, name, oid in entries)


class Trees(unittest.TestCase):
    def setUp(self):
        self.bodies = {}
        self.children = {}
        self.requests = []

    def tree(self, *entries):
        rows = sorted(entries, key=lambda row: row[1] + (b"/" if row[0] == DIR else b""))
        body = encode(rows)
        oid = sha1(b"tree %d\0" % len(body) + body).hexdigest().encode("ascii")
        self.bodies[oid] = body
        self.children[oid] = rows
        return oid

    def read(self, ids):
        self.assertIs(type(ids), list)
        self.assertTrue(ids)
        self.requests.append(ids.copy())
        return [self.bodies[oid] for oid in ids]

    def test_parse(self):
        entries = [
            (DIR, b"first.py", BLOB), (EXEC, b"hello world.py", OTHER),
            (FILE, b"\xff\n.py", BLOB), (FILE, b".py", OTHER),
            (b"100664", b"old.py", BLOB), (b"040000", b"p", OTHER),
            (FILE, b"one.PY", OTHER), (FILE, b"not.py\n", BLOB),
            (LINK, b"skip.py", BLOB), (MODULE, b"project.py", BLOB),
            (FILE, b"readme.md", BLOB),
        ]
        self.assertEqual(parse(encode(entries)), [
            (b"first.py", "tree", BLOB), (b"hello world.py", "blob", OTHER),
            (b"\xff\n.py", "blob", BLOB), (b".py", "blob", OTHER),
            (b"old.py", "blob", BLOB), (b"p", "tree", OTHER),
        ])
        self.assertEqual(parse(b""), [])
        for body in (b"40000", b"100644 x.py", encode(entries[:1])[:-1],
                     encode([(FILE, b"a/b", BLOB)]), encode([(DIR, b"", BLOB)])):
            with self.assertRaises(ValueError):
                parse(body)

    def test_reuse_and_pruning(self):
        leaf = self.tree((EXEC, b"m.py", BLOB), (FILE, b"n.py", BLOB))
        empty = self.tree()
        mid = self.tree((DIR, b"inside", leaf), (DIR, b"nothing", empty))
        top = self.tree((DIR, b"a", leaf), (DIR, b"b", mid), (DIR, b"c", leaf),
                        (LINK, b"s.py", BLOB), (MODULE, b"g.py", OTHER))
        expected = {prefix + name: BLOB for prefix in (b"a/", b"b/inside/", b"c/")
                    for name in (b"m.py", b"n.py")}
        flat, cache, stats = advance(top, {}, self.read)
        self.assertEqual(flat, expected)
        self.assertEqual(self.requests, [[top], [leaf, mid], [empty]])
        self.assertEqual(stats, dict(trees_read=4, trees_held=4,
                                     tree_bytes=sum(map(len, self.bodies.values()))))
        flat.clear()
        self.requests.clear()
        again, same, stats = advance(top, cache, self.read)
        self.assertEqual(again, expected)
        self.assertEqual(stats, dict(trees_read=0, tree_bytes=0, trees_held=4))
        self.assertEqual(self.requests, [])
        again.clear()
        wrapper = self.tree((DIR, b"src", top), (FILE, b"q.py", OTHER))
        flat, larger, stats = advance(wrapper, same, self.read)
        self.assertEqual(flat, {b"q.py": OTHER, **{b"src/" + k: v for k, v in expected.items()}})
        self.assertEqual(self.requests, [[wrapper]])
        self.assertEqual(stats, dict(trees_read=1, tree_bytes=len(self.bodies[wrapper]), trees_held=5))

        self.requests.clear()
        flat, smaller, stats = advance(leaf, larger, self.read)
        self.assertEqual(flat, {b"m.py": BLOB, b"n.py": BLOB})
        self.assertEqual(self.requests, [])
        self.assertEqual(set(smaller), {leaf})
        self.assertEqual(set(larger), set(self.bodies))
        self.assertEqual(stats, dict(trees_read=0, tree_bytes=0, trees_held=1))
        flat, cache, stats = advance(top, smaller, self.read)
        self.assertEqual(flat, expected)
        self.assertEqual(self.requests, [[top], [mid], [empty]])
        self.assertEqual(stats["trees_read"], 3)
        self.assertEqual(set(cache), {top, mid, leaf, empty})
        self.assertEqual(advance(empty, cache, self.read)[0], {})

    def test_deep(self):
        height = 1600
        root = self.tree((FILE, b"x.py", BLOB))
        for _ in range(height):
            root = self.tree((DIR, b"p", root))
        flat, cache, stats = advance(root, {}, self.read)
        self.assertEqual(flat, {b"p/" * height + b"x.py": BLOB})
        self.assertEqual(stats["trees_read"], height + 1)
        self.assertEqual(len(cache), height + 1)

    def test_shared_without_matches(self):
        root = self.tree((LINK, b"skip.py", OTHER))
        for _ in range(50):
            root = self.tree((DIR, b"x", root), (DIR, b"y", root))
        flat, cache, stats = advance(root, {}, self.read)
        self.assertEqual(flat, {})
        self.assertEqual(stats["trees_read"], 51)
        self.assertEqual(len(cache), 51)

    def test_bad_reader(self):
        for bodies in ([], [b"", b""], [encode([(DIR, b"loop", BLOB)])]):
            with self.assertRaises(ValueError):
                advance(BLOB, {}, lambda ids: bodies)

    def test_generated(self):
        # Independent root walk over the original tuples, without cache sharing.
        rng = Random(72541)
        roots = [self.tree()]
        for i in range(80):
            entries = [(FILE, b"%d.txt" % i, BLOB)]
            for j in range(rng.randrange(6)):
                name = b"%d.py" % j
                mode = rng.choice((DIR, DIR, FILE, EXEC, LINK, MODULE))
                oid = rng.choice(roots) if mode == DIR else rng.choice((BLOB, OTHER))
                entries.append((mode, name, oid))
            roots.append(self.tree(*entries))

        def walk(oid, prefix, depth):
            depths[oid] = min(depth, depths.get(oid, depth))
            for mode, name, target in self.children[oid]:
                if mode == DIR:
                    walk(target, prefix + name + b"/", depth + 1)
                elif mode in (FILE, EXEC) and name.endswith(b".py"):
                    expected[prefix + name] = target

        cache = {}
        for root in roots + rng.choices(roots, k=100):
            self.requests.clear()
            depths, expected = {}, {}
            walk(root, b"", 0)
            missing = depths.keys() - cache.keys()
            flat, cache, stats = advance(root, cache, self.read)
            self.assertEqual(flat, expected)
            self.assertEqual(set(cache), set(depths))
            self.assertEqual(stats, dict(trees_read=len(missing), trees_held=len(cache),
                                         tree_bytes=sum(len(self.bodies[i]) for i in missing)))
            by_depth = {}
            for oid in missing:
                by_depth.setdefault(depths[oid], set()).add(oid)
            self.assertEqual([set(batch) for batch in self.requests],
                             [by_depth[d] for d in sorted(by_depth)])
            self.assertEqual(sum(map(len, self.requests)), len(missing))


if __name__ == "__main__":
    unittest.main()
