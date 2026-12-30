"""Register installed engines and reproduce the automatic ranking comparison."""
import argparse
from base64 import b64decode, b64encode
from collections import Counter
import gc
from hashlib import sha256
from heapq import nsmallest
import json
from operator import itemgetter
import os
from pathlib import Path
import platform
from random import Random
import runpy
from struct import pack, unpack
import sys
import sysconfig
from time import perf_counter_ns
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Enable assertions")

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[2] / "speedups"
old = SimpleNamespace(**runpy.run_path(str(HERE / "../frontier/driver.py")))
VERSIONS = ("313", "315")
FUSED = {"313": "f451483ea7bc74fb4f5ad96e367805a5ef9d8f208ec658af41e4dda0bbc11a6a",
         "315": "2a1553d82e85b9728c6573f0d0466d7111e7070d45f055001295fe2b903d2b3a"}
CONTROLS = ("Columns", "Getters", "Chains", "Simple", "Buckets", "Pairs")
METHODS = ("Automatic", *CONTROLS)
GROUPS = ("Natural", "First 16", "Full")
CODES = [(chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26) for i in range(99)]
N = 4096
CALLS = len(GROUPS) * len(CODES) * 14 * len(METHODS)
LOCK = "jobs.json"


def read(name):
    return json.loads((HERE / name).read_bytes())


def save(name, obj):
    with (HERE / name).open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")


def sha(path):
    return sha256((HERE / path).read_bytes()).hexdigest()


def sources(folder):
    return {p.name: sha(p) for p in sorted(folder.iterdir()) if p.suffix in (".py", ".c")}


def registration(v, info):
    previous = read(f"../frontier/modules{v}.json")
    assert info["python"] == previous["python"] and info["release"] == "0.23.0"
    assert info["system"] == "Darwin" and info["cpu"] == "arm64"
    assert info["sources"] == sources(PACKAGE)
    assert info["sources"]["frontier.c"] == previous["source"] == sha("../frontier/engine/frontier.c")
    assert info["modules"]["_rankbuckets"] == previous["modules"]["Chains"]
    assert info["modules"]["_fused"] == FUSED[v]
    assert info["modules"]["_frontier"] != previous["modules"]["Frontier"]


def installed():
    from importlib.metadata import distribution
    from speedups import _fused, _rankbuckets, _frontier, accelerator, columns, first, order
    import speedups

    v = old.version()
    dist = distribution("speedups-lab")
    root = Path(dist.locate_file("speedups")).resolve()
    assert root == Path(sysconfig.get_path("platlib")).resolve() / "speedups"
    assert root != PACKAGE and root.is_relative_to(Path(sys.prefix).resolve())
    for mod in (speedups, accelerator, columns, first, order):
        name = "__init__" if mod is speedups else mod.__name__.split(".")[-1]
        assert Path(mod.__file__).resolve() == root / (name + ".py")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    images = {}
    for mod in (_fused, _rankbuckets, _frontier):
        name = mod.__name__.split(".")[-1]
        path = root / (name + suffix)
        assert path.is_file() and not path.is_symlink() and Path(mod.__file__).resolve() == path
        images[name] = sha(path)
    info = dict(python=platform.python_version(), release=dist.version, system=platform.system(),
                cpu=platform.machine(), interpreter=sha(sys.executable), sources=sources(root),
                modules=images)
    registration(v, info)
    return info


def files():
    names = ["PLAN.md", "driver.py", "tables.py", "../ties/controls.py",
             "../frontier/driver.py", "../frontier/engine/frontier.c"]
    for v in VERSIONS:
        registration(v, read(f"modules{v}.json"))
        names.extend([f"modules{v}.json", f"../frontier/modules{v}.json"])
    return {path: sha(path) for path in names + [f"new/{c}.py" for c in CODES]}


def tasks():
    for g, panel in enumerate(GROUPS):
        for j, code in enumerate(CODES):
            yield dict(panel=panel, code=code, seed=618021 + 100*g + j, source=f"new/{code}.py")


def schedule(index):
    names = list(METHODS)
    Random(417030 + index).shuffle(names)
    return [s[i:] + s[:i] for s in (names, names[::-1]) for i in range(7)]


