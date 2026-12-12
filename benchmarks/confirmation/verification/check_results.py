"""Recheck raw menu trial summaries, comparison costs and stress schedules."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median

from J import stress

BASE = Path(__file__).resolve().parent
BENCH = BASE.parents[1]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def menus(path):
    batches = path.read_text(encoding="utf-8").strip().split("\n\n")
    cases = [("exact", 4608, 48), ("late-edit", 4608, 49), ("readme", 729, 54)]
    for (name, size, keys), block in zip(cases, batches, strict=True):
        lines = block.splitlines()
        require(lines[0].split() == [name, "rows", str(size), "distinct", str(keys),
                                     "rounds", "12"] and len(lines) == 10, name)
        mids, rats = {}, {}
        for i, label in enumerate(("direct", "dict", "segments", "K")):
            entry = lines[2 + 2*i].split()
            require(entry[0] == label, "method")
            raw = lines[3 + 2*i].split()
            require(raw[0] == "ns/calls" and len(raw) == 13, "samples")
            trials = [tuple(map(int, sample.split("/"))) for sample in raw[1:]]
            times, counts = zip(*trials, strict=True)
            require(min(times) > 0 and keys <= min(counts) <= max(counts) <= size, name)
            if label == "direct":
                require(min(counts) == size, "incomplete direct call")
            mid = mids[label] = median(times)
            mad = median(abs(t-mid) for t in times)
            require(entry[1:3] == [f"{mid/1000:.3f}", f"{mad/1000:.3f}"], "median")
            require("".join(entry[3:-1]) == f"{min(counts)}..{max(counts)}", "calls")
            rats[label] = entry[-1]
        for label, time in mids.items():
            require(rats[label] == f"{time / mids['K']:.3f}", "menu ratio")


def charges():
    with (BASE / "I/cost.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == len({(r["operation"], r["period"], r["allocation"], r["method"])
                              for r in rows}) and len(rows) > 0, "cost rows")
    for c in rows:
        ns = [int(c[f"r{i}_ns"]) for i in range(1, 7)]
        require(min(ns) > 0 and median(ns) == float(c["median_ns"]), "cost median")


def main():
    charges()
    balance = run_path(str(BENCH / "balance.py"))
    for tag, version in (("315", "3.15.3"), ("310", "3.10.22"), ("313", "3.13.18")):
        menus(BASE / f"G/times-{tag}.txt")
        data = json.loads((BASE / f"J/stress-{tag}.json").read_bytes())
        require(data["python"] == version and str(data["hash_seed"]) == "280173", "version")
        require(data["script"] == sha256((BASE / "J/stress.py").read_bytes()).hexdigest(),
                "wrong runner")
        require(list(data["cases"]) == [*stress.OLD, "projected_hidden", "image_ids",
                                        "late_squares"], "roster")
        for name, digest in data["sources"].items():
            require(sha256((BENCH / name).read_bytes()).hexdigest() == digest, name)
        stress.show(data, balance)


if __name__ == "__main__":
    main()
