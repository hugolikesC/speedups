"""Reproduce the comparison of projected columns, callbacks and routing by size."""

import argparse
import ast
from collections import Counter
import gc
from hashlib import sha256
import heapq
import json
from operator import itemgetter
import os
from pathlib import Path
import platform
from random import Random
import runpy
import sys
import sysconfig
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
CONTROLS = ("Pairs", "Heap", "Buckets", "Chains", "Radix", "BySize", "Getters", "Simple")
METHODS = CONTROLS + ("Frontier", "Columns")
MODULES = {"Chains": "_rankbuckets", "Radix": "_rankruns", "Frontier": "_frontier"}
VERSIONS = ("313", "315")
PANEL = "jobs.json"


def digest(data):
    return sha256(json.dumps(data, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def checksum(file):
    return sha256((HERE / file).read_bytes()).hexdigest()


def read(file):
    return json.loads((HERE / file).read_bytes())


def save(file, obj):
    with (HERE / file).open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")


def version():
    v = "%d%d" % sys.version_info[:2]
    if v not in VERSIONS or sys.implementation.name != "cpython":
        raise SystemExit("A matching measurement build is required")
    return v


def modules(folder):
    v = version()
    old = read(f"../native-ties/modules{v}.json")
    assert old["python"] == platform.python_version()
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    folder = folder.resolve()
    functions, hashes = {}, {}
    sys.path.insert(0, str(folder))
    try:
        for key, name in MODULES.items():
            assert name not in sys.modules
            path = folder / (name + suffix)
            assert path.is_file() and not path.is_symlink()
            hashes[key] = checksum(path)
            if key in ("Chains", "Radix"):
                assert hashes[key] == old["modules"][key]
            module = __import__(name)
            assert Path(module.__file__).resolve() == path
            functions[key] = module.rank
    finally:
        del sys.path[0]
    return functions, dict(python=old["python"], system=platform.system(), cpu=platform.machine(),
                           modules=hashes, source=checksum("engine/frontier.c"))


def jobs():
    for i in range(15):
        code = "D" + chr(65 + i)
        for n in (64, 4096):
            yield dict(code=code, n=n, seed=821090 + i, fresh=True, source=f"new/{code}.py")
    for i in range(99):
        code = (chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26)
        g, h = divmod(i, 11)
        group = "development" if (h-4*g) % 11 in (0, 4, 8) else "confirmation"
        yield dict(code=code, n=4096, seed=961007 + i, fresh=False,
                   source=f"../ties/cases/{group}/{code}.py",
                   entry=f"../tie-specialists/entries/{code}.py")


def files():
    names = ["PLAN.md", "driver.py", "tables.py", "engine/frontier.c", "engine/build.py",
             "engine/check.py", "../ties/controls.py", "../native-ties/buckets/rankbuckets.c",
             "../native-ties/runs/rankruns.c"]
    for v in VERSIONS:
        names.extend([f"modules{v}.json", f"../native-ties/modules{v}.json"])
    for job in jobs():
        names.append(job["source"])
        if not job["fresh"]:
            names.append(job["entry"])
    return {path: checksum(path) for path in sorted(set(names))}


def schedule(index, fresh):
    names = list(METHODS) if fresh else [*METHODS, "Specialist"]
    Random(63149 + index).shuffle(names)
    return [seq[i:] + seq[:i] for seq in (names, names[::-1]) for i in range(len(seq))]


def projection(file, name):
    """A declaration for this experiment only. Never inspect a user's callable."""
    tree = ast.parse((HERE / file).read_text(encoding="utf-8"))
    funcs = [s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == name]
    if len(funcs) != 1:
        return None
    func = funcs[0]
    if func.decorator_list or len(func.args.args) != 1 or len(func.body) != 1:
        return None
    stmt = func.body[0]
    if not isinstance(stmt, ast.Return) or not isinstance(stmt.value, ast.Subscript):
        return None
    base, index = stmt.value.value, stmt.value.slice
    if (isinstance(base, ast.Name) and base.id == func.args.args[0].arg and
            isinstance(index, ast.Constant) and type(index.value) is int and index.value >= 0):
        return index.value
    return None


def pure():
    original = runpy.run_path(str(HERE / "../ties/controls.py"))
    return {m: original[m.lower()] for m in CONTROLS[:3]}


def getter(key):
    return itemgetter(key) if type(key) is int else key


def simple(rows, first, second, k):
    if type(first) is int and type(second) is int:
        keys = itemgetter(first, second)
    else:
        left, right = getter(first), getter(second)
        def keys(row):
            return left(row), right(row)
    if k is None or k >= len(rows):
        return tuple(sorted(rows, key=keys))
    return tuple(heapq.nsmallest(k, rows, key=keys))


def routes(native):
    methods = pure()
    methods["Simple"] = simple
    if native:
        chains, radix = native["Chains"], native["Radix"]

        def getters(rows, first, second, k):
            return chains(rows, getter(first), getter(second), k)

        def by_size(rows, first, second, k):
            return (radix if len(rows) == 64 else chains)(rows, first, second, k)

        methods.update(native, Columns=native["Frontier"], BySize=by_size, Getters=getters)
    return methods


def local(job, methods):
    functions = dict(methods)
    if not job["fresh"]:
        functions["Specialist"] = runpy.run_path(str(HERE / job["entry"]))["rank"]
    app = runpy.run_path(str(HERE / job["source"]))
    rows = app["make"](job["n"], job["seed"])
    if type(rows) is not tuple or len(rows) != job["n"] or not all(type(r) is tuple for r in rows):
        raise AssertionError(job["code"])
    return app, rows, functions


def arguments(name, rows, first, second, k, fields):
    if name in ("Columns", "Getters", "Simple"):
        first = fields[0] if fields[0] is not None else first
        second = fields[1] if fields[1] is not None else second
    return rows, first, second, k


def answer(got, expected, where):
    if type(got) is not tuple or len(got) != len(expected) or any(
            a is not b for a, b in zip(got, expected)):
        raise AssertionError(where)


def qualify(job, index, methods):
    app, rows, fns = local(job, methods)
    where = job["code"], job["n"]
    k = app["limit"](len(rows)) if job["fresh"] else 16
    assert k is None or type(k) is int and 0 < k <= len(rows)
    fields = [projection(job["source"], name) for name in ("primary", "secondary")]
    if job["fresh"]:
        assert fields != [None, None], where
    before = repr(rows)
    assert before == repr(app["make"](job["n"], job["seed"])), where
    left, right = app["primary"], app["secondary"]
    keys = [(left(r), right(r)) for r in rows]
    for i, col in enumerate(fields):
        tp = type(keys[0][i])
        assert tp in (int, str, bytes) and all(type(pair[i]) is tp for pair in keys)
        if col is not None:
            assert all(r[col] == pair[i] and type(r[col]) is tp for r, pair in zip(rows, keys))
    positions = sorted(range(len(rows)), key=lambda i: (keys[i][0], keys[i][1], i))[:k]
    expected = tuple(rows[i] for i in positions)
    freq = Counter(a for a, _ in keys)
    tied = {keys[i][0] for i in positions if freq[keys[i][0]] > 1}
    needed = Counter(id(row) for row, (a, _) in zip(rows, keys) if a in tied)
    budget = Counter(map(id, rows))

    def track(fn, log):
        def call(row):
            log[id(row)] += 1
            return fn(row)
        return call

    for name, fn in fns.items():
        a, b = Counter(), Counter()
        args = arguments(name, rows, track(left, a), track(right, b), k, fields)
        answer(fn(*args), expected, (where, name))
        assert a <= budget and b <= budget, (where, name)
        if name in ("Frontier", "Radix", "BySize", "Buckets", "Chains", "Columns", "Getters"):
            assert a == (Counter() if type(args[1]) is int else budget), (where, name, "first")
            assert b == (Counter() if type(args[2]) is int else needed), (where, name, "second")
    assert repr(rows) == before
    return dict(**job, fields=fields, limit=k, title=app["TITLE"], rows=digest(before),
                keys=digest(repr(keys)), required=sum(needed.values()), order=positions,
                rounds=schedule(index, job["fresh"]))


def freeze(native):
    methods = routes(native)
    return dict(files=files(), jobs=[qualify(job, i, methods) for i, job in enumerate(jobs())])


def locked():
    plan = read(PANEL)
    assert plan["files"] == files()
    inputs = list(jobs())
    assert len(plan["jobs"]) == len(inputs)
    for i, (job, source) in enumerate(zip(plan["jobs"], inputs)):
        assert all(job[k] == v for k, v in source.items())
        assert job["rounds"] == schedule(i, job["fresh"])
    return plan


def trial(native, info):
    target = f"py{version()}.json"
    if (HERE / target).exists():
        raise SystemExit("Output exists")
    plan, seal = locked(), checksum(PANEL)
    methods = routes(native)
    data = []
    calls = 0
    for job in plan["jobs"]:
        app, rows, fns = local(job, methods)
        assert digest(repr(rows)) == job["rows"]
        expected = tuple(rows[i] for i in job["order"])
        args = {m: arguments(m, rows, app["primary"], app["secondary"], job["limit"],
                             job["fields"]) for m in fns}
        matrix = []
        assert gc.isenabled()
        for order in job["rounds"]:
            durations = []
            for method in order:
                fn, argv = fns[method], args[method]
                start = perf_counter_ns()
                got = fn(*argv)
                ns = perf_counter_ns() - start
                answer(got, expected, (job["code"], job["n"], method))
                del got
                assert ns > 0 and gc.isenabled()
                calls += 1
                durations.append(ns)
            matrix.append(durations)
        assert digest(repr(rows)) == job["rows"]
        data.append([job["code"], job["n"], matrix])
    assert checksum(PANEL) == seal and locked() == plan
    record = dict(manifest=seal, environment=info, calls=calls, data=data,
                  nice=os.nice(0) if hasattr(os, "nice") else None)
    save(target, dict(record, digest=digest(record)))
    print("Verified and recorded", calls, "rank calls in", target)


def verify(rebuild=False):
    plan = locked()
    if rebuild:
        assert freeze({}) == plan
    builds = {}
    for v in VERSIONS:
        result = read(f"py{v}.json")
        assert result.pop("digest") == digest(result)
        assert result["manifest"] == checksum(PANEL)
        assert result["environment"] == read(f"modules{v}.json")
        assert len(result["data"]) == len(plan["jobs"])
        calls = 0
        tables = []
        for job, (code, n, matrix) in zip(plan["jobs"], result["data"]):
            assert (job["code"], job["n"]) == (code, n)
            assert len(matrix) == len(job["rounds"])
            times = {m: [] for m in job["rounds"][0]}
            for order, observed in zip(job["rounds"], matrix):
                assert len(order) == len(observed)
                for method, ns in zip(order, observed):
                    assert type(ns) is int and ns > 0
                    times[method].append(ns)
                    calls += 1
            tables.append(times)
        assert calls == result["calls"] == 30*10*20 + 99*11*22
        builds[v] = tables
    return plan, builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "freeze", "rehearse", "trial", "verify"))
    parser.add_argument("--bin", type=Path)
    args = parser.parse_args()
    if args.action in ("register", "rehearse", "trial"):
        if not args.bin:
            parser.error("this command needs --bin with all three compiled methods")
        native, env = modules(args.bin)
        path = f"modules{version()}.json"
        if args.action == "register":
            save(path, env)
            print("Registered", path)
        else:
            assert env == read(path)
            if args.action == "trial":
                trial(native, env)
            else:
                assert freeze(native) == locked()
                print("Verified identities, both key interfaces and callback counts")
    elif args.action == "freeze":
        save(PANEL, freeze({}))
        print("Locked all 129 jobs", checksum(PANEL))
    else:
        verify(rebuild=True)
        print("Verified all 59,916 timings on 15 new and 99 familiar applications")


if not __debug__:
    raise SystemExit("Enable assertions")

if __name__ == "__main__":
    main()