def load(task):
    app = runpy.run_path(str(HERE / task["source"]))
    rows = app["make"](N, task["seed"])
    assert type(rows) is tuple and len(rows) == N and all(type(r) is tuple for r in rows)
    k = app["limit"](N) if task["panel"] == GROUPS[0] else (16 if task["panel"] == GROUPS[1] else None)
    assert k is None or type(k) is int and 0 < k <= N
    return app, rows, k


def simple(rows, key, limit):
    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=key))
    return tuple(nsmallest(limit, rows, key=key))


def methods(live):
    pure = old.pure()
    fns = {"Pairs": pure["Pairs"], "Buckets": pure["Buckets"], "Simple": simple}
    if live:
        from speedups.accelerator import Accelerator
        from speedups.columns import rank_columns_bundled
        from speedups.order import rank_bundled
        fns.update(Automatic=Accelerator.from_bundled().rank_columns, Columns=rank_columns_bundled,
                   Getters=rank_bundled, Chains=rank_bundled)
    return fns


def arguments(rows, left, right, fields, k):
    a, b = (fn if i is None else i for i, fn in zip(fields, (left, right)))
    first, second = old.getter(a), old.getter(b)
    if None not in fields:
        key = itemgetter(a, b)
    else:
        def key(row):
            return first(row), second(row)
    raw = (rows, left, right, k)
    columns = (rows, a, b, k)
    return dict(Automatic=columns, Columns=columns, Getters=(rows, first, second, k),
                Chains=raw, Simple=(rows, key, k), Buckets=raw, Pairs=raw)


