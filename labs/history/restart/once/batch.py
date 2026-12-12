"""Run the existing batch_delta plan once for an entire commit window."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import sys


def _load_control():
    path = Path(__file__).resolve().parents[2] / "strong" / "control.py"
    spec = spec_from_file_location("_history_strong_control", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    # The standalone control sets its own import path. Keep that change local.
    previous = sys.path.copy()
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = previous
    return module


_control = _load_control()


def _result(value):
    # Both checks return a tuple. A successful outline also has a tuple of
    # (kind, name, line) triples. Allocate fresh lists even for cached blobs.
    if value[0] == "ok":
        return ["ok", value[1], [list(item) for item in value[2]]]
    return list(value)


def batch(root: Path, commits: list[str], job: str) -> tuple[list, dict]:
    """Return one raw-path-sorted snapshot per commit and the plan's work counts."""
    if job not in ("lines", "structure"):
        raise ValueError("expected lines or structure")
    if not commits or any(type(c) is not str or not re.fullmatch("[0-9a-f]{40}", c)
                          for c in commits):
        raise ValueError("expected a nonempty sequence of full SHA-1 commit IDs")
    ids = tuple(c.encode("ascii") for c in commits)
    op = _control.lines if job == "lines" else _control.structure
    report = _control.run(root, ids, op, "batch_delta")
    snapshots = []
    for rev in ids:
        files = report.snapshots[rev]
        snapshots.append([[path.hex(), _result(files[path])] for path in sorted(files)])
    return snapshots, report.stats
