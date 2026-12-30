"""Check, freeze and replay the schema-aware sorting comparison in PLAN.md."""

import argparse
from collections import Counter
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import runpy
import sys
from time import perf_counter_ns
from types import BuiltinFunctionType

HERE = Path(__file__).resolve().parent
N = 2048
NAMES = ("Pairs", "Buckets", "Portable", "Native", "Specialist")
CODES = [(chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26) for i in range(99)]
VERSIONS = ("313", "315")
MANIFEST = "jobs.json"
ORDER = "../../../speedups/order.py"
C_SOURCE = "../../../speedups/rankbuckets.c"
CONTROLS = "../ties/controls.py"


def read(file):
    return json.loads((HERE / file).read_bytes())


def save(file, data):
    with (HERE / file).open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=1, allow_nan=False)
        f.write("\n")


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def checksum(file):
    return sha256((HERE / file).read_bytes()).hexdigest()


def case_file(code):
    g, h = divmod(CODES.index(code), 11)
    stage = "development" if (h-4*g) % 11 in (0, 4, 8) else "confirmation"
    return f"../ties/cases/{stage}/{code}.py"


def sources(codes):
    files = ["PLAN.md", "contest.py", "tables.py", CONTROLS, ORDER, C_SOURCE]
    files += [f"../native-ties/modules{v}.json" for v in VERSIONS]
    files += [s for c in codes for s in (case_file(c), f"entries/{c}.py")]
    return {f: checksum(f) for f in files}


def binary(version):
    source = read(f"../native-ties/modules{version}.json")
    assert source["sources"]["buckets/rankbuckets.c"] == checksum(C_SOURCE)
    return {"python": source["python"], "extension": source["modules"]["Chains"]}


def functions(installed):
    ctrl = runpy.run_path(str(HERE / CONTROLS))
    fns = dict(Pairs=ctrl["pairs"], Buckets=ctrl["buckets"])
    if installed:
        from importlib.metadata import version
        from speedups import _rankbuckets, order
        v = current()
        assert version("speedups-lab") == "0.22.0"
        assert checksum(order.__file__) == checksum(ORDER)
        assert type(_rankbuckets.rank) is BuiltinFunctionType
        assert _rankbuckets.rank.__self__ is _rankbuckets
        assert binary(v) == dict(python=platform.python_version(), extension=checksum(_rankbuckets.__file__))
        fns.update(Portable=order.rank_once, Native=order.rank_bundled)
    else:
        fns["Portable"] = runpy.run_path(str(HERE / ORDER))["rank_once"]
    return fns


def current():
    v = "%d%d" % sys.version_info[:2]
    if v not in VERSIONS or platform.python_implementation() != "CPython":
        raise SystemExit("Use the measured CPython 3.13 or 3.15 environment")
    return v


def schedule(i, k):
    rng = Random(225011 + 2*i + int(k is not None))
    rows = []
    for _ in range(2):
        names = list(NAMES)
        rng.shuffle(names)
        rows.extend(names[j:] + names[:j] for j in range(len(names)))
    return rows


def load(code, fns):
    app = runpy.run_path(str(HERE / case_file(code)))
    entry = runpy.run_path(str(HERE / "entries" / (code + ".py")))
    assert all(type(entry[f]) is str and entry[f].strip() for f in ("TITLE", "IDEA"))
    return app, entry["TITLE"], dict(fns, Specialist=entry["rank"])


def answer(got, expected, where):
    if (type(got) is not tuple or len(got) != len(expected)
            or any(a is not b for a, b in zip(got, expected))):
        raise AssertionError(f"{where} changed the selected objects or their order")


def reference(app, rows):
    keys = tuple((app["primary"](r), app["secondary"](r)) for r in rows)
    positions = sorted(range(len(rows)), key=lambda i: (*keys[i], i))
    return keys, positions


