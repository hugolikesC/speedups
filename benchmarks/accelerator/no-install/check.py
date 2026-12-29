"""Exercise validation, scheduling and table arithmetic on synthetic values only."""
from collections import Counter
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema as p
import tables


def fixture(pin, py):
    blocks = []
    for job in pin["jobs"]:
        rows = []
        for method in job["orders"][py]:
            setup = 0 if method in ("Direct", "Keys") else 100
            cleanup = 25 if method == "Native" else 0
            total = dict(Direct=6000, Keys=2000, File=3000, Zip=6500, Native=6000)[method]
            rows.append(dict(method=method, modules=p.MODULES[method], input=job["input"],
                             answer=job["answer"], n=job["n"], startup=10, read=40, setup=setup,
                             compute=1000, cleanup=cleanup, inner=setup+1000+cleanup, launch=total))
        blocks.append(rows)
    return dict(py=py, python=f"3.{py[1:]}.0", macos="13.0", machine="arm64",
                lock=p.stamp(pin), blocks=blocks)


def reject(fn, *args):
    try:
        fn(*args)
    except (KeyError, ValueError):
        return
    raise AssertionError("invalid record accepted")


def main():
    pin = p.locked(regenerate=True)
    for n, shape in p.CASES:
        neighbors = Counter()
        for py in p.BUILDS:
            orders = [job["orders"][py] for job in pin["jobs"]
                      if (job["n"], job["shape"]) == (n, shape)]
            for column in zip(*orders, strict=True):
                p.need(Counter(column) == Counter(p.METHODS), "position imbalance")
            for row in orders:
                neighbors.update(zip(row, row[1:]))
        p.need(neighbors == Counter(list(permutations(p.METHODS, 2))*2), "neighbor imbalance")
    records = {py: fixture(pin, py) for py in p.BUILDS}
    with TemporaryDirectory() as tmp:
        files = [Path(tmp) / f"{py}.json" for py in p.BUILDS]
        for path, rec in zip(files, records.values(), strict=True):
            p.write(path, rec)
        p.need(p.verify(pin, files[::-1]) == records, "record roundtrip")
        reject(p.verify, pin, files[:1]*2)
        files[0].write_bytes(files[0].read_bytes() + b"\n")
        reject(p.read, files[0])
    report = list(tables.report(pin, records))
    p.need(len([s for s in report if s.startswith("| 3.")]) == 64, "missing rows")
    by_method = {r[3]: r[7:] for r in tables.results(pin, records)}
    p.need(by_method["File"] == ["2.00000", "5/0/0", "0.00000", "0.66667", "0/0/5",
                                  "0.00100"] and by_method["Native"][1] == "0/5/0",
           "paired arithmetic")
    rec = records["313"]
    for field, value in (("answer", ""), ("n", True), ("modules", ["other"]), ("input", ""),
                         ("startup", True), ("compute", -1), ("inner", 1), ("launch", 2),
                         ("setup", 0.0), ("cleanup", False), ("extra", 0)):
        changed = deepcopy(rec)
        changed["blocks"][0][0][field] = value
        reject(p.validate, changed, pin)
    changed = deepcopy(rec)
    changed["blocks"][0].reverse()
    reject(p.validate, changed, pin)
    reject(p.validate, dict(rec, blocks=rec["blocks"][:-1]), pin)
    reject(p.validate, dict(rec, lock=""), pin)
    print("Verified synthetic records, controls, pairings and report")


if __name__ == "__main__":
    main()
