"""No-clock checks of identity, pairing, rejection and report arithmetic."""
import ast
from collections import Counter
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as p
import tables


def fixture(pin, py):
    blocks = []
    for job in pin["jobs"]:
        rows = []
        for method in job["orders"][py]:
            setup = 0 if method in ("Direct", "Keys") else 100
            cleanup = 25 if method in ("Native", "LeanNative") else 0
            total = dict(Direct=6000, Keys=2000, File=5000, Zip=6500, Native=6000,
                         Blocks=3000, LeanNative=6000)[method]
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


def callbacks(folder):
    tree = ast.parse((folder / "worker.py").read_bytes())
    return {fn.name: ast.dump(fn) for fn in tree.body if isinstance(fn, ast.FunctionDef)
            and fn.name in ("prepare", "finish", "keys", "bundled")}


def pairing(pin):
    old = p.read(p.PRIOR / "sources.json")
    original = [{k: v for k, v in job.items() if k != "orders"} for job in old["jobs"]]
    current = [{k: v for k, v in job.items() if k != "orders"} for job in pin["jobs"]]
    p.need(len(original) == 20 and all(j in current for j in original), "job identity")
    p.need(len(callbacks(p.HERE)) == 4 and callbacks(p.HERE) == callbacks(p.PRIOR),
           "callback definitions changed")
    p.need(len(p.METHODS) == len(p.SEEDS) == 7 and p.EXTRA == (400992997, 761919990), "panel")
    for n, shape in p.CASES:
        neighbors = Counter()
        for py in p.BUILDS:
            orders = [j["orders"][py] for j in pin["jobs"] if (j["n"], j["shape"]) == (n, shape)]
            for column in zip(*orders, strict=True):
                p.need(Counter(column) == Counter(p.METHODS), "position imbalance")
            for row in orders:
                neighbors.update(zip(row, row[1:]))
        p.need(neighbors == Counter(list(permutations(p.METHODS, 2))*2), "neighbor imbalance")


def arithmetic(pin, records):
    lines = list(tables.report(pin, records))
    p.need(len([s for s in lines if s.startswith("| 3.")]) == 128, "missing table rows")
    _, blocks = next(tables.groups(pin, records))
    p.need(tables.compare(blocks, "Blocks", "Direct", "launch")[4:] ==
           ["2.00000", "7/0/0", "0.00300", "0.00000"], "launch ratio")
    p.need(tables.compare(blocks, "LeanNative", "Native", "setup", "cleanup")[5] ==
           "0/7/0", "setup ties")
    # Median paired saving differs from the difference between these medians.
    pairs = [(3, 4), (10, 6), (20, 90), (30, 20), (80, 70), (100, 50), (101, 101)]
    costs = [{"A": {"x": a*1000}, "B": {"x": b*1000}} for a, b in pairs]
    p.need(tables.compare(costs, "B", "A", "x")[4:] ==
           ["0.60000", "4/1/2", "0.00400", "0.07000"], "paired arithmetic")


def main():
    pin = p.locked(regenerate=True)
    pairing(pin)
    records = {py: fixture(pin, py) for py in p.BUILDS}
    with TemporaryDirectory() as tmp:
        files = [Path(tmp) / f"{py}.json" for py in p.BUILDS]
        for path, rec in zip(files, records.values(), strict=True):
            p.write(path, rec)
        p.need(p.verify(pin, files[::-1]) == records, "record roundtrip")
        reject(p.verify, pin, files[:1]*2)
        files[0].write_bytes(files[0].read_bytes() + b"\n")
        reject(p.read, files[0])
    arithmetic(pin, records)
    rec = records["313"]
    for field, value in (("answer", ""), ("n", True), ("modules", ["native_from_wheel"]),
                         ("input", ""), ("startup", True), ("compute", -1), ("inner", 1),
                         ("launch", 2), ("setup", 0.0), ("cleanup", 0), ("extra", 0)):
        changed = deepcopy(rec)
        row = next(r for r in changed["blocks"][0] if r["method"] == "LeanNative")
        row[field] = value
        reject(p.validate, changed, pin)
    changed = deepcopy(rec)
    changed["blocks"][0].reverse()
    reject(p.validate, changed, pin)
    reject(p.validate, dict(rec, blocks=rec["blocks"][:-1]), pin)
    reject(p.validate, dict(rec, lock=""), pin)
    print("Verified source identity, pairings, synthetic records and report arithmetic")


if __name__ == "__main__":
    main()