def work(app, methods, rows, keys, order, k, label):
    selected = order[:k]
    expected = tuple(rows[i] for i in selected)
    budget = Counter(map(id, rows))
    groups = Counter(a for a, _ in keys)
    active = {keys[i][0] for i in selected if groups[keys[i][0]] > 1}
    required = Counter(id(row) for row, (a, b) in zip(rows, keys) if a in active)
    counts = {}

    def track(fn, log):
        def called(row):
            log[id(row)] += 1
            return fn(row)
        return called

    for name, fn in methods.items():
        left, right = Counter(), Counter()
        where = f"{label} {name} limit={k}"
        value = fn(rows, track(app["primary"], left), track(app["secondary"], right), k)
        answer(value, expected, where)
        assert left <= budget and right <= budget, where + " callback budget"
        assert k != 0 or not (left or right), where + " zero limit"
        if name in ("Portable", "Native", "Buckets"):
            assert right == required, where + " secondary calls"
            assert left == (budget if k != 0 and len(rows) > 1 else Counter()), where + " primary calls"
        counts[name] = [sum(left.values()), sum(right.values())]
    # The bundled implementation must meet the same rule in its separate rehearsal.
    counts.setdefault("Native", counts["Portable"])
    return counts


def qualify(code, fns):
    i = CODES.index(code)
    seed = 73510 + i
    app, title, methods = load(code, fns)
    rows = app["make"](N, seed)
    assert type(rows) is tuple and len(rows) == N
    raw = repr(rows)
    assert raw == repr(app["make"](N, seed)), code + " generator"
    other = app["make"](97, seed + 1000)
    mixed = list(rows[:37] + other[::3] + rows[8:20] + (tuple(list(rows[0])),))
    Random(seed).shuffle(mixed)
    probes = ((), rows[:1], rows[:53][::-1], tuple(mixed), (rows[0],) * 17)
    checks = 0
    for j, part in enumerate(probes):
        keys, positions = reference(app, part)
        for k in dict.fromkeys((0, 1, 2, 16, len(part), len(part)+1, 10**100, None)):
            work(app, methods, part, keys, positions, k, f"{code} probe {j}")
            checks += 1
    keys, positions = reference(app, rows)
    tasks = []
    for k in ((None, 16) if i % 2 == 0 else (16, None)):
        calls = work(app, methods, rows, keys, positions, k, code)
        tasks.append(dict(limit=k, calls=calls, rounds=schedule(i, k)))
    assert raw == repr(rows), code + " changed input"
    return dict(code=code, title=title, seed=seed, checks=checks, rows=digest(raw),
                keys=digest(repr(keys)), order=positions, tasks=tasks)


def roster(excluded):
    assert set(excluded) < set(CODES)
    assert all(type(v) is str and v.strip() for v in excluded.values())
    return [c for c in CODES if c not in excluded]


def build(excluded, installed=False):
    codes = roster(excluded)
    locks = sources(codes)
    fns = functions(installed)
    cases = [qualify(c, fns) for c in codes]
    assert locks == sources(codes)
    return dict(n=N, methods=list(NAMES), sources=locks, excluded=excluded,
                cases=cases, workload=digest(cases))


def locked():
    plan = read(MANIFEST)
    codes = roster(plan["excluded"])
    assert plan["sources"] == sources(codes), "source changes"
    assert plan["n"] == N and plan["methods"] == list(NAMES)
    assert digest(plan["cases"]) == plan["workload"]
    assert [c["code"] for c in plan["cases"]] == codes
    for case in plan["cases"]:
        i = CODES.index(case["code"])
        assert case["seed"] == 73510 + i and sorted(case["order"]) == list(range(N))
        limits = (None, 16) if i % 2 == 0 else (16, None)
        assert len(case["tasks"]) == 2
        for task, k in zip(case["tasks"], limits):
            assert task["limit"] == k and task["rounds"] == schedule(i, k)
            assert all(Counter(position) == dict.fromkeys(NAMES, 2) for position in zip(*task["rounds"]))
    return plan