def path_for(k):
    return "Getters" if N >= 256 and (k is None or k > N // 4) else "Columns"


def routed(fn, args, k):
    """Observe the first native rank call in the untimed rehearsal only."""
    from speedups import _frontier, _rankbuckets
    seen = []

    def observe(frame, event, arg):
        if event == "c_call" and (arg is _frontier.rank or arg is _rankbuckets.rank):
            seen.append("Columns" if arg is _frontier.rank else "Getters")
            sys.setprofile(None)

    assert sys.getprofile() is None
    try:
        sys.setprofile(observe)
        result = fn(*args)
    finally:
        sys.setprofile(None)
    assert seen == [path_for(k)], (k, seen)
    return result


def exercise(fns, rows, left, right, fields, k, expected, needed, where):
    def tracked(fn, counts):
        def call(row):
            counts[id(row)] += 1
            return fn(row)
        return call

    budget = Counter(map(id, rows))
    for declaration in (fields, [None, None]):
        a, b = Counter(), Counter()
        args = arguments(rows, tracked(left, a), tracked(right, b), declaration, k)
        for name, fn in fns.items():
            a.clear()
            b.clear()
            got = routed(fn, args[name], k) if name == "Automatic" else fn(*args[name])
            old.answer(got, expected, (where, name))
            uses_fields = name in ("Automatic", "Columns", "Getters", "Simple")
            second = budget if name in ("Pairs", "Simple") else needed
            assert a == ({} if uses_fields and declaration[0] is not None else budget), (where, name)
            assert b == ({} if uses_fields and declaration[1] is not None else second), (where, name)


def qualify(index, task, fns):
    app, rows, k = load(task)
    before = repr(rows)
    assert before == repr(app["make"](N, task["seed"])), task
    left, right = app["primary"], app["secondary"]
    fields = [old.projection(HERE / task["source"], key) for key in ("primary", "secondary")]
    assert fields != [None, None], task
    pairs = [(left(row), right(row)) for row in rows]
    for i, index_field in enumerate(fields):
        tp = type(pairs[0][i])
        assert tp in (int, str, bytes) and all(type(p[i]) is tp for p in pairs)
        if index_field is not None:
            assert all(r[index_field] is p[i] for r, p in zip(rows, pairs))
    positions = sorted(range(N), key=lambda j: (pairs[j][0], pairs[j][1], j))[:k]
    expected = tuple(rows[i] for i in positions)
    freq = Counter(a for a, _ in pairs)
    tied = {pairs[i][0] for i in positions if freq[pairs[i][0]] > 1}
    needed = Counter(id(row) for row, (a, _) in zip(rows, pairs) if a in tied)
    exercise(fns, rows, left, right, fields, k, expected, needed, task)
    assert repr(rows) == before
    data = b64encode(pack(f"<{len(positions)}H", *positions)).decode("ascii")
    return dict(**task, title=app["TITLE"], fields=fields, limit=k, order=data,
                rows=old.digest(before), keys=old.digest(repr(pairs)), required=sum(needed.values()),
                route=path_for(k), rounds=schedule(index))

def freeze(live=False):
    fns = methods(live)
    return dict(files=files(), jobs=[qualify(i, task, fns) for i, task in enumerate(tasks())])


def locked():
    plan = read(LOCK)
    assert plan["files"] == files()
    work = list(tasks())
    assert len(plan["jobs"]) == len(work)
    for i, (job, task) in enumerate(zip(plan["jobs"], work)):
        assert all(job[k] == val for k, val in task.items())
        assert job["rounds"] == schedule(i) and job["route"] == path_for(job["limit"])
    return plan


def trial(info):
    target = f"py{old.version()}.json"
    if (HERE / target).exists():
        raise SystemExit("Output already exists")
    plan, seal = locked(), sha(LOCK)
    fns, calls, data = methods(True), 0, []
    for job in plan["jobs"]:
        app, rows, k = load(job)
        assert k == job["limit"] and old.digest(repr(rows)) == job["rows"]
        positions = unpack(f"<{k or N}H", b64decode(job["order"], validate=True))
        expected = tuple(rows[i] for i in positions)
        args = arguments(rows, app["primary"], app["secondary"], job["fields"], k)
        matrix = []
        assert gc.isenabled()
        for sequence in job["rounds"]:
            times = []
            for name in sequence:
                fn, argv = fns[name], args[name]
                start = perf_counter_ns()
                result = fn(*argv)
                elapsed = perf_counter_ns() - start
                old.answer(result, expected, (job["panel"], job["code"], name))
                del result
                assert elapsed > 0 and gc.isenabled()
                times.append(elapsed)
                calls += 1
            matrix.append(times)
        assert old.digest(repr(rows)) == job["rows"]
        data.append([job["panel"], job["code"], matrix])
    assert calls == CALLS and sha(LOCK) == seal and locked() == plan and installed() == info
    record = dict(manifest=seal, environment=info, calls=calls, data=data, nice=os.nice(0))
    save(target, dict(record, digest=old.digest(record)))
    print("Verified and recorded", calls, "calls in", target)


def verify(rebuild=False):
    plan = locked()
    if rebuild:
        assert freeze() == plan
    builds = {}
    for v in VERSIONS:
        raw = read(f"py{v}.json")
        assert raw.pop("digest") == old.digest(raw)
        assert raw["manifest"] == sha(LOCK) and raw["environment"] == read(f"modules{v}.json")
        assert len(raw["data"]) == len(plan["jobs"])
        assert type(raw["nice"]) is int and -20 <= raw["nice"] <= 19
        calls, builds[v] = 0, {}
        for job, (panel, code, matrix) in zip(plan["jobs"], raw["data"]):
            assert panel == job["panel"] and code == job["code"]
            assert len(matrix) == len(job["rounds"]) == 14
            times = builds[v][panel, code] = {m: [] for m in METHODS}
            for sequence, row in zip(job["rounds"], matrix):
                assert type(row) is list and len(row) == len(sequence) == 7
                for method, ns in zip(sequence, row):
                    assert type(ns) is int and ns > 0
                    times[method].append(ns)
                    calls += 1
        assert type(raw["calls"]) is int and calls == raw["calls"] == CALLS
    return plan, builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "freeze", "rehearse", "trial", "verify"))
    action = parser.parse_args().action
    if action == "freeze":
        save(LOCK, freeze())
        print("Locked 297 jobs", sha(LOCK))
    elif action == "verify":
        verify(rebuild=True)
        print("Rebuilt all 297 jobs and checked", CALLS * 2, "scheduled observations")
    else:
        info, filename = installed(), f"modules{old.version()}.json"
        if action == "register":
            save(filename, info)
            print("Registered", filename)
        else:
            assert info == read(filename)
            if action == "rehearse":
                assert freeze(live=True) == locked() and installed() == info
                print("Verified routes, work counts and every result on all panels")
            else:
                trial(info)


if __name__ == "__main__":
    main()
