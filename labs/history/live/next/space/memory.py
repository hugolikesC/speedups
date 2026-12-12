"""Measure Python allocations during one fresh eight-request lines session."""

from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryFile

LIVE = Path(__file__).resolve().parents[2]

# Both workers iterate sys.stdin.buffer only after plan-specific imports
# and connection setup. Creating this generator does not execute its body.
_CHILD = r"""
import runpy
import sys
import tracemalloc
from types import SimpleNamespace

sys.argv = sys.argv[1:]
main = runpy.run_path(sys.argv[0])["main"]
source = sys.stdin

def requests():
    tracemalloc.start(1)
    yield from source.buffer

sys.stdin = SimpleNamespace(buffer=requests())
main()
if not tracemalloc.is_tracing():
    raise RuntimeError("worker did not iterate the request stream")
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("live-space", current, peak, file=sys.stderr)
"""


def _session(command, revs, log):
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
    snapshots, lengths = [], []
    whole = sha256()
    try:
        for rev in revs:
            proc.stdin.write(rev.encode("ascii") + b"\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line.endswith(b"\n"):
                raise RuntimeError("missing or incomplete worker reply")
            rows = json.loads(line)
            if type(rows) is not list:
                raise ValueError("expected a JSON array")
            lengths.append(len(rows))
            snapshots.append([len(line), sha256(line).hexdigest()])
            whole.update(line)
            del line, rows
        proc.stdin.close()
        if proc.stdout.read(1) or proc.wait():
            raise RuntimeError("extra output or failed worker")
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        with suppress(OSError):
            proc.stdin.close()
        proc.stdout.close()
    return snapshots, [sum(n for n, _ in snapshots), whole.hexdigest()], lengths


def _diagnostics(log, lengths):
    work, reports = [], []
    for line in log:
        if line.startswith(b"live-work "):
            work.append(json.loads(line.removeprefix(b"live-work ")))
        elif line.startswith(b"live-space "):
            reports.append(line.split()[1:])
    if len(work) != 8 or len(reports) != 1:
        raise ValueError("expected eight work counts and one memory report")
    for row, n in zip(work, lengths, strict=True):
        if (type(row) is not dict or row.get("paths") != n
                or not {"checks", "git_total", "payload_bytes"} <= row.keys()
                or not all(type(v) is int and v >= 0 for v in row.values())):
            raise ValueError("invalid work counts")
    current, peak = map(int, reports[0])
    if not (0 <= current <= peak and peak > 0):
        raise ValueError("invalid traced memory counts")
    return work, current, peak


def measure(repo: Path, revs: list[str], plan: str) -> dict:
    """Return traced bytes, work counts and SHA-256s of the exact replies."""
    if plan in ("memory", "tree"):
        worker = LIVE / "worker.py"
    elif plan in ("stream", "fused"):
        worker = LIVE / "next" / "worker.py"
    else:
        raise ValueError("unknown worker plan")
    if len(revs) != 8 or any(type(r) is not str or not re.fullmatch("[0-9a-f]{40}", r)
                             for r in revs):
        raise ValueError("expected eight full lowercase SHA-1 commit IDs")
    repo = Path(repo).resolve(strict=True)
    if not repo.is_dir():
        raise NotADirectoryError(repo)
    command = [sys.executable, "-I", "-B", "-S", "-c", _CHILD, str(worker),
               "--repo", str(repo), "--job", "lines", "--plan", plan, "--stats"]
    with TemporaryFile() as log:
        snapshots, total, lengths = _session(command, revs, log)
        log.seek(0)
        work, current, peak = _diagnostics(log, lengths)
    return dict(plan=plan, peak_bytes=peak, final_bytes=current, snapshots=snapshots,
                all=total, work=work)
