"""Synthetic checks of the archived algorithms, oracle and batch protocol. No held inputs."""
from collections import Counter
from copy import deepcopy
from itertools import count, product
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import operation as op
import tables
import trial as t
from operation import need


def rejects(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("expected a rejected record or input")


def reference(payload):
    _, cells, rows, edits = payload

    def solve():
        return tuple(next((s for s in range(a, b-w+1) if min(cells[s:s+w]) >= h), None)
                     for a, b, h, w in rows)

    frames = [solve()]
    for i, value in edits:
        cells = cells[:i] + (value,) + cells[i+1:]
        frames.append(solve())
    return tuple(frames), cells


def algorithms():
    # No archived application generator is called.
    methods = []
    for role, relative in t.PRIOR.items():
        path = t.HERE / relative
        module, error = t.load(path, t.digest(path.read_bytes()), "example_" + role)
        need(error is None, "archived import")
        methods.extend(getattr(module, name) for kind, name in t.BINDINGS.values() if kind == role)
    need(len(methods) == 5, "archived method count")

    def check(payload):
        op.validate(payload)
        expected = reference(payload)
        answer, work = op.oracle(payload)
        need(op.failure(answer, expected) is None, "fresh oracle")
        need(work["changes"] == sum(x != y for a, b in zip(expected[0], expected[0][1:])
                                    for x, y in zip(a, b)), "changed answer count")
        for method in methods:
            need(op.failure(method(payload), expected) is None, method.__name__)

    rows = tuple((a, b, 1, length) for a in range(6) for b in range(a, 6) for length in range(1, 7))
    for bits in product((0, 1), repeat=5):
        edits = tuple((i, v) for i in range(5) for v in (1-bits[i], 1-bits[i], bits[i]))
        check(("booking", bits + (0, 1, 2), rows, edits))
    m = op.MAXIMUM
    check(("booking", (m,)*208,
           ((0, 208, m, 64), (0, 208, m, 65), (62, 208, m, 129),
            (0, 208, 1, m), (64, 64, 1, 1), (0, 208, m, 64)),
           ((63, 0), (64, 0), (65, 0), (1, 0), (63, m), (64, m), (65, m), (1, m))))
    # The first solution repeatedly moves forward and backward.
    check(("booking", (1,)*16, ((0, 16, 1, 3), (0, 8, 1, 3), (1, 16, 1, 2), (2, 12, 1, 4)),
           ((0, 0), (3, 0), (5, 0), (7, 0), (8, 0), (0, 1), (3, 1), (0, 0), (7, 1))))


def inputs():
    tag, cells, rows, edits = "booking", (1,)*8, ((0, 8, 1, 2),)*4, ((0, 0),)*4
    for problem in (("caption", cells, rows, edits), (tag, cells[:-1], rows, edits),
                    (tag, cells + (True,), rows, edits), (tag, cells + (-1,), rows, edits),
                    (tag, cells, rows[:3], edits), (tag, cells, rows, edits[:3]),
                    (tag, cells, rows, edits + ((0, 2**31),)),
                    (tag, cells, rows, edits + ((False, 1),)),
                    (tag, cells, rows, edits + ((8, 1),)),
                    (tag, (0,)*4096, ((0, 4096, 2, 1),)*192, edits)):
        rejects(op.validate, problem)
    for bad in ((-1, 3, 1, 1), (2, 1, 1, 1), (0, 9, 1, 1), (0, 2, 0, 1), (0, 1, True, 1),
                (0, 1, 1, 0), (0, 1, 1, 2**31), (0, 2), [0, 3, 1, 1]):
        rejects(op.validate, (tag, cells, rows + (bad,), edits))
    result, _ = op.oracle((tag, cells, rows, edits))
    frames, last = result
    need(op.failure((frames, (False, *last[1:])), result) == "final-0", "Boolean as zero")
    need(op.failure((frames[::-1], last), result) == "mismatch-0-0", "frame order")
    need(op.failure((frames[:-1], last), result) == "frame-count", "missing no-op frame")


def schedules():
    first, *orders = t.schedule("A/ordinary/1")
    need(first == "012345" and len(set(orders)) == len(orders) == 12, "unique orders")
    edges = Counter(pair for row in orders for pair in zip(row, row[1:]))
    for position in zip(*orders):
        need(Counter(position) == Counter(first*2), "positions")
    for a, b in product(first, repeat=2):
        if a != b:
            need(edges[a, b] == 2 and sum(s.index(a) < s.index(b) for s in orders) == 6, "balance")
    for n in (1, 9, 11):
        need(tuple(c for i in range(n) for c in t.batch(f"{i+1}/{n}")) == t.CODES, "coverage")


APP = '''
def label():
    return "synthetic-check"

def cases(seed):
    rows = ((0, 8, 2, 2), (0, 8, 1, 1), (3, 3, 1, 1), (3, 8, 8, 1))
    edits = ((0, 1), (0, 1), (4, 10), (0, 3))
    def job(height):
        return ("booking", (height, 3, 0, 4, 3, 2, 4, seed), rows, edits)
    return {"ordinary": job(3), "adverse": job(1)}

def special(payload):
    _, cells, rows, edits = payload
    def display():
        return tuple(next((s for s in range(a, b-w+1)
                           if all(v >= h for v in cells[s:s+w])), None) for a, b, h, w in rows)
    frames = [display()]
    for i, value in edits:
        cells = cells[:i] + (value,) + cells[i+1:]
        frames.append(display())
    return tuple(frames), cells
'''

LATE = APP + '''
base, calls = special, 0
def special(payload):
    global calls
    calls += 1
    frames, cells = base(payload)
    if calls == 3:
        frames = ((False,) + frames[0][1:], *frames[1:])
    return frames, cells
'''


def synthetic(base):
    root = base / "placement"
    root.mkdir()
    for path in t.PRIOR.values():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(t.HERE / path, file)
    for name in t.SOURCES:
        (root / name).write_text("fixture " + name, encoding="ascii")
    for code, source in (("A", APP), ("B", LATE), ("C", APP.replace("4, seed", "4, 1")),
                         ("D", APP.replace("0, 8, 2, 2", "0, 9, 2, 2"))):
        (root / code).mkdir()
        (root / code / "workload.py").write_text(source, encoding="ascii")
    with patch.object(t, "HERE", root):
        frozen = t.manifest()
        (root / "sources.json").write_bytes(t.wire(frozen)+b"\n")
        seeds = frozen["record"]["seeds"]
        need(len(set(seeds)) == 2 and all(10_000_000 <= x < 2**31 for x in seeds), "seed domain")
        paths = []
        for tag in tables.BUILDS:
            env = dict(python=tag+".0", os="Darwin", arch="arm64", hashseed=t.HASH_SEED)
            record = t.record(frozen, "1/1", env, count(1, 5).__next__)
            body = t.verify(record, frozen)
            t.verify(record, frozen, replay=True)
            path = root / (tag+".json")
            path.write_bytes(t.wire(record)+b"\n")
            paths.append(path)
        key = f"B/ordinary/{seeds[0]}"
        row = body["programs"]["B"]["jobs"][key]
        need(row["errors"] == {"Special": "type-0@2"} and len(row["ns"]["Special"]) == 2,
             "late Boolean mismatch")
        for field in ("input", "work", "ns", "order", "errors"):
            alt = deepcopy(body)
            bad = alt["programs"]["B"]["jobs"][key]
            if field == "input":
                bad[field] = "a"*64
            elif field == "work":
                bad[field]["changes"] += 1
            elif field == "ns":
                bad[field]["Direct"][1] = True
            elif field == "order":
                bad[field][1] = bad[field][2]
            else:
                bad[field]["Special"] = "call-TypeError@2"
            rejects(t.verify, t.seal(alt), frozen)
        data, _ = tables.combine(frozen, paths)
        jobs, labels, issues = tables.paired(data, seeds)
        need(tuple(tables.classify(jobs, seeds)) == ("A",), "incomplete applications")
        need(labels["A"] == "synthetic-check" and any("identical-seeds" in str(x) for x in issues),
             "input duplication")
        result = tables.report(paths)
        need(b"[CU](CU/)" in result and b"type-0@2" in result and b"missing-application" in result,
             "complete report")
        rejects(tables.combine, frozen, paths + paths)
        disagreement = deepcopy(data)
        disagreement["3.15", "A"]["jobs"][f"A/adverse/{seeds[0]}"]["output"] = "f"*64
        need(not tables.classify(tables.paired(disagreement, seeds)[0], seeds), "cross-build drift")
        (root / "A/workload.py").write_text(APP + "# changed\n", encoding="ascii")
        rejects(t.locked)


def gates():
    seeds = (17, 29)
    jobs = {}
    for tag, code, kind, seed in product(tables.BUILDS, ("A", "B", "AA", "Z"), t.KINDS, seeds):
        cost = dict.fromkeys(t.METHODS, 100_000)
        cost["AH"] = 50_000 if kind == "ordinary" else 200_000
        jobs[tag, code, kind, seed] = cost, {"changes": 1}
    scores = tables.classify(jobs, seeds)
    need(all(s.major and s.robust and not s.strict for s in scores.values()), "gate equality")
    jobs["3.15", "A", "ordinary", 17][0]["Special"] -= 1
    jobs["3.13", "B", "adverse", 29][0]["Chart"] -= 1
    scores = tables.classify(jobs, seeds)
    need(scores["A"].flags == ("", "GD") and scores["A"].robust, "duration or GM")
    need(scores["B"].flags == ("A", "") and not scores["B"].robust, "adverse")
    need(tables.ranking(scores) == ["Z", "AA", "B", "A"], "rank")
    jobs["3.15", "A", "ordinary", 17][0]["Special"] = 50_000
    need("W" in tables.classify(jobs, seeds)["A"].flags[1], "tie")


def budget():
    example = dict(input="f"*64, output="a"*64, input_bytes=2**20, output_bytes=2**20,
                   order=t.schedule("key"), errors=dict.fromkeys(t.METHODS, "x"*100),
                   ns=dict.fromkeys(t.METHODS, [2**63-1]*13),
                   work={str(i)*16: 2_000_000 for i in range(16)})
    jobs = {f"CU/{kind}/{seed}": example for kind in t.KINDS for seed in (2**31-1, 2**31-2)}
    data = dict.fromkeys(t.CODES, dict(label="x"*100, jobs=jobs))
    need(len(t.wire(data)) + 10_000 < t.LIMIT, "whole-build capacity")


if __name__ == "__main__":
    inputs()
    schedules()
    algorithms()
    gates()
    budget()
    with TemporaryDirectory() as folder:
        synthetic(Path(folder))
    print("Placement oracle, five archived methods, schedules, gates and synthetic records passed.")
