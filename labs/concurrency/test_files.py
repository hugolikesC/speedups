"""Portable checks for the local checksum example using tiny temporary inputs."""

import asyncio
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from threading import Event
from unittest.mock import patch

if __package__:
    from . import file_example as example
else:
    import file_example as example


class FileTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.abc = self.root / "abc"
        self.empty = self.root / "empty"
        self.abc.write_bytes(b"abc")
        self.empty.write_bytes(b"")

    async def collect(self, paths, workers=2):
        output = io.StringIO()
        with redirect_stdout(output):
            status = await example._run(paths, workers)
        return status, [json.loads(line) for line in output.getvalue().splitlines()]

    async def test_chunked_empty_and_duplicate_inputs(self):
        with patch.object(example, "CHUNK", 2):
            status, rows = await self.collect([self.abc, self.empty, self.abc], workers=1)
        self.assertEqual(status, 0)
        self.assertEqual(sorted(row["input"] for row in rows), [1, 2, 3])
        for row in rows:
            data = b"" if row["input"] == 2 else b"abc"
            self.assertEqual(row["bytes"], len(data))
            self.assertEqual(row["sha256"], hashlib.sha256(data).hexdigest())

    async def test_missing_input_and_directory_fail_once_without_losing_success(self):
        with patch.object(example, "_read", wraps=example._read) as read:
            status, rows = await self.collect([self.root / "missing", self.root, self.abc])
        self.assertEqual((status, read.await_count), (1, 3))
        self.assertEqual(sorted(row["input"] for row in rows if "error" in row), [1, 2])
        self.assertEqual([row["input"] for row in rows if "sha256" in row], [3])

    def test_changed_path_invalidates_digest(self):
        # Emulate replacement without renaming an open file on the host.
        observations = [self.abc.lstat(), self.empty.lstat()]
        with patch.object(Path, "lstat", side_effect=observations):
            with self.assertRaisesRegex(ValueError, "file changed during reading"):
                example._checksum(self.abc, Event())

    async def test_completion_order(self):
        release = asyncio.Event()
        read = example._read

        async def delayed(job):
            if job.key == "1":
                await asyncio.wait_for(release.wait(), 1)
            value = await read(job)
            release.set()
            return value

        with patch.object(example, "_read", delayed):
            status, rows = await self.collect([self.abc, self.empty])
        self.assertEqual(status, 0)
        self.assertEqual([row["input"] for row in rows], [2, 1])


if __name__ == "__main__":
    unittest.main()
