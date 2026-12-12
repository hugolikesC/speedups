"""Offline checks against generated objects in a disposable bare repository."""
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from reader import Reader, _receive

SMALL = b"binary\0data\n\n"
BIG = bytes(range(256)) * 8192


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CEILING_DIRECTORIES=str(cls.root.parent),
                   GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                   GIT_AUTHOR_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_EMAIL="fixture@example.invalid")

        def git(*args, data=b""):
            return subprocess.check_output(
                ["git", "-c", "protocol.allow=never", *args], cwd=cls.root, env=env, input=data
            ).strip()

        git("init", "-q", "--bare", "--template=", "--object-format=sha1", ".")
        cls.empty, cls.small, cls.big = [
            git("hash-object", "-w", "--stdin", data=data) for data in (b"", SMALL, BIG)
        ]
        cls.tree = git("mktree", "-z", data=b"100644 blob " + cls.small + b"\tx.bin\0")
        cls.commit = git("commit-tree", cls.tree.decode(), "-m", "test")

    def test_order_counts_and_lifetime(self):
        src = Reader(self.root)
        self.assertEqual((src.calls, src.requests), (0, 0))
        with src:
            proc = src._proc
            self.assertEqual(src.root_tree(self.commit), self.tree)
            data = b"100644 x.bin\0" + bytes.fromhex(self.small.decode())
            self.assertEqual(src.read_many([self.tree] * 2, "tree"), [data, data])
            ids = [self.small, self.empty, self.small]
            self.assertEqual(src.read_many(ids, "blob"), [SMALL, b"", SMALL])
            self.assertEqual(src.read_many([], "blob"), [])
            self.assertEqual((src.calls, src.requests), (1, 6))
        self.assertEqual(proc.poll(), 0)
        self.assertTrue(proc.stdin.closed and proc.stdout.closed)
        with self.assertRaises(RuntimeError):
            src.read_many([], "blob")
        with src:
            self.assertEqual(src.root_tree(self.commit), self.tree)
            self.assertEqual((src.calls, src.requests), (2, 7))

    def test_invalid_input_is_local(self):
        with Reader(self.root) as src:
            for bad in (b"A" * 40, b"a" * 39, b"z" * 40, b"a" * 40 + b"\n", "HEAD"):
                with self.assertRaises(ValueError):
                    src.read_many([self.small, bad], "blob")
            with self.assertRaises(ValueError):
                src.read_many([self.commit], "commit")
            self.assertEqual(src.requests, 0)
            self.assertEqual(src.read_many([self.small], "blob"), [SMALL])

    def test_failed_reply_aborts_stream(self):
        for ids in ([b"0" * 40, self.big], [self.tree, self.big]):
            with Reader(self.root) as src:
                proc = src._proc
                with self.assertRaises(ValueError):
                    src.read_many(ids, "blob")
                self.assertIsNotNone(proc.poll())
                self.assertTrue(proc.stdin.closed and proc.stdout.closed)
                with self.assertRaises(RuntimeError):
                    src.read_many([self.small], "blob")
        with self.assertRaises(ValueError):
            with Reader(self.root) as src:
                src.root_tree(self.big)

    def test_caller_exception(self):
        with self.assertRaisesRegex(RuntimeError, "stopped"):
            with Reader(self.root) as src:
                proc = src._proc
                src.root_tree(self.commit)
                raise RuntimeError("stopped")
        self.assertIsNotNone(proc.poll())
        self.assertTrue(proc.stdin.closed and proc.stdout.closed)

    def test_corrupt_frames(self):
        head = self.small + b" blob " + str(len(SMALL)).encode() + b"\n"
        raw = head + SMALL + b"\n"
        self.assertEqual(_receive(BytesIO(raw), self.small, b"blob"), SMALL)
        for bad in (b"", raw[1:], raw.replace(self.small, self.empty), raw[:-1], raw[:-4],
                    raw.replace(b"binary", b"Binary"), raw.replace(b" blob ", b" blob  "),
                    head + SMALL + b"!", self.small + b" blob -2\n",
                    self.small + b" blob " + b"9" * 32 + b"\n"):
            with self.assertRaises(ValueError):
                _receive(BytesIO(bad), self.small, b"blob")

    def test_long_queue(self):
        # Bound a possible pipe deadlock in a separate interpreter.
        code = """
import sys
sys.path.insert(0, sys.argv[1])
from reader import Reader
from check import BIG, SMALL
big, small = (x.encode() for x in sys.argv[3:])
with Reader(sys.argv[2]) as src:
    got = src.read_many([big] + [small] * 8192 + [big], "blob")
    if got != [BIG] + [SMALL] * 8192 + [BIG]:
        raise SystemExit("wrong responses")
    if (src.calls, src.requests) != (1, 8194):
        raise SystemExit("wrong counters")
"""
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, Path(__file__).resolve().parent,
                        self.root, self.big.decode(), self.small.decode()], check=True, timeout=60)


if __name__ == "__main__":
    unittest.main()
