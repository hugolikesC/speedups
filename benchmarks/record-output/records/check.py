"""Synthetic bare-repository checks against the original per-snapshot worker."""

from hashlib import sha1
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import records


def worker():
    # snapshot.py temporarily places the trusted lab's own helpers on sys.path.
    before = sys.path.copy()
    try:
        return run_path(str(records._RESTART / "snapshot.py"))
    finally:
        sys.path[:] = before


class Fixture:
    def __init__(self, root):
        self.cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
                    "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "--bare", "--quiet", "--template=", "--object-format=sha1")

    def git(self, *args, data=b""):
        return subprocess.check_output([*self.cmd, *args], env=self.env, input=data).strip()

    def blob(self, data):
        return self.git("hash-object", "-w", "--stdin", data=data)

    def tree(self, entries):
        rows = []
        for name, mode, oid in entries:
            kind = {b"040000": b"tree", b"160000": b"commit"}.get(mode, b"blob")
            rows.append(mode + b" " + kind + b" " + oid + b"\t" + name + b"\0")
        return self.git("mktree", "-z", data=b"".join(rows))

    def commit(self, entries):
        who = b"Fixture <fixture@example.invalid> 1700000000 +0000\n"
        raw = b"tree " + self.tree(entries) + b"\nauthor " + who + b"committer " + who + b"\n\ninput\n"
        return self.git("hash-object", "-w", "-t", "commit", "--stdin", data=raw).decode()


def leading_zero():
    for n in range(10000):
        data = f"x = {n}\n".encode()
        obj = b"blob " + str(len(data)).encode() + b"\0" + data
        if sha1(obj, usedforsecurity=False).digest()[0] == 0:
            return data
    raise AssertionError("fixture construction failed")


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        git = Fixture(cls.root)
        cls.worker = worker()
        cls.empty = git.commit([])
        code = git.blob("class Café:\n    pass\nasync def f():\n\tpass".encode("utf-8"))
        broken = git.blob(b"def broken(:\n")
        left, right = git.blob(b"x=1\n"), git.blob(b"y=2\n")
        noisy = git.blob(b"raise AssertionError('must never be executed')\n")
        padded = git.blob(leading_zero())
        if not padded.startswith(b"00"):
            raise AssertionError("expected a leading zero byte")
        child = git.tree([(b"\xff\t\n.py", b"100755", code), (b"omit.py", b"120000", noisy)])
        cls.a = git.commit([(b"src", b"040000", child), (b"copy.py", b"100644", code),
                            (b"broken.py", b"100644", broken), (b"zero.py", b"100644", padded),
                            (b"a.py", b"100644", left), (b"b.py", b"100644", right),
                            (b"unused.PY", b"100644", noisy), (b"snapshot.py", b"100644", noisy),
                            (b"module.py", b"160000", cls.empty.encode())])
        cls.b = git.commit([(b"moved.py", b"100644", code), (b"a.py", b"100755", right)])
        cls.ids = {
            cls.empty: {},
            cls.a: {b"src/\xff\t\n.py": code, b"copy.py": code, b"zero.py": padded,
                    b"broken.py": broken, b"a.py": left, b"b.py": right, b"snapshot.py": noisy},
            cls.b: {b"moved.py": code, b"a.py": right},
        }

    def test_both_jobs(self):
        revs = [self.b, self.a, self.empty, self.b, self.b]
        for job in ("lines", "structure"):
            with patch.dict(os.environ, {"GIT_DIR": str(self.root / "unused")}):
                sample, expected = records.build(self.root, revs, job)
            for rev, (names, answers), wire in zip(revs, sample, expected, strict=True):
                self.assertIs(type(names), dict)
                self.assertIs(type(answers), dict)
                self.assertTrue(all(type(k) is str and type(v) is int for k, v in names.items()))
                self.assertTrue(all(type(k) is int for k in answers))
                self.assertEqual(answers.keys(), set(names.values()))
                restored = {bytes.fromhex(p): key.to_bytes(20, "big").hex().encode()
                            for p, key in names.items()}
                self.assertEqual(restored, self.ids[rev])
                rows = [[p, answers[names[p]]] for p in sorted(names)]
                self.assertEqual(rows, json.loads(wire))
                self.assertEqual(self.worker["encode"](rows), wire)
                fresh, _ = self.worker["one"](self.root, rev, job)
                self.assertEqual(self.worker["encode"](fresh[0]), wire)
                self.assertEqual(wire.count(b"\n"), 1)
                self.assertTrue(wire.endswith(b"\n") and wire.isascii())
            self.assertEqual(expected[2], b"[]\n")
            self.assertEqual(sample[0], sample[-1])
            self.assertIsNot(sample[0][0], sample[-1][0])
            self.assertIsNot(sample[0][1], sample[-1][1])
            names, answers = sample[1]
            x, y = names[b"a.py".hex()], names[b"b.py".hex()]
            self.assertNotEqual(x, y)
            self.assertEqual(answers[x], answers[y])
            self.assertEqual(names[b"copy.py".hex()], sample[0][0][b"moved.py".hex()])
            if job == "structure":
                self.assertIn(b"Caf\\u00e9", expected[1])
                self.assertEqual(answers[names[b"broken.py".hex()]][0], "syntax")

    def test_no_lookahead(self):
        seen = []
        frame = records._frame

        def observe(*args):
            result = frame(*args)
            seen.append(args[2])
            return result

        def online():
            yield self.b
            self.assertEqual(seen, [self.b])
            yield self.empty
            self.assertEqual(seen, [self.b, self.empty])

        with patch.object(records, "_frame", observe):
            records.build(self.root, online(), "lines")

    def test_invalid(self):
        self.assertEqual(records.build(self.root, [], "structure"), ([], []))
        for ids, job in ((["HEAD"], "lines"), (["a" * 39], "lines"), ([], "other")):
            with self.assertRaises(ValueError):
                records.build(self.root, ids, job)


if __name__ == "__main__":
    unittest.main()
