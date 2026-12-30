"""Register, run and verify the prefix study. Timing is opt-in."""
from base64 import b64encode, b64decode
from collections import Counter
import argparse
import gc
import importlib.util
import json
import os
from pathlib import Path
from random import Random
from struct import pack, unpack
import runpy
import sys
import sysconfig
from time import perf_counter_ns
from types import SimpleNamespace

if not __debug__:
    raise RuntimeError("Enable assertions")

HERE = Path(__file__).resolve().parent
route = SimpleNamespace(**runpy.run_path(str(HERE / "../rank-route/driver.py")))
apps = SimpleNamespace(**runpy.run_path(str(HERE / "outside.py")))
old = route.old
sha = route.sha
N = route.N
MID = (65, 128, 256, 512, 1024, 1025, 2048, 3072)
LIMITS = (1, 16, 64, *MID, None)
CONTROLS = ("Automatic", "Columns", "Getters", "Sort")
METHODS = (*CONTROLS, "Width")
BUILDS = route.VERSIONS
PER_BUILD = (18 + 99) * len(LIMITS) * 10 * len(METHODS)


def read(file):
    return json.loads((HERE / file).read_bytes())


def save(file, obj):
    with (HERE / file).open("x", encoding="utf-8") as dest:
        json.dump(obj, dest, separators=(",", ":"), allow_nan=False)
        dest.write("\n")


