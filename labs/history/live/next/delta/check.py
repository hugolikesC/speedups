"""Small synthetic Git and wire checks in a child with a hard timeout."""

from contextlib import suppress
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import delta
from delta import Delta


class Repository:
    def __init__(self, root):
        self.root = root
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent))
        self.git("init", "-q", "--bare", "--object-format=sha1", "--template=")

    def git(self, *args, data=b""):
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-C", str(self.root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
        return subprocess.check_output([*cmd, *args], env=self.env, input=data, timeout=5)

    def blob(self, body):
        return self.git("hash-object", "-w", "--stdin", data=body).strip()

    def directory(self, items):
        raw = []
        for name, mode, oid in items:
            kind = {b"040000": b"tree", b"160000": b"commit"}.get(mode, b"blob")
            raw.append(mode + b" " + kind + b" " + oid + b"\t" + name + b"\0")
        return self.git("mktree", "-z", data=b"".join(raw)).strip()

    def commit(self, tree, *parents):
        info = b"Fixture <fixture@example.invalid> 1700000000 +0000\n"
        raw = b"tree " + tree + b"\n"
        raw += b"".join(b"parent " + p + b"\n" for p in parents)
        raw += b"author " + info + b"committer " + info + b"\nfixture\n"
        return self.git("hash-object", "-w", "-t", "commit", "--stdin", data=raw).strip()

    def listing(self, revision):
        raw = self.git("ls-tree", "-rz", "--full-tree", revision.decode())
        answer = {}
        for entry in raw.split(b"\0")[:-1]:
            info, path = entry.split(b"\t", 1)
            mode, kind, blob = info.split()
            if (mode in (b"100644", b"100755") and kind == b"blob"
                    and path.endswith(b".py")):
                answer[path] = blob
        return answer


class TestGit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        repo = cls.repo = Repository(ROOT)
        x, y, z = [repo.blob(b) for b in (b"1\n", b"2\n", b"3\n")]
        base_tree = repo.directory([(b"lib.py", b"100644", x), (b"link.py", b"120000", y),
                                    (b"copy.py", b"100644", x), (b"note", b"100644", z)])
        cls.base = repo.commit(base_tree)
        odd = [(b":line\t\n\xff.py", b"100644", x), (b"ignored.PY", b"100644", y),
               (b"lib.py", b"100755", x), (b"link.py", b"100755", y),
               (b"copy.py", b"120000", z), (b"sub.py", b"160000", cls.base),
               (delta._END + b"name.py", b"100644", x)]
        left = repo.directory(odd)
        right = repo.directory([(b"lib.py", b"040000", left), (b".hidden.py", b"100644", x),
                                (b"link.py", b"100644", z), (b"sub.py", b"100644", x)])
        cls.left = repo.commit(left, cls.base)
        cls.right = repo.commit(right, cls.base)
        merged = repo.directory(odd + [(b"merged.py", b"100644", z)])
        cls.merge = repo.commit(merged, cls.left, cls.right)
        cls.same = repo.commit(merged, cls.merge)
        cls.empty = repo.commit(repo.directory([]), cls.right)
        cls.no_py = repo.commit(repo.directory([(b"notes", b"100644", x)]))
        bulk = [(f"block_{n:04}.py".encode(), b"100644", x) for n in range(900)]
        cls.wide = repo.commit(repo.directory(bulk))
        cls.ids = (cls.merge, cls.same, cls.left, cls.base, cls.right,
                   cls.empty, cls.no_py, cls.wide)
        cls.truth = {key: repo.listing(key) for key in cls.ids}

    def test_all_ordered_pairs_and_cross_branch_requests(self):
        for first in self.ids:
            with Delta(ROOT) as src:
                self.assertEqual(src.calls, 0)
                for second in self.ids:
                    for oid in (first, second, second):
                        answer = src.tree(oid)
                        self.assertEqual(answer, self.truth[oid])
                        answer.clear()
                self.assertEqual(src.calls, 1)

    def test_commit_created_after_first_reply(self):
        with Delta(ROOT) as src:
            self.assertEqual(src.tree(self.base), self.truth[self.base])
            key = self.repo.blob(b"arrived after the previous reply")
            directory = self.repo.directory([(b"later.py", b"100644", key)])
            revision = self.repo.commit(directory, self.base)
            self.assertEqual(src.tree(revision), {b"later.py": key})
            self.assertEqual(src.calls, 1)

    def test_lifetime(self):
        src = Delta(ROOT)
        with self.assertRaises(RuntimeError):
            src.tree(self.base)
        with src:
            for oid in (b"HEAD", b"f" * 39, b"F" * 40, b"a" * 40 + b"\n", "1" * 40):
                with self.assertRaises(ValueError):
                    src.tree(oid)
            self.assertEqual(src.calls, 0)
            before = src.tree(self.right)
            src.tree(self.left)
            self.assertEqual(before, self.truth[self.right])
            with self.assertRaises(RuntimeError):
                with src:
                    pass
        with src:
            self.assertEqual(src.tree(self.merge), self.truth[self.merge])
        self.assertEqual(src.calls, 2)

    def test_interrupt_during_large_reply(self):
        child = []

        def interrupted(*_):
            child.append(src._proc)
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            with Delta(ROOT) as src, patch.object(delta, "_apply", interrupted):
                src.tree(self.wide)
        self.assertIsNotNone(child[0].poll())
        self.assertTrue(child[0].stdin.closed and child[0].stdout.closed)
        with self.assertRaises(RuntimeError):
            src.tree(self.base)

    def test_stall(self):
        with self.assertRaises(TimeoutError):
            with Delta(ROOT) as src, patch.object(delta.select, "select", return_value=([], [], [])):
                src.tree(self.wide)


class TestWire(unittest.TestCase):
    def test_any_split(self):
        oid = b"1" * 40
        path = delta._END + b":\xff\t" + delta._END + b"\n.py"
        reply = (oid + b"\0:000000 100644 " + b"0" * 40 + b" " + oid + b" A\0" +
                 path + b"\0" + delta._END)
        for i in range(1, len(reply)):
            table = {}
            delta._apply([reply[:i], reply[i:]], oid, table)
            self.assertEqual(table, {path: oid})
        table = {}
        delta._apply([bytes([b]) for b in reply], oid, table)
        self.assertEqual(table, {path: oid})

    def test_reject_bad_framing(self):
        for raw in (b"", b"bad\0" + delta._END, b"0" * 40 + b"\0", delta._END):
            with self.assertRaises((ValueError, EOFError)):
                delta._apply([raw], b"0" * 40, {})


def supervise():
    with TemporaryDirectory() as temp:
        cmd = [sys.executable, "-B", "-bb", "-X", "dev", str(Path(__file__).resolve()),
               "--child", temp]
        with subprocess.Popen(cmd, start_new_session=True) as proc:
            try:
                code = proc.wait(timeout=40)
            except BaseException:
                with suppress(ProcessLookupError):
                    os.killpg(proc.pid, signal.SIGKILL)
                raise
        if code:
            raise SystemExit(code)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        ROOT = Path(sys.argv[2]).resolve()
        unittest.main(argv=sys.argv[:1])
    else:
        supervise()
