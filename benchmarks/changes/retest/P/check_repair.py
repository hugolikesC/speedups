"""Verify a narrowly scoped post-study repair. Never use it to replace locked data."""
import csv
from itertools import groupby, permutations
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from P.check import ORIGINAL, inspect, reproducers
from P.witness import METHODS, source_digest
from P.repaired import run
import benchmark
import check_dashboard
import measure as protocol


def verify_times():
    with (HERE / "times.csv").open(encoding="utf-8", newline="") as f:
        data = list(csv.DictReader(f))
    assert all(row["python"] == "3.15.3" and row["hashseed"] == "280173"
               and row["E_sha256"] == ORIGINAL and int(row["elapsed_ns"]) > 0 for row in data)
    seen = set()
    for key, group in groupby(data, lambda r: (r["seed"], r["case"])):
        assert key not in seen
        seen.add(key)
        rows = list(group)
        assert len(rows) == 18
        order = []
        for rep in range(1, 7):
            block = [r for r in rows if int(r["round"]) == rep]
            assert [r["position"] for r in block] == ["1", "2", "3"]
            order.append(tuple(r["method"] for r in block))
        assert set(order) == set(permutations(METHODS))
        times = [median(int(r["elapsed_ns"]) for r in rows if r["method"] == m)
                 for m in ("direct", "validate", "E")]
        print(*key, *(f"{t/1e6:.4f}" for t in times))
    assert seen == {(str(s), k) for s in (399989, 771217)
                    for k in ("p-tariffs", "p-neighbor", "p-tickets", "p-summaries",
                              "p-history", "p-archive", "p-opening", "p-live")}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("use Python without -O")
    assert source_digest() == ORIGINAL
    for name, case, _ in reproducers():
        for label, fn in [("repaired", run), *benchmark.methods().items()]:
            defects, _, _ = inspect(fn, case)
            assert bool(defects) == (label == "E"), (name, label, defects)
    check_dashboard.audit(run)
    protocol.audit(run)
    for path in ("D/probe.py", "retest/Q/probe.py", "retest/audit/audit.py"):
        assert protocol.load(path).audit(run)["ok"]
    print("Post-study repair passed the five reproductions and all eligibility checks.")
    print("Historical timings in ms for direct, validation and original E")
    verify_times()
