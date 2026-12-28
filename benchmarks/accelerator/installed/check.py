"""Exercise balanced orders, record rejection, exact medians and report generation offline."""
from collections import Counter
from itertools import permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import protocol as p
import tables


def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("bad data accepted")


def synthetic(pin, py):
    """Only in-memory fixtures. Never save these as measurements."""
    env = dict(py=py, python=f"3.{py[1:]}.0", macos="15.0", machine="arm64",
               seed=p.HASHSEED, wheel=pin["wheels"][py]["sha256"])
    blocks = []
    for i, spec in enumerate(pin["schedule"]):
        case = pin["cases"][spec["case"]]
        job = case["jobs"][str(spec["seed"])]
        observations = []
        for j, arm in enumerate(spec["order"]):
            imports = 100 if arm in "NPL" else 0
            build = 5000 if arm == "L" else 0
            bind = 80 if imports and case["task"] == "shipping" else 0
            run = 1100 + 11*i + j + (400 if arm in "DC" and case["mix"] == "repeat" else 0)
            total = imports + build + bind + run
            observations.append(dict(
                **job, arm=arm, modules=p.modules(case["task"], arm),
                heavy=["pathlib", "typing"] if arm == "L" else [],
                artifact=dict(sha256="a"*64, size=1000) if arm == "L" else None,
                read=20, imports=imports, bind=bind, build=build, run=run,
                total=total, process=total + 2500))
        blocks.append(dict(spec=dict(spec), observations=observations))
    return dict(lock=p.mark(pin), runtime=env, blocks=blocks)


def run():
    pin = driver.locked()
    schedule = pin["schedule"]
    p.need(len(schedule) == 212 and sum(len(s["order"]) for s in schedule) == 840, "design")
    for seed in p.SEEDS:
        pairs = [s["order"] for s in schedule if s["panel"] == "build" and s["seed"] == seed]
        p.need(sorted(pairs) == ["LN", "NL"], "unbalanced local pair")
        for case in p.CASES:
            rows = [s["order"] for s in schedule if s["panel"] == "main" and
                    s["seed"] == seed and s["case"] == case]
            p.need(len(rows) == 4 and all(set(col) == set(p.ARMS) for col in zip(*rows)),
                   "position balance")
            p.need(Counter(pair for row in rows for pair in zip(row, row[1:]))
                   == Counter(permutations(p.ARMS, 2)), "adjacency balance")
    p.need(p.twice([5, 2, 12, 6]) == 11 and p.twice([6, 4, 8]) == 12, "half nanosecond")
    seq = [(16, 12, 10, 11), (256, 17, 18, 17), (1024, 19, 19, 18)]
    p.need(tables.crossings(seq) == (16, 1024, [256])
           and tables.crossings(seq[:1]) == (16, None, [])
           and tables.crossings(seq[1:2]) == (None, None, []), "crossings")
    records = {py: synthetic(pin, py) for py in p.PYTHONS}
    for py, record in records.items():
        p.need(p.validate(record, pin) == py and len(p.wire(record)) < 3_899_000, "record")
    report = tables.render(pin, records)
    p.need(report.count("| labels |") == 56 and report.count("| shipping |") == 64,
           "missing report rows")
    record = records["313"]
    block = record["blocks"][0]
    direct = next(v for v in block["observations"] if v["arm"] == "D")
    local = next(v for v in record["blocks"][-1]["observations"] if v["arm"] == "L")
    for obj, key, change in (
        (record, "lock", "0"*64), (record, "blocks", record["blocks"][:-1]),
        (record["runtime"], "wheel", "0"*64), (record["runtime"], "machine", "x86_64"),
        (block["spec"], "order", "DDDD"), (block["spec"], "row", False),
        (block, "observations", block["observations"][::-1]), (direct, "reply", "0"*64),
        (direct, "file", "0"*64), (direct, "job", "0"*64), (direct, "read", True),
        (direct, "process", direct["read"] + direct["total"]), (direct, "total", 1),
        (direct, "imports", 1), (direct, "modules", ["speedups"]), (direct, "artifact", {}),
        (local, "heavy", []), (local, "build", 0), (local, "bind", 0), (local, "artifact", None),
    ):
        saved = obj[key]
        obj[key] = change
        reject(lambda: p.validate(record, pin))
        obj[key] = saved
    p.validate(record, pin)
    with TemporaryDirectory() as t:
        tmp = Path(t) / "envelope"
        tmp.write_bytes((driver.HERE / "sources.json").read_bytes() + b"\n")
        reject(lambda: driver.read(tmp))
    print("Verified 212 orders, 840 entries per build, report coverage and corruption checks")


if __name__ == "__main__":
    run()
