"""Synthetic protocol tests and small, disposable local Git objects."""
import gc
from hashlib import sha1
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import weakref

HERE = Path(__file__).resolve().parent
LIVE = HERE.parents[1]
if (LIVE / "pipe" / "reader.py").is_file():
    sys.path.insert(0, str(LIVE))
import streaming
from pipe import reader
from streaming import Streaming


SMALL = b"\0data\n\n"
LARGE = bytes(range(256)) * 8192


def oid(body):
    header = b"blob %d\0" % len(body)
    return sha1(header + body, usedforsecurity=False).hexdigest().encode("ascii")


def frame(body):
    return oid(body) + b" blob %d\n" % len(body) + body + b"\n"


class Pipe:
    """A synthetic Git child with visible read/write positions."""
    def __init__(self, replies, status=0):
        self.stdout = BytesIO(replies)
        self.stdin = BytesIO()
        self.returncode = None
        self.status = status

    def poll(self):
        return self.returncode

    def wait(self):
        if self.returncode is None:
            self.returncode = self.status
        return self.returncode

    def kill(self):
        self.returncode = -9


class Protocol(unittest.TestCase):
    def setUp(self):
        group = patch.object(streaming, "_GROUP", 3)
        group.start()
        self.addCleanup(group.stop)

    def test_single_reply_at_a_time(self):
        messages = [SMALL, b"", SMALL, b"final"]
        ids = list(map(oid, messages))
        proc = Pipe(b"".join(map(frame, messages)))
        with patch.object(subprocess, "Popen", return_value=proc), Streaming(HERE) as src:
            request = ids.copy()
            answers = src.iter_blobs(request)
            request[:] = [b"bad"]
            self.assertEqual(src.requests, 0)
            self.assertEqual(next(answers), SMALL)
            self.assertEqual(proc.stdout.tell(), len(frame(SMALL)))
            self.assertEqual(proc.stdin.getvalue(), b"\n".join(ids[:3]) + b"\n")
            self.assertEqual(src.requests, 3)
            for action in (lambda: src.iter_blobs(ids), lambda: src.read_many(ids, "tree"),
                           lambda: src.root_tree(ids[0])):
                with self.assertRaises(RuntimeError):
                    action()
            self.assertEqual(next(answers), b"")
            self.assertEqual(next(answers), SMALL)
            self.assertEqual(src.requests, 3)
            self.assertEqual(next(answers), b"final")
            self.assertEqual(src.requests, 4)
            self.assertEqual(list(answers), [])
            self.assertEqual(list(src.iter_blobs([])), [])
        self.assertEqual(proc.returncode, 0)

    def test_no_retained_output(self):
        # Stand in for bytes (which cannot be weakly referenced) to observe
        # what the suspended iterator still owns after the caller lets go.
        class Body:
            pass

        with patch.object(subprocess, "Popen", return_value=Pipe(b"")), \
                patch.object(streaming, "_receive", new=lambda *_: Body()), \
                Streaming(HERE) as src:
            it = src.iter_blobs([oid(SMALL)] * 4)
            for _ in range(4):
                body = next(it)
                ref = weakref.ref(body)
                del body
                gc.collect()
                self.assertIsNone(ref())
            it.close()

    def test_preflight(self):
        src = Streaming(HERE)
        with self.assertRaises(RuntimeError):
            src.iter_blobs([])
        with patch.object(subprocess, "Popen", return_value=Pipe(b"")), src:
            for bad in (b"G" * 40, b"F" * 40, b"a" * 39, b"a" * 40 + b"\n", "HEAD",
                        bytearray(b"b" * 40)):
                with self.assertRaises(ValueError):
                    src.iter_blobs([oid(SMALL)] * 20 + [bad])
            src.iter_blobs([oid(SMALL)]).close()
            self.assertEqual(src.requests, 0)

    def test_bad_responses_and_exit(self):
        key = oid(SMALL)
        raw = frame(SMALL)
        for bad in (b"", key + b" missing\n", raw.replace(key, oid(b"")),
                    raw.replace(b" blob ", b" tree "), raw.replace(b" blob ", b" blob 0"),
                    raw.replace(b"data", b"DATA"), raw[:-1] + b"?", raw[:-2],
                    key + b" blob -1\n", key + b" blob " + b"9" * 32 + b"\n"):
            proc = Pipe(raw + bad)
            with patch.object(subprocess, "Popen", return_value=proc), Streaming(HERE) as src:
                it = src.iter_blobs([key] * 4)
                self.assertEqual(next(it), SMALL)
                with self.assertRaises(ValueError):
                    next(it)
                self.assertEqual(src.requests, 3)
                self.assertTrue(proc.stdin.closed and proc.stdout.closed)
                self.assertIsNotNone(proc.poll())
                with self.assertRaises(RuntimeError):
                    src.iter_blobs([])
        for proc in (Pipe(raw + b"!"), Pipe(raw, status=1)):
            with patch.object(subprocess, "Popen", return_value=proc), self.assertRaises(RuntimeError):
                with Streaming(HERE) as src:
                    self.assertEqual(list(src.iter_blobs([key])), [SMALL])

    def test_stale_and_cancelled_iterators(self):
        key = oid(SMALL)
        first, second = Pipe(frame(SMALL)), Pipe(frame(SMALL) * 4)
        src = Streaming(HERE)
        with patch.object(subprocess, "Popen", side_effect=[first, second]):
            with src:
                never_started = src.iter_blobs([key])
                pending = src.iter_blobs([key] * 3)
                self.assertEqual(next(pending), SMALL)
            self.assertEqual(first.poll(), -9)
            with src:
                with self.assertRaises(RuntimeError):
                    next(never_started)
                one = src.iter_blobs([key])
                self.assertEqual(next(one), SMALL)
                current = src.iter_blobs([key] * 3)
                self.assertEqual(next(current), SMALL)
                with self.assertRaises(RuntimeError):
                    next(pending)
                one.close()  # A finished group must not cancel the current one.
                self.assertEqual(list(current), [SMALL, SMALL])
                self.assertEqual((src.calls, src.requests), (2, 7))
            self.assertEqual(second.poll(), 0)

        proc = Pipe(frame(SMALL))
        with patch.object(subprocess, "Popen", return_value=proc), src:
            it = src.iter_blobs([key, key])
            next(it)
            it.close()
            self.assertEqual(proc.poll(), -9)
            with self.assertRaises(RuntimeError):
                src.read_many([], "tree")