def binary(folder):
    version = old.version()
    images = route.installed()
    assert images == route.read(f"modules{version}.json")
    target = folder.resolve() / ("_width" + sysconfig.get_config_var("EXT_SUFFIX"))
    assert target.is_file() and not target.is_symlink()
    spec = importlib.util.spec_from_file_location("_width", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    signature = dict(wheel=images, prototype=sha(target), source=sha(HERE / "width.c"))
    return signature, module.rank


def sources():
    paths = ["PLAN.md", "driver.py", "tables.py", "build.py", "width.c", "stress.py",
             "outside.py", "../rank-route/driver.py", "../rank-route/jobs.json",
             "../frontier/driver.py", "../ties/controls.py"]
    paths.extend(f"../rank-route/new/{code}.py" for code in route.CODES)
    paths.extend(f"modules{v}.json" for v in BUILDS)
    for v in BUILDS:
        bundle = read(f"modules{v}.json")
        assert bundle["wheel"] == route.read(f"modules{v}.json")
        assert bundle["source"] == sha(HERE / "width.c") and len(bundle["prototype"]) == 64
    return {p: sha(HERE / p) for p in paths}


def cases():
    assert len(apps.CASES) == len(set(apps.CASES)) == 18
    for group, codes, initial in (("New", apps.CASES, 829307), ("Prior", route.CODES, 839307)):
        for j, code in enumerate(codes):
            yield group, code, initial + j


def make(group, code, seed):
    if group == "New":
        return apps.make(code, N, seed)
    file = route.HERE / "new" / (code + ".py")
    d = runpy.run_path(str(file))
    fields = [old.projection(file, k) for k in ("primary", "secondary")]
    return d["TITLE"], d["make"](N, seed), d["primary"], d["secondary"], fields


def schedule(index):
    limits = list(LIMITS)
    rng = Random(913771 + index)
    rng.shuffle(limits)
    for k in limits:
        order = list(METHODS)
        rng.shuffle(order)
        yield k, [p[i:] + p[:i] for p in (order, order[::-1]) for i in range(len(p))]


def sort_all(rows, key, limit):
    result = sorted(rows, key=key)
    return tuple(result if limit is None else result[:limit])


def methods(width):
    functions = route.methods(True)
    return dict(Automatic=functions["Automatic"], Columns=functions["Columns"],
                Getters=functions["Getters"], Sort=sort_all, Width=width)


def arguments(rows, left, right, fields, k):
    args = route.arguments(rows, left, right, fields, k)
    return dict(Automatic=args["Automatic"], Columns=args["Columns"],
                Getters=args["Getters"], Sort=args["Simple"], Width=args["Columns"])


def coverage(fns, rows, left, right, fields, k, expected, needed):
    def traced(fn, counts):
        def key(row):
            counts[id(row)] += 1
            return fn(row)
        return key
    all_rows = Counter(map(id, rows))
    for config in (fields, [None, None]):
        a, b = Counter(), Counter()
        calls = arguments(rows, traced(left, a), traced(right, b), config, k)
        for name, fn in fns.items():
            a.clear()
            b.clear()
            result = fn(*calls[name])
            old.answer(result, expected, (name, k, config))
            assert a == (all_rows if config[0] is None else {}), (name, k, config)
            assert b == ({} if config[1] is not None else all_rows if name == "Sort" else needed)


def lock_one(index, group, code, seed, fns):
    title, rows, a, b, fields = make(group, code, seed)
    assert type(rows) is tuple and len(rows) == N and all(type(r) is tuple for r in rows)
    initial = repr(rows)
    assert initial == repr(make(group, code, seed)[1])
    assert len(fields) == 2 and fields != [None, None]
    pairs = [(a(r), b(r)) for r in rows]
    for j, field in enumerate(fields):
        kind = type(pairs[0][j])
        assert kind in (int, bytes, str) and all(type(p[j]) is kind for p in pairs)
        if field is not None:
            assert type(field) is int and field >= 0
            assert all(p[j] is r[field] for r, p in zip(rows, pairs))
    positions = sorted(range(N), key=lambda i: (*pairs[i], i))
    counts = Counter(first for first, second in pairs)
    work = []
    for k, rounds in schedule(index):
        prefix = positions[:k]
        touched = {pairs[i][0] for i in prefix if counts[pairs[i][0]] > 1}
        needed = Counter(id(row) for row, (first, _) in zip(rows, pairs) if first in touched)
        if fns:
            coverage(fns, rows, a, b, fields, k, tuple(rows[i] for i in prefix), needed)
        work.append(dict(limit=k, required=sum(needed.values()), rounds=rounds))
    assert repr(rows) == initial
    order = b64encode(pack(f"<{N}H", *positions)).decode("ascii")
    return dict(group=group, code=code, seed=seed, title=title, fields=fields,
                primary=type(pairs[0][0]).__name__, distinct=len(counts),
                rows=old.digest(initial), keys=old.digest(repr(pairs)), order=order, jobs=work)


def freeze(fns=None):
    records = [lock_one(i, *spec, fns) for i, spec in enumerate(cases())]
    assert Counter(r["primary"] for r in records[:18]) == {"int": 6, "bytes": 6, "str": 6}
    return dict(files=sources(), cases=records)


def locked():
    plan = read("jobs.json")
    assert plan["files"] == sources() and len(plan["cases"]) == len(list(cases()))
    for i, (item, spec) in enumerate(zip(plan["cases"], cases())):
        assert (item["group"], item["code"], item["seed"]) == spec
        assert [(j["limit"], j["rounds"]) for j in item["jobs"]] == list(schedule(i))
    return plan


def trial(folder, settings, fns):
    v = old.version()
    target = f"py{v}.json"
    if (HERE / target).exists():
        raise SystemExit("Use a new output directory")
    plan, seal = locked(), sha(HERE / "jobs.json")
    data, calls = [], 0
    assert gc.isenabled()
    for case, spec in zip(plan["cases"], cases()):
        title, rows, first, second, fields = make(*spec)
        assert title == case["title"] and fields == case["fields"]
        assert old.digest(repr(rows)) == case["rows"]
        full = unpack(f"<{N}H", b64decode(case["order"], validate=True))
        for job in case["jobs"]:
            k = job["limit"]
            expect = tuple(rows[i] for i in full[:k])
            args = arguments(rows, first, second, fields, k)
            matrix = []
            for seq in job["rounds"]:
                row = []
                for name in seq:
                    fn, argv = fns[name], args[name]
                    start = perf_counter_ns()
                    result = fn(*argv)
                    ns = perf_counter_ns() - start
                    old.answer(result, expect, (spec, k, name))
                    assert ns > 0 and gc.isenabled()
                    del result
                    row.append(ns)
                    calls += 1
                matrix.append(row)
            data.append([case["group"], case["code"], k, matrix])
        assert old.digest(repr(rows)) == case["rows"]
    assert calls == PER_BUILD and locked() == plan and sha(HERE / "jobs.json") == seal
    assert binary(folder)[0] == settings
    out = dict(manifest=seal, settings=settings, calls=calls, data=data, nice=os.nice(0))
    save(target, dict(out, digest=old.digest(out)))
    print(target, calls, "verified calls")


def verify(rebuild=False):
    plan, builds = locked(), {}
    if rebuild:
        assert plan == freeze()
    for v in BUILDS:
        raw = read("py" + v + ".json")
        assert raw.pop("digest") == old.digest(raw)
        assert raw["settings"] == read(f"modules{v}.json")
        assert raw["manifest"] == sha(HERE / "jobs.json")
        assert type(raw["nice"]) is int and -20 <= raw["nice"] <= 19
        data, builds[v] = iter(raw["data"]), {}
        count = 0
        for item in plan["cases"]:
            for job in item["jobs"]:
                g, c, k, matrix = next(data)
                assert (g, c, k) == (item["group"], item["code"], job["limit"])
                assert type(k) is type(job["limit"])
                assert type(matrix) is list and len(matrix) == len(job["rounds"]) == 10
                samples = builds[v][g, c, k] = {m: [] for m in METHODS}
                for seq, row in zip(job["rounds"], matrix):
                    assert type(row) is list and len(seq) == len(row) == 5
                    for m, ns in zip(seq, row):
                        assert type(ns) is int and ns > 0
                        samples[m].append(ns)
                        count += 1
        assert type(raw["calls"]) is int and raw["calls"] == count == PER_BUILD
        assert next(data, "empty") == "empty"
    return plan, builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "register", "rehearse", "trial", "verify"))
    parser.add_argument("--bin", type=Path)
    opt = parser.parse_args()
    if opt.action == "freeze":
        save("jobs.json", freeze())
    elif opt.action == "verify":
        verify(True)
        print("Rebuilt all inputs and checked", 2 * PER_BUILD, "observations")
    else:
        if opt.bin is None:
            parser.error("--bin needs the folder containing _width")
        info, width = binary(opt.bin)
        target = f"modules{old.version()}.json"
        if opt.action == "register":
            save(target, info)
        else:
            assert read(target) == info
            if opt.action == "rehearse":
                assert freeze(methods(width)) == locked() and binary(opt.bin)[0] == info
                print("Checked original objects, exact callback counts and installed modules")
            else:
                trial(opt.bin, info, methods(width))


if __name__ == "__main__":
    main()
