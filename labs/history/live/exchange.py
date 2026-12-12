"""Send a new request only after receiving the preceding newline-terminated answer."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
RESTART = HERE.parent / "restart"
PYTHON = [sys.executable, "-I", "-B", "-S"]


def _invoke(command, requests, stderr, outputs, ticks, interactive):
    proc = subprocess.Popen(command, stdin=subprocess.PIPE if interactive else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=stderr)
    try:
        for oid in requests:
            if interactive:
                proc.stdin.write(oid + b"\n")
                proc.stdin.flush()
            reply = proc.stdout.readline()
            ticks.append(perf_counter_ns())
            if not reply.endswith(b"\n"):
                raise RuntimeError("missing full answer")
            outputs.append(reply)
        if interactive:
            proc.stdin.close()
        if proc.stdout.read(1) or proc.wait():
            raise RuntimeError("unexpected extra output or worker exit")
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        if interactive:
            proc.stdin.close()
        proc.stdout.close()


def run(root, revs, job, plan):
    """Return the complete transcript and one interval per reply plus final shutdown."""
    switches = ["--repo", str(root), "--job", job, "--stats"]
    snapshots = [*PYTHON, str(RESTART / "snapshot.py"), *switches]
    worker = [*PYTHON, str(HERE / "worker.py"), *switches, "--plan", plan]
    ids = [c.encode("ascii") for c in revs]
    if plan not in ("memory", "tree", "resume", "together"):
        raise ValueError("unknown comparison")
    with TemporaryDirectory() as temp, TemporaryFile() as err:
        saved = [*snapshots, "--cache", str(Path(temp) / "history")]
        together = [*snapshots, "--together", *revs]
        replies = []
        ticks = [perf_counter_ns()]
        try:
            if plan == "resume":
                for rev, oid in zip(revs, ids, strict=True):
                    _invoke([*saved, rev], [oid], err, replies, ticks, False)
            elif plan == "together":
                _invoke(together, ids, err, replies, ticks, False)
            else:
                _invoke(worker, ids, err, replies, ticks, True)
        except Exception:
            err.seek(0)
            sys.stderr.buffer.write(err.read())
            raise
        ticks.append(perf_counter_ns())
        err.seek(0)
        prefix = b"live-work " if plan in ("memory", "tree") else b"snapshot-work "
        stats = [json.loads(s[len(prefix):]) for s in err if s.startswith(prefix)]
    elapsed = [b - a for a, b in zip(ticks, ticks[1:])]
    return replies, stats, elapsed
