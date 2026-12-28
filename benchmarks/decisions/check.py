"""Synthetic checks only, using a counter in place of the clock. No enrolled modules."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from functools import cache
from io import StringIO
from itertools import count
import operator
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls
import guards
import tables
import trial as t
from trial import e, need


def rejects(fn, *args):
    try:
        fn(*args)
    except (ValueError, TypeError, guards.AtSetting, KeyError):
        return
    raise AssertionError("accepted malformed evidence or illegal operation")


def schedules():
    for dev, methods in ((True, e.DEV), (False, e.TEST)):
        n = len(methods)
        positions = [Counter() for _ in methods]
        adjacent = Counter()
        for job in range(10 if dev else 1):
            plan = e.orders(dev, job, f"fixture/{job}")
            need(plan[0] == list(range(n)) and len(plan) == (7 if dev else 11), "warmup")
            rows = plan[1:]
            need(len(set(map(tuple, rows))) == len(rows), "distinct orders")
            for row in rows:
                need(sorted(row) == list(range(n)) and row[::-1] in rows, "order reversal")
                for i, item in enumerate(row):
                    positions[i][item] += 1
                adjacent.update(zip(row, row[1:]))
        need(all(row == Counter(dict.fromkeys(range(n), 2)) for row in positions), "position balance")
        need(len(adjacent) == n*(n-1) and set(adjacent.values()) == {2}, "neighbor balance")


def contracts():
    big = controls.MAXIMUM
    xs = (*range(16), big-1, big)
    for op in (operator.eq, operator.ne, operator.lt, operator.le, operator.gt, operator.ge):
        for k in (-2**170, -1, *xs, big+1, 2**175):
            for fn in (lambda x: op(x, k), lambda x: op(k, x)):
                last = controls.last(fn)
                for x in xs:
                    interval = controls.Range(x)
                    expected = fn(x)
                    need(fn(interval) is expected and fn(guards.Witness(x)) is expected
                         and last(x) is expected, "comparison")
                    need(0 <= interval.lo <= x <= interval.hi <= big, "containment")
                    need(all(fn(z) is expected for z in xs if interval.lo <= z <= interval.hi),
                         "unsafe reuse")
    w = guards.Witness(7)
    for op in (bool, hash, str, repr, int, lambda x: x+1, lambda x: x == x,
               lambda x: x._value, lambda x: x < False, lambda x: x == 1.0):
        rejects(op, w)
    rejects(guards.case, (((1 << 63),), (0,)*96))
    rejects(guards.case, ("ü" * 129_000, (0,)*96))
    rejects(guards.case, ((0,)*20_001, (0,)*96))
    rejects(guards.case, (([],), (0,)*96))
    for queries in ((True,)*96, (0,)*95, (0,)*385, (-1,)*128, (1 << 63,)*96):
        rejects(guards.case, ((), queries))
    guards.case(((b"q", -big, False, None), (big,)*384))
    need(not guards.same((0, (1,)), (0, (True,))), "typed equality")
    values = (0, False, None, "", b"", (), (1,), ((1,),), (1, ()), ((), 1))
    need(len({e.stamp(v) for v in values}) == len(values), "typed stamp")
    value = (b"x"*80_000, "ab"*8)
    need(e.stamp((value, value)) == e.stamp((value, e.fresh(value))), "stable stamp")
    for n in (1025, 1024):
        too_long = (0,)*n
        dummy = SimpleNamespace(prepare=lambda d: lambda x: too_long,
                                reference=lambda d, x: too_long)
        rejects(guards.oracle, dummy, (), (0,)*200)
    for make in controls.BASE.values():
        guards.policy(make)
    rejects(guards.policy, cache)
    rejects(guards.policy, lambda solve: lambda x: solve(7))


APP = '''
def label():
    return "basic-tier"

def cases(seed):
    return {"ordinary": ((seed, 9), (1, 9, 10, 99)*24),
            "adverse": ((seed, 7), tuple(range(96)))}

def reference(data, x):
    return x < data[1]

def prepare(data):
    return lambda x: data[1] > x

def specialist(data):
    return lambda x: x < data[1]
'''

LATE = APP + '''
starts = 0
def specialist(data):
    global starts
    starts += 1
    if starts == 3:
        return lambda x: 1
    return lambda x: x < data[1]
'''


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fixture(root):
    for source in t.SOURCES:
        write(root / source, "placeholder for " + source)
    write(root / "policies/A/policy.py", "def make(solve): return solve\n")
    write(root / "policies/B/policy.py", "from functools import lru_cache\ndef make(s): return lru_cache(128)(s)\n")
    write(root / "policies/C/policy.py", "def make(solve): return lambda x: solve(0)\n")
    write(root / "held/AB/workload.py", APP)
    write(root / "held/AC/workload.py", LATE)
    write(root / "held/AD/workload.py", APP + "\ndef prepare(data): return lambda x: x + 1 < data[1]+1\n")


def clock_record(context, version):
    env = dict(python=version+".0", os="Darwin", machine="arm64", hash_seed=t.HASH_SEED)
    body = t.collect(context, env, full=True, tick=count(100, 3).__next__)
    t.strip(body)
    return t.seal(body)


def size_budget():
    # Overcount deliberately with full maximum-width times plus errors and counters.
    number = (1 << 63)-1
    row = dict(input="f"*64, output="a"*64, queries=384, distinct=384,
               errors=dict.fromkeys(e.TEST, "a"*100), calls=dict.fromkeys(e.TEST, [number, number]),
               ns=dict.fromkeys(e.TEST, [number]*11), order=e.orders(False, 0, "test"))
    panels = {c: dict(label="a"*100, jobs={f"{c}/{k}/{s}": row for k in e.KINDS
                                          for s in (2**31-2, 2**31-1)}) for c in e.APPS}
    need(len(t.wire(panels)) + 10_000 < t.LIMIT, "application record budget")


def lifecycle(root):
    fixture(root)
    hold = t.policy_lock()
    t.store(root / "policies.json", hold)
    with patch.object(t, "load", side_effect=AssertionError("import on enrollment")):
        frozen = t.application_lock(root / "held")
    t.store(root / "applications.json", frozen)
    rejects(t.enrollment, {"sha256": "bad"})
    context = t.context("development")
    data = clock_record(context, "3.13")
    t.store(root / "development.json", data)
    dev = t.verify(data, context, replay=True)
    need(t.ranking(dev) == ["A", "B"], "developer eligibility or tie")
    jobs = t.development_jobs(dev)
    need(all(j["calls"]["Direct"][0] == j["queries"] for j in jobs), "direct counts")
    altered = deepcopy(dev)
    t.development_jobs(altered)[0]["ns"]["B"] = [10**12] + [2] * 6
    need(t.ranking(altered) == ["B", "A"], "excluded warmup")
    forged = deepcopy(dev)
    t.development_jobs(forged)[0]["ns"]["A"][1] = True
    rejects(t.verify, t.seal(forged), context)
    forged = deepcopy(dev)
    t.development_jobs(forged)[0]["order"][1].reverse()
    rejects(t.verify, t.seal(forged), context)
    selected = t.choose(hold, frozen, data)
    t.store(root / "choice.json", selected)
    need(len(set(selected["record"]["seeds"])) == 2, "fresh seeds")
    need(b"ranked first" in tables.report(True), "pre-opening report")
    (root / "held").rename(root / "parameters")
    transfer = t.context("transfer")
    for version, suffix in (("3.13", "313"), ("3.15", "315")):
        result = clock_record(transfer, version)
        t.store(root / f"py{suffix}.json", result)
        body = t.verify(result, transfer)
        t.verify(result, transfer, replay=True)
        a, b = tables.jobs(body, "AB", "ordinary")
        need(a["calls"]["Exact"] == [4, 0] and b["calls"]["Chosen"] == [96, 0], "call count")
        need("Special" not in a["calls"], "unobserved specialist")
        failure = tables.jobs(body, "AC", "ordinary")[0]
        need(failure["errors"]["Special"] == "answer-0-mismatch@2" and
             len(failure["ns"]["Special"]) == 2, "late wrong type")
        need(tables.pair(failure, tables.GROUPS["All"]) is None, "lost specialist")
        need(tables.pair(failure, tables.GROUPS["Generic"]) is not None, "generic available")
        need(all("error" in j for j in tables.jobs(body, "AD", "ordinary")), "arithmetic guard")
        need(body["programs"]["CU"]["error"] == "missing-application", "tail of inventory")
        changed = deepcopy(body)
        tables.jobs(changed, "AB", "ordinary")[0]["calls"]["Exact"][0] += 5
        rejects(t.verify, t.seal(changed), transfer)
        changed = deepcopy(body)
        tables.jobs(changed, "AB", "adverse")[0]["output"] = "c" * 64
        rejects(t.verify, t.seal(changed), transfer)
    report = tables.report(False)
    need(b"parameter" in report and b"Special" in report and
         b"answer-0-mismatch@2" in report and b"missing-application" in report, "complete report")
    write(root / "parameters/AB/workload.py", APP + "# changed\n")
    rejects(t.context, "transfer")
    write(root / "policies/A/policy.py", "# changed\n")
    rejects(t.development_lock)


def main():
    schedules()
    contracts()
    size_budget()
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as path, redirect_stdout(StringIO()):
        with patch.object(t, "HERE", Path(path)):
            lifecycle(Path(path))
    print("Synthetic comparison, contract, ordering, lock, failure, selection and replay checks passed.")


if __name__ == "__main__":
    main()
