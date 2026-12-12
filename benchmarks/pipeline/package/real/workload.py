"""Prepare two fixed-schema views of each published live history."""

import hashlib
import json
from pathlib import Path


LIVE = Path(__file__).resolve().parents[4] / "labs" / "history" / "live"
INPUTS = {
    "counts.json": "55075909c9baa04f44fba5068ec335dab27e9ec418e1182a86eccf47b06bdd3e",
    "results.json": "bcaabd679735c61ccf1d6eba750c03851990f2ebf5645e35619625aef4336d4a",
}
COUNTS = ("paths", "checks", "payload_bytes", "trees_read", "tree_bytes", "trees_held")
FIELDS = ("revision", *COUNTS, "structure_ns", "lines_ns")
SLOTS = 16


def _read(name):
    source = (LIVE / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != INPUTS[name]:
        raise ValueError(f"unexpected source for {name}")
    return json.loads(source)


def _reply_medians(job):
    """One whole-nanosecond median per revision for the tree worker."""
    _warmup, *scored = job["rounds"]
    if len(scored) != 8:
        raise ValueError("expected one warmup and eight recorded rounds")
    timings = []
    for row in scored:
        tree = row["observations"]["tree"]
        ns = tree["intervals_ns"]
        if len(ns) != SLOTS + 1 or sum(ns) != tree["total_ns"]:
            raise ValueError("inconsistent reply intervals")
        timings.append(ns[:-1])  # Last interval is final process exit.
    medians = []
    for column in zip(*timings, strict=True):
        ordered = sorted(column)
        medians.append((ordered[3] + ordered[4]) // 2)
    return medians


def cases():
    """Return {case: (labels, snapshots)} in the source's project order.

    Each snapshot is a tuple of scalar values in label order. Each history
    contains all revisions seen so far. Its current view contains only the
    latest revision. All input processing happens before this function returns.
    """
    counts = _read("counts.json")
    results = _read("results.json")
    if results["sources"]["counts.json"] != INPUTS["counts.json"]:
        raise ValueError("counts belong to a different study")

    current_labels = ("project", *FIELDS)
    history_labels = ("project", *(f"r{i:02d}_{key}" for i in range(1, SLOTS + 1)
                                   for key in FIELDS))
    views = {}
    for project in results["projects"]:
        run = results["runs"][project]
        structure = _reply_medians(run["jobs"]["structure"])
        lines = _reply_medians(run["jobs"]["lines"])
        series = zip(run["revisions"], counts[project], structure, lines, strict=True)
        dashboard = [project] + [None] * (SLOTS * len(FIELDS))
        history, current = [], []
        for i, (revision, work, outline_ns, line_ns) in enumerate(series):
            entry = (revision, *(work[k] for k in COUNTS), outline_ns, line_ns)
            start = 1 + i * len(FIELDS)
            dashboard[start:start + len(FIELDS)] = entry
            history.append(tuple(dashboard))
            current.append((project, *entry))
        views[f"{project}_history"] = history_labels, history
        views[f"{project}_current"] = current_labels, current
    return views