def trial():
    v = current()
    target = f"py{v}.json"
    if (HERE / target).exists():
        raise SystemExit(f"Refusing to overwrite {target}")
    plan, seal = locked(), checksum(MANIFEST)
    fns = functions(True)
    data = []
    assert gc.isenabled()
    for case in plan["cases"]:
        code = case["code"]
        app, _, methods = load(code, fns)
        rows = app["make"](N, case["seed"])
        assert digest(repr(rows)) == case["rows"]
        for task in case["tasks"]:
            k = task["limit"]
            args = rows, app["primary"], app["secondary"], k
            expected = tuple(rows[i] for i in case["order"][:k])
            matrix = []
            for order in task["rounds"]:
                elapsed = []
                for name in order:
                    fn = methods[name]
                    start = perf_counter_ns()
                    got = fn(*args)
                    ns = perf_counter_ns() - start
                    answer(got, expected, (code, k, name))
                    del got
                    assert gc.isenabled() and ns > 0
                    elapsed.append(ns)
                matrix.append(elapsed)
            data.append([code, k, matrix])
        assert digest(repr(rows)) == case["rows"]
    assert checksum(MANIFEST) == seal and locked() == plan
    record = dict(manifest=seal, **binary(v), system=platform.system(), cpu=platform.machine(),
                  nice=os.nice(0) if hasattr(os, "nice") else None, data=data)
    save(target, dict(record, digest=digest(record)))
    print("Checked and recorded", len(data)*50, "rankings in", target)


def verify(rebuild=False):
    plan = locked()
    if rebuild:
        assert build(plan["excluded"]) == plan, "workload or callback counts changed"
    jobs = [(case["code"], job) for case in plan["cases"] for job in case["tasks"]]
    builds = {}
    for v in VERSIONS:
        raw = read(f"py{v}.json")
        seal = raw.pop("digest")
        assert digest(raw) == seal and raw["manifest"] == checksum(MANIFEST)
        assert all(raw[key] == value for key, value in binary(v).items())
        assert len(raw["data"]) == len(jobs)
        results = {}
        for (code, job), (tag, k, matrix) in zip(jobs, raw["data"]):
            assert (tag, k) == (code, job["limit"]) and len(matrix) == 10
            by_method = {name: [] for name in NAMES}
            for order, row in zip(job["rounds"], matrix):
                assert len(row) == len(NAMES)
                for name, ns in zip(order, row):
                    assert type(ns) is int and ns > 0
                    by_method[name].append(ns)
            # Twice the median in ns preserves every half unit.
            results[code, k] = {m: sum(sorted(ns)[4:6]) for m, ns in by_method.items()}
        builds[v] = results
    return plan, builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "rehearse", "trial", "verify"))
    parser.add_argument("codes", nargs="*", choices=None)
    parser.add_argument("--exclude", action="append", default=[], metavar="CODE=REASON")
    args = parser.parse_args()
    if args.codes and (args.action != "check" or set(args.codes) - set(CODES)):
        parser.error("Only check accepts a list of known application codes")
    excluded = {}
    for text in args.exclude:
        code, _, reason = text.partition("=")
        if (args.action not in ("check", "freeze") or code not in CODES or code in excluded
                or not reason.strip() or code in args.codes):
            parser.error("Use check or freeze with one --exclude CODE=REASON per exclusion")
        excluded[code] = reason
    if args.action == "check":
        methods = functions(False)
        codes = args.codes or roster(excluded)
        failed = []
        for code in codes:
            try:
                qualify(code, methods)
            except Exception as exc:
                failed.append(code)
                print(code, type(exc).__name__, str(exc)[:180])
        if failed:
            raise SystemExit("Review " + " ".join(failed))
        print("Passed", len(codes), "applications")
    elif args.action == "freeze":
        plan = build(excluded)
        save(MANIFEST, plan)
        print("Locked", len(plan["cases"])*2, "jobs in", MANIFEST, checksum(MANIFEST))
    elif args.action == "rehearse":
        plan = locked()
        assert build(plan["excluded"], installed=True) == plan, "rehearsal failed"
        print("All five methods checked on", platform.python_version())
    elif args.action == "trial":
        trial()
    else:
        plan, builds = verify(rebuild=True)
        print("Verified", sum(map(len, builds.values()))*50, "recorded rankings")


if not __debug__:
    raise SystemExit("Use standard Python with assertions enabled")

if __name__ == "__main__":
    main()
