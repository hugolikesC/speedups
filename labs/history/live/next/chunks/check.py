"""Synthetic response and temporary Git checks for the chunked reader."""
from hashlib import sha1
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
if (NEXT / "stream" / "streaming.py").is_file():
    sys.path[:0] = [str(NEXT), str(NEXT.parent)]
import chunks
from chunks import Chunked, _BLOCK, _SMALL
from stream import streaming
from pipe import reader


def oid(data):
    return sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest().encode()


def frame(data):
    return oid(data) + b" blob %d\n" % len(data) + data + b"\n"


def reference(data):
    lines = len(data.split(b"\n")) - data.endswith(b"\n") if data else 0
    return [len(data), lines, data.count(b"\t")]


class Probe(BytesIO):
    """Reject large read() calls and optionally force partial readinto() replies."""
    def __init__(self, data, limit):
        super().__init__(data)
        self.limit = limit
        self.buffers = set()
        self.largest = 0

    def read(self, n=-1):
        if not 0 <= n < _SMALL:
            raise AssertionError(f"unexpected whole-body read of {n} bytes")
        return super().read(n)

    def readinto(self, target):
        view = memoryview(target)
        self.buffers.add(id(view.obj))
        self.largest = max(len(view), self.largest)
        return super().readinto(view[:self.limit])


class Pipe:
    def __init__(self, data):
        self.stdout, self.stdin = BytesIO(data), BytesIO()
        self.status = None

    def poll(self):
        return self.status

    def kill(self):
        self.status = -9

    def wait(self):
        if self.status is None:
            self.status = 0
        return self.status


