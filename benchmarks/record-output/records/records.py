"""Prepare full Python-file answer maps for an ordered JSON output workload."""

import json
from pathlib import Path
import re
from runpy import run_path


_RESTART = Path(__file__).resolve().parents[3] / "labs" / "history" / "restart"
# This trusted oracle resolves both its helpers by source file path. The
# repository supplied to build() is never added to the Python import path.
_ORACLE = run_path(str(_RESTART / "oracle" / "reference.py"))


def _frame(source, repo, revision, job):
    if type(revision) is not str or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("expected a full lowercase SHA-1 commit ID")
    # Get the expected answer from full per-path recomputation before
    # joining any output to its identity. Process only this commit.
    rows, = _ORACLE["reference"](repo, [revision], job)
    answer = json.dumps(rows, ensure_ascii=True, allow_nan=False,
                        separators=(",", ":")).encode("ascii") + b"\n"

    listing = source.tree(revision.encode("ascii"))
    names = {}
    for path, oid in listing.items():
        raw_id = bytes.fromhex(oid.decode("ascii"))
        if len(raw_id) != 20:
            raise ValueError("expected complete SHA-1 blob IDs")
        names[path.hex()] = int.from_bytes(raw_id, "big")
    if [name for name, _ in rows] != sorted(names):
        raise ValueError("tree listing and reference paths differ")

    values = {}
    for name, result in rows:
        key = names[name]
        if key in values and values[key] != result:
            raise ValueError("one content ID produced different answers")
        values[key] = result
    return (names, values), answer


Frame = tuple[dict[str, int], dict[int, object]]


def build(repo: Path, revs: list[str], job: str) -> tuple[list[Frame], list[bytes]]:
    """Build one (path-to-ID, ID-to-answer) pair and one complete line per ID in revs."""
    if job not in ("lines", "structure"):
        raise ValueError("expected lines or structure")
    repo = Path(repo).resolve()
    source = _ORACLE["History"](repo, ())
    sample, expected_outputs = [], []
    for revision in revs:
        frame, expected = _frame(source, repo, revision, job)
        sample.append(frame)
        expected_outputs.append(expected)
    return sample, expected_outputs
