"""Calculate SHA-256 for an explicit list of local regular files.

    python3 -B file_example.py
    python3 -B file_example.py --workers 4 -- first.bin second.bin

With no arguments the demonstration creates three tiny temporary files.
Each JSON line identifies one input by its 1-based argument index and base
name. Results arrive in completion order. Any failed file sets exit code 1.

Use trusted paths on a local filesystem. The final component must be a
regular file. Metadata and length checks catch common concurrent changes
but cannot guarantee a coherent snapshot of a file another process edits.
Cancelling asyncio.to_thread cannot interrupt an ongoing filesystem call.
The worker checks for cancellation between reads, and asyncio.run waits
for executor shutdown before the demonstration removes its files.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path
from threading import Event

if __package__:
    from .limits import Controller
    from .scheduler import Job, Pool
else:
    from limits import Controller
    from scheduler import Job, Pool


CHUNK = 256 * 1024


def _opener(path: str, flags: int) -> int:
    # Refuse a swapped-in symlink and avoid blocking on a substituted FIFO
    # on systems that support these flags. Recheck the opened file below.
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))


def _snapshot(info: os.stat_result) -> tuple[int, ...]:
    if not stat.S_ISREG(info.st_mode) or info.st_size < 0:
        raise ValueError("expected a regular file")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _checksum(path: Path, stop: Event) -> tuple[int, str]:
    before = path.lstat()
    expected = _snapshot(before)
    digest = hashlib.sha256()
    remaining = before.st_size
    with open(path, "rb", buffering=0, opener=_opener) as source:
        if _snapshot(os.fstat(source.fileno())) != expected:
            raise ValueError("file changed before reading")
        # Bound the read even if another process keeps appending.
        while remaining:
            if stop.is_set():
                raise InterruptedError("checksum cancelled")
            chunk = source.read(min(CHUNK, remaining))
            if not chunk:
                raise ValueError("file ended before its reported length")
            digest.update(chunk)
            remaining -= len(chunk)
        if (source.read(1) != b""
                or _snapshot(os.fstat(source.fileno())) != expected
                or _snapshot(path.lstat()) != expected):
            raise ValueError("file changed during reading")
    return before.st_size, digest.hexdigest()


async def _read(job: Job[Path]) -> tuple[int, str]:
    stop = Event()
    try:
        return await asyncio.to_thread(_checksum, job.payload, stop)
    finally:
        stop.set()


async def _run(paths: list[Path], workers: int) -> int:
    workers = min(len(paths), workers)
    gate = Controller(initial=workers, maximum=workers, adaptive=False)
    jobs = (Job(str(i), path) for i, path in enumerate(paths, 1))
    failed = False
    async with Pool(_read, gate, capacity=2 * workers, max_attempts=1) as pool:
        async for outcome in pool.results(jobs):
            record: dict[str, str | int] = {
                "input": int(outcome.job.key), "name": outcome.job.payload.name
            }
            if outcome.ok:
                record["bytes"], record["sha256"] = outcome.unwrap()
            else:
                failed = True
                error = outcome.error
                if isinstance(error, OSError):
                    record["error"] = error.strerror or type(error).__name__
                else:
                    record["error"] = str(error)
            print(json.dumps(record), flush=True)
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--workers", type=int, default=4, help="maximum concurrent files (default 4)")
    parser.add_argument("files", metavar="FILE", nargs="*", type=Path)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.files:
        return asyncio.run(_run(args.files, args.workers))
    with tempfile.TemporaryDirectory() as directory:
        paths = []
        for name, data in (("empty", b""), ("abc", b"abc"), ("octets", bytes(range(256)))):
            path = Path(directory) / name
            path.write_bytes(data)
            paths.append(path)
        return asyncio.run(_run(paths, args.workers))


if __name__ == "__main__":
    raise SystemExit(main())