def exercise(root, small, big):
    """Run under a timeout to catch a blocked pipe, including during cleanup."""
    src = Streaming(root)
    with src:
        ids = [big] + [small] * 4096 + [big]
        for key, body in zip(ids, src.iter_blobs(ids), strict=True):
            if body != (LARGE if key == big else SMALL):
                raise AssertionError("incorrect FIFO reply")
        if (src.calls, src.requests) != (1, len(ids)):
            raise AssertionError("unexpected counters")

    for mode in ("break", "close", "raise"):
        try:
            with src:
                proc = src._proc
                it = src.iter_blobs([small] + [big] * 16)
                if next(it) != SMALL:
                    raise AssertionError("incorrect small reply")
                if mode == "raise":
                    raise LookupError("consumer stopped")
                if mode == "close":
                    it.close()
        except LookupError as error:
            if mode != "raise" or str(error) != "consumer stopped":
                raise
        if proc.poll() is None or not proc.stdin.closed or not proc.stdout.closed:
            raise AssertionError("abandoned child or open pipe")
        it.close()


class LocalGit(unittest.TestCase):
    def test_disposable_repository(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                       GIT_AUTHOR_EMAIL="fixture@example.invalid",
                       GIT_COMMITTER_EMAIL="fixture@example.invalid")

            def git(*args, data=b""):
                return subprocess.check_output(["git", "-c", "protocol.allow=never", *args],
                                               cwd=root, env=env, input=data).strip()

            git("init", "--bare", "--quiet", "--template=", "--object-format=sha1", ".")
            small, empty, big = [git("hash-object", "-w", "--stdin", data=b)
                                 for b in (SMALL, b"", LARGE)]
            tree = git("mktree", "-z", data=b"100644 blob " + small + b"\tx.py\0")
            commit = git("commit-tree", tree.decode(), "-m", "fixture")
            with Streaming(root) as src:
                self.assertEqual(src.root_tree(commit), tree)
                self.assertEqual(src.read_many([tree], "tree"),
                                 [b"100644 x.py\0" + bytes.fromhex(small.decode())])
                it = src.iter_blobs([small, empty, small])
                self.assertEqual([next(it) for _ in range(3)], [SMALL, b"", SMALL])
                self.assertEqual(src.read_many([empty], "blob"), [b""])
                self.assertEqual((src.calls, src.requests), (1, 6))
            for bad in (tree, b"0" * 40):
                with src:
                    with self.assertRaises(ValueError):
                        next(src.iter_blobs([bad, big]))
                    self.assertIsNone(src._proc)

            code = """
import sys
sys.path[:0] = sys.argv[1:3]
from check import exercise
exercise(sys.argv[3], sys.argv[4].encode(), sys.argv[5].encode())
"""
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, HERE,
                            Path(reader.__file__).resolve().parents[1], root,
                            small.decode(), big.decode()], check=True, timeout=60)


if __name__ == "__main__":
    unittest.main()
