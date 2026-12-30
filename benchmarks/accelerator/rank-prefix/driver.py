"""Freeze, time and verify the independent partial-ranking study."""
from base64 import b64encode, b64decode
from collections import Counter
from pathlib import Path
from random import Random
from struct import pack, unpack
from time import perf_counter_ns
from types import SimpleNamespace
import argparse
import gc
import importlib.util
import json
import os
import runpy
import sys
import sysconfig

if not __debug__:
    raise RuntimeError("Enable assertions")
HERE = Path(__file__).resolve().parent
base = SimpleNamespace(**runpy.run_path(str(HERE / "../rank-width/driver.py")))
apps = SimpleNamespace(**runpy.run_path(str(HERE / "holdout.py")))
old, sha = base.old, base.sha
BUILDS = base.BUILDS
SIZES = (1024, 4096, 8192)
CONTROLS = base.METHODS
METHODS = (*CONTROLS, "Fanout")
LABELS = ("16", "65", "1/8", "1/4", "1/2", "3/4", "All")
PER_BUILD = 24 * len(SIZES) * len(LABELS) * 2 * len(METHODS)**2


def read(name):
    return json.loads((HERE / name).read_bytes())


def save(name, data):
    with (HERE / name).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")


def binary(folder):
    previous, width = base.binary(folder)
    file = folder.resolve() / ("_fanout" + sysconfig.get_config_var("EXT_SUFFIX"))
    assert file.is_file() and not file.is_symlink()
    spec = importlib.util.spec_from_file_location("_fanout", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    settings = dict(earlier=previous, prototype=sha(file), source=sha(HERE / "fanout.c"))
    return settings, dict(base.methods(width), Fanout=module.rank)


def sources():
    names = ["PLAN.md", "driver.py", "tables.py", "build.py", "fanout.c", "holdout.py",
             "edges.py", "stress.py", "../rank-width/driver.py", "../rank-width/width.c",
             "../rank-width/jobs.json", "../rank-route/driver.py", "../frontier/driver.py",
             "../ties/controls.py"]
    for v in BUILDS:
        names.extend([f"modules{v}.json", f"../rank-width/modules{v}.json"])
        settings = read(f"modules{v}.json")
        assert settings["source"] == sha(HERE / "fanout.c")
        assert settings["earlier"]["wheel"] == base.read(f"modules{v}.json")["wheel"]
        assert settings["earlier"]["source"] == sha(base.HERE / "width.c")
        assert all(len(img["prototype"]) == 64 for img in (settings, settings["earlier"]))
    return {name: sha(HERE / name) for name in names}


def cases():
    assert len(apps.CASES) == len(set(apps.CASES)) == 24
    for index, code in enumerate(apps.CASES):
        for i, n in enumerate(SIZES):
            yield n, code, 990601 + 3 * index + i


def limits(n):
    return (16, 65, n // 8, n // 4, n // 2, 3 * n // 4, None)


def schedule(index, n):
    ks = list(limits(n))
    assert len(ks) == len(set(ks)) == len(LABELS)
    rng = Random(276111 + index)
    rng.shuffle(ks)
    for k in ks:
        order = list(METHODS)
        rng.shuffle(order)
        yield k, [p[i:] + p[:i] for p in (order, order[::-1]) for i in range(len(p))]


def arguments(*args):
    calls = base.arguments(*args)
    return dict(calls, Fanout=calls["Columns"])


def coverage(fns, rows, a, b, fields, k, expected, needed):
    base.coverage({m: fns[m] for m in CONTROLS}, rows, a, b, fields, k, expected, needed)
    # Give the candidate both source configurations and callback counters.
    base.coverage({"Width": fns["Fanout"]}, rows, a, b, fields, k, expected, needed)


def make(n, code, seed):
    return apps.make(code, n, seed)


def lock_one(index, group, code, seed, fns):
    n = group
    title, rows, a, b, fields = make(group, code, seed)
    assert type(rows) is tuple and len(rows) == n and all(type(r) is tuple for r in rows)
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
    positions = sorted(range(n), key=lambda i: (*pairs[i], i))
    counts = Counter(first for first, second in pairs)
    work = []
    for k, rounds in schedule(index, n):
        prefix = positions[:k]
        touched = {pairs[i][0] for i in prefix if counts[pairs[i][0]] > 1}
        needed = Counter(id(row) for row, (first, _) in zip(rows, pairs) if first in touched)
        if fns:
            coverage(fns, rows, a, b, fields, k, tuple(rows[i] for i in prefix), needed)
        work.append(dict(limit=k, required=sum(needed.values()), rounds=rounds))
    assert repr(rows) == initial
    order = b64encode(pack(f"<{n}H", *positions)).decode("ascii")
    return dict(group=group, code=code, seed=seed, title=title, fields=fields,
                primary=type(pairs[0][0]).__name__, distinct=len(counts),
                rows=old.digest(initial), keys=old.digest(repr(pairs)), order=order, jobs=work)


def freeze(fns=None):
    records = [lock_one(i, *spec, fns) for i, spec in enumerate(cases())]
    assert Counter(r["primary"] for r in records) == {"int": 24, "bytes": 24, "str": 24}
    return dict(files=sources(), cases=records)


def locked():
    plan = read("jobs.json")
    assert plan["files"] == sources() and len(plan["cases"]) == len(list(cases()))
    for i, (item, spec) in enumerate(zip(plan["cases"], cases())):
        assert (item["group"], item["code"], item["seed"]) == spec
        assert [(j["limit"], j["rounds"]) for j in item["jobs"]] == list(schedule(i, spec[0]))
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
        n = case["group"]
        full = unpack(f"<{n}H", b64decode(case["order"], validate=True))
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
                assert type(matrix) is list and len(matrix) == len(job["rounds"]) == 2 * len(METHODS)
                samples = builds[v][g, c, k] = {m: [] for m in METHODS}
                for seq, row in zip(job["rounds"], matrix):
                    assert type(row) is list and len(seq) == len(row) == len(METHODS)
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
        info, functions = binary(opt.bin)
        target = f"modules{old.version()}.json"
        if opt.action == "register":
            save(target, info)
        else:
            assert read(target) == info
            if opt.action == "rehearse":
                assert freeze(functions) == locked() and binary(opt.bin)[0] == info
                print("Checked original objects, exact callback counts and installed modules")
            else:
                trial(opt.bin, info, functions)


if __name__ == "__main__":
    main()