class Protocol(unittest.TestCase):
    def setUp(self):
        for module in (chunks, streaming):
            group = patch.object(module, "_GROUP", 3)
            group.start()
            self.addCleanup(group.stop)

    def test_boundaries_and_short_reads(self):
        bodies = [b"", b"\n", b"\0\xff\t", b"abc\r\n\r", b"\t\n\n", b"\n\t" * _BLOCK]
        for n in (_SMALL - 1, _SMALL, _SMALL + 1, _BLOCK - 1, _BLOCK,
                  _BLOCK + 1, 2 * _BLOCK + 123):
            prefix = (b"a\n\x00\t\xff" * (n // 5 + 1))[:n - 1]
            bodies.extend([prefix + b"\n", prefix + b"x"])
        ids = list(map(oid, bodies))
        expected = list(map(reference, bodies))
        raw = b"".join(map(frame, bodies))
        for limit in (_BLOCK, 751, 37):
            proc = Pipe(b"")
            proc.stdout = Probe(raw, limit)
            with patch.object(subprocess, "Popen", return_value=proc), Chunked(HERE) as src:
                it = src.iter_counts(ids.copy())
                self.assertEqual(src.requests, 0)
                self.assertEqual(next(it), expected[0])
                self.assertEqual(src.requests, 3)
                self.assertEqual(proc.stdout.tell(), len(frame(b"")))
                self.assertEqual(list(it), expected[1:])
                self.assertEqual(proc.stdout.largest, _BLOCK)
                self.assertEqual(proc.stdout.buffers, {id(src._scratch)})
                self.assertEqual(src.requests, len(ids))
            self.assertIsNone(src._scratch)

    def test_invalid_input(self):
        key = oid(b"a")
        with patch.object(subprocess, "Popen", return_value=Pipe(frame(b"a"))), Chunked(HERE) as src:
            for bad in ("HEAD", b"a" * 39, b"A" * 40, key + b"\n", bytearray(key)):
                with self.assertRaises(ValueError):
                    src.iter_counts([key] * 10 + [bad])
            self.assertEqual(list(src.iter_counts([])), [])
            self.assertEqual(src.requests, 0)
            request = [key]
            it = src.iter_counts(request)
            request[0] = b"mutated"
            self.assertEqual(list(it), [[1, 1, 0]])
        with self.assertRaises(RuntimeError):
            src.iter_counts([])

    def test_integrity(self):
        data = b"x" * (_BLOCK + 11)
        key = oid(data)
        raw = frame(data)
        bad = [b"", raw[:100], raw[:-2], raw[:-1] + b"!", key + b" missing\n",
               raw.replace(key, oid(b"")), raw.replace(b" blob ", b" tree "),
               raw.replace(b" blob ", b" blob 0"), key + b" blob -3\n",
               key + b" blob " + str(sys.maxsize + 1).encode() + b"\n"]
        # A substitution invisible to both counters must still fail SHA-1,
        # whether it changes an earlier block or the final short block.
        for offset in (0, _BLOCK - 1, _BLOCK, len(data) - 1):
            pos = raw.index(b"\n") + 1 + offset
            bad.append(raw[:pos] + b"y" + raw[pos + 1:])
        for value in bad:
            proc = Pipe(value)
            with patch.object(subprocess, "Popen", return_value=proc), Chunked(HERE) as src:
                with self.assertRaises(ValueError):
                    next(src.iter_counts([key] * 9))
                self.assertEqual(src.requests, 3)
                self.assertTrue(proc.stdin.closed and proc.stdout.closed)
                self.assertIsNotNone(proc.poll())
                with self.assertRaises(RuntimeError):
                    src.iter_blobs([key])
        for reply in (frame(b"a")[:-2], frame(b"a")[:-1] + b"!", frame(b"a")[:-2] + b"b\n"):
            with patch.object(subprocess, "Popen", return_value=Pipe(reply)), Chunked(HERE) as src:
                with self.assertRaises(ValueError):
                    next(src.iter_counts([oid(b"a")]))

    def test_reservations(self):
        data = b"\t\n"
        key = oid(data)
        first, second = Pipe(frame(data)), Pipe(frame(data) * 5)
        src = Chunked(HERE)
        with patch.object(subprocess, "Popen", side_effect=[first, second]):
            with src:
                unopened = src.iter_counts([key])
                stale = src.iter_counts([key, key])
                self.assertEqual(next(stale), [2, 1, 1])
                for read in (lambda: src.iter_blobs([key]), lambda: src.iter_counts([key]),
                             lambda: src.read_many([key], "blob"), lambda: src.root_tree(key)):
                    with self.assertRaises(RuntimeError):
                        read()
            self.assertEqual(first.status, -9)
            with src:
                with self.assertRaises(RuntimeError):
                    next(unopened)
                done = src.iter_counts([key])
                self.assertEqual(next(done), [2, 1, 1])
                active = src.iter_blobs([key] * 3)
                self.assertEqual(next(active), data)
                with self.assertRaises(RuntimeError):
                    src.iter_counts([key])
                with self.assertRaises(RuntimeError):
                    next(stale)
                done.close()
                self.assertEqual(list(active), [data, data])
                other = src.iter_counts([key, key])
                next(other)
                other.close()
                self.assertEqual(second.status, -9)
                self.assertEqual((src.calls, src.requests), (2, 8))


def exercise(root):
    small = b"binary\0\t"
    large = bytes(range(256)) * 4096 + b"\t\nx"
    a, b = oid(small), oid(large)
    answers = {a: reference(small), b: reference(large)}
    src = Chunked(root)
    with src:
        ids = [b] + [a] * 2048 + [b] * 5
        for key, result in zip(ids, src.iter_counts(ids), strict=True):
            if result != answers[key]:
                raise AssertionError("incorrect counts")
        if list(src.iter_blobs([a, b])) != [small, large]:
            raise AssertionError("full body reader changed")
        if (src.calls, src.requests) != (1, len(ids) + 2):
            raise AssertionError("incorrect request counts")
    with src:
        child = src._proc
        it = src.iter_counts([a] + [b] * 12)
        if next(it) != answers[a]:
            raise AssertionError("incorrect first reply")
        it.close()
    if child.poll() is None or not child.stdin.closed or not child.stdout.closed:
        raise AssertionError("abandoned Git process")


class Git(unittest.TestCase):
    def test_temporary_repository(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        with TemporaryDirectory() as tmp:
            def git(*args, data=b""):
                return subprocess.check_output(["git", "-c", "protocol.allow=never", *args],
                                               cwd=tmp, env=env, input=data).strip()

            git("init", "--bare", "--quiet", "--template=", "--object-format=sha1", ".")
            for data in (b"binary\0\t", bytes(range(256)) * 4096 + b"\t\nx"):
                self.assertEqual(git("hash-object", "-w", "--stdin", data=data), oid(data))
            code = """
import sys
sys.path[:0] = sys.argv[1:4]
from check import exercise
exercise(sys.argv[4])
"""
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, HERE,
                            Path(streaming.__file__).resolve().parents[1],
                            Path(reader.__file__).resolve().parents[1], tmp],
                           check=True, timeout=60)


if __name__ == "__main__":
    unittest.main()
