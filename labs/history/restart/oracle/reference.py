"""Full recomputation on an ordered list of already-local Git commits."""
from pathlib import Path
import re
from runpy import run_path

# Load only the two trusted helpers beside this lab, never modules from the target repo.
LAB = Path(__file__).resolve().parents[2]
History = run_path(str(LAB / "git_history.py"))["History"]
incremental = run_path(str(LAB / "incremental.py"))


class OrderedHistory(History):
    """Use positions as snapshot labels so repeats and arbitrary order work."""

    def revisions(self):
        raw = self._read("cat-file", "--batch-check=%(objectname) %(objecttype)",
                         data=b"".join(oid + b"\n" for oid in self.commits))
        if raw.splitlines() != [oid + b" commit" for oid in self.commits]:
            raise ValueError("expected locally available commit objects")
        return range(len(self.commits))

    def tree(self, position):
        return super().tree(self.commits[position])


def _lists(value):
    return [_lists(x) for x in value] if isinstance(value, tuple) else value


def reference(root: Path, commits: list[str], job: str) -> list[list]:
    """Fully evaluate every regular .py path at each commit, in caller order."""
    if job not in ("lines", "structure"):
        raise ValueError("job must be lines or structure")
    if any(not isinstance(c, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", c) for c in commits):
        raise ValueError("expected 40-hex commit IDs")
    if not commits:
        return []
    source = OrderedHistory(root, tuple(c.lower().encode("ascii") for c in commits))
    result = incremental["evaluate"](source, incremental[job], "full")
    return [[[path.hex(), _lists(value)] for path, value in sorted(result.snapshots[i].items())]
            for i in range(len(commits))]
