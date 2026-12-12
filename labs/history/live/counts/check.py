"""Synthetic Git objects only. No checkout, hooks, archived imports or network."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from counts import expected


class Fixture:
    def __init__(self, root):
        self.root = root
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CEILING_DIRECTORIES=str(root.parent), GIT_NO_LAZY_FETCH="1")
        self.git("init", "--bare", "--quiet", "--template=", "--object-format=sha1")

    def git(self, *args, data=b""):
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-c", "protocol.allow=never", "-c", "core.fsmonitor=false", *args]
        return subprocess.check_output(cmd, cwd=self.root, env=self.env, input=data).strip()

    def blob(self, data):
        return self.git("hash-object", "-w", "--stdin", data=data)

    def tree(self, *entries):
        records = []
        size = 0
        for mode, name, oid in entries:
            kind = {b"040000": b"tree", b"160000": b"commit"}.get(mode, b"blob")
            records.append(mode + b" " + kind + b" " + oid + b"\t" + name + b"\0")
            # Raw tree entry = octal mode, space, name, NUL, binary SHA-1.
            size += len(mode.lstrip(b"0")) + 1 + len(name) + 1 + 20
        return self.git("mktree", "-z", data=b"".join(records)), size

    def commit(self, tree, label):
        who = b"Fixture <fixture@example.invalid> 1000000000 +0000\n"
        raw = b"tree " + tree + b"\nauthor " + who + b"committer " + who + b"\n" + label + b"\n"
        return self.git("hash-object", "-w", "-t", "commit", "--stdin", data=raw).decode()


class Tests(unittest.TestCase):
    def test_counts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            f = Fixture(root)
            a, b, c = b"\xff\0", b"class C: pass\n", b"# stored as data\n\t"
            x, y, z = map(f.blob, (a, b, c))
            empty, _ = f.tree()
            e = f.commit(empty, b"empty")
            leaf, leaf_size = f.tree((b"100755", b"\xff\t\n.py", x),
                                     (b"100644", b"copy.py", x),
                                     (b"100644", b"unselected.PY", y))
            assets, asset_size = f.tree((b"100644", b"notes.txt", z),
                                        (b"120000", b"alias.py", y))
            nested, nested_size = f.tree((b"040000", b"subdir", leaf))
            t1, s1 = f.tree((b"040000", b"left", nested), (b"040000", b"right", leaf),
                            (b"040000", b"assets.py", assets), (b"100644", b"one.py", y),
                            (b"160000", b"other.py", e.encode()))
            t2, s2 = f.tree((b"040000", b"moved", leaf), (b"040000", b"a", assets),
                            (b"100644", b"new name.py", x))
            t3, s3 = f.tree((b"040000", b"a", assets), (b"100644", b"one.py", y),
                            (b"100644", b"two.py", z))
            u, v = f.commit(t1, b"one"), f.commit(t2, b"two")
            w, v2 = f.commit(t3, b"three"), f.commit(t2, b"same tree")
            former_child = f.commit(assets, b"previous subtree as root")
            ids = [u, v, v, v2, w, u, former_child, e, e, v, u]
            with patch.dict(os.environ, {"GIT_DIR": str(root / "unrelated")}):
                rows = expected(root, ids)
            fields = ("paths", "checks", "payload_bytes", "trees_read", "tree_bytes", "trees_held")
            reference = [
                (5, 2, len(a) + len(b), 4, s1 + nested_size + leaf_size + asset_size, 4),
                (3, 0, 0, 1, s2, 3),
                (3, 0, 0, 0, 0, 3),
                (3, 0, 0, 0, 0, 3),
                (2, 2, len(b) + len(c), 1, s3, 2),
                (5, 1, len(a), 3, s1 + nested_size + leaf_size, 4),
                (0, 0, 0, 0, 0, 1),
                (0, 0, 0, 1, 0, 1),
                (0, 0, 0, 0, 0, 1),
                (3, 1, len(a), 3, s2 + leaf_size + asset_size, 3),
                (5, 1, len(b), 2, s1 + nested_size, 4),
            ]
            self.assertEqual(rows, [dict(zip(fields, r)) for r in reference])
            self.assertTrue(all(type(x) is int for row in rows for x in row.values()))
            self.assertEqual(expected(root, [u]), rows[:1])
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                expected(root, [t1.decode()])

    def test_ids(self):
        with patch.object(subprocess, "run", side_effect=AssertionError("unexpected Git process")):
            self.assertEqual(expected(Path("."), []), [])
            for invalid in ("HEAD", "A" * 40, "f" * 39, "g" * 40, "f" * 64, b"0" * 40):
                with self.assertRaises(ValueError):
                    expected(Path("."), ["a" * 40, invalid])


if __name__ == "__main__":
    unittest.main()
