"""Freeze the paired applications, validate inputs and measure complete online jobs."""

from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import app_trials as a

HASH_SEED = "280173"
FORMAT = "applications-1"
BINDINGS = {
    "ranking": "speedups/ranking.py",
    "revisions": "speedups/revisions.py",
    "ap": "benchmarks/sets/AP/engine.py",
    "v": "benchmarks/revisions/V/engine.py",
}


def wire(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def seal(body):
    return dict(record=body, sha256=a.digest(wire(body)))


def unseal(data):
    a.need(type(data) is dict and set(data) == {"record", "sha256"} and
           a.digest(wire(data["record"])) == data["sha256"], "record digest")
    return data["record"]


def distinct(pairs):
    result = dict(pairs)
    a.need(len(result) == len(pairs), "duplicate field")
    return result


def read(path):
    raw = Path(path).read_bytes()
    a.need(len(raw) < a.LIMIT, "oversized recording")
    return json.loads(raw, object_pairs_hook=distinct)


def save(path, value):
    raw = wire(value) + b"\n"
    a.need(len(raw) < a.LIMIT, "oversized recording")
    with Path(path).open("xb") as f:
        f.write(raw)


def app_path(held, code):
    a.need(code in a.CODES, "target code")
    return held / code / "workload.py"


def source(path):
    content = path.read_bytes()
    a.need(len(content) < a.LIMIT, "oversized source")
    return content


def manifest(held):
    common = {key: a.digest(source(ROOT / path)) for key, path in BINDINGS.items()}
    for path in ("PLAN.md", "driver.py", "app_trials.py", "tables.py"):
        common[path] = a.digest(source(HERE / path))
    apps = {}
    for code in a.CODES:
        path = app_path(held, code)
        apps[code] = a.digest(source(path)) if path.is_file() else None
    a.need(any(apps.values()), "no workload files")
    return seal(dict(format=FORMAT, seeds=list(a.SEEDS), common=common, apps=apps))


def locked(held):
    freeze = read(HERE / "freeze.json")
    a.need(wire(freeze) == wire(manifest(held)), "freeze or sources changed")
    return freeze


def _module(name, path, expected=None):
    raw = source(path)
    a.need(expected is None or a.digest(raw) == expected, "unexpected source")
    key = "_applications_" + name
    module = ModuleType(key)
    module.__file__ = str(path)
    sys.modules[key] = module
    exec(compile(raw, path.name, "exec", dont_inherit=True), module.__dict__)
    return module


def libraries(freeze=None):
    common = freeze["record"]["common"] if freeze else {}
    mods = SimpleNamespace(**{name: _module(name, ROOT / path, common.get(name))
                              for name, path in BINDINGS.items()})
    for module, names in ((mods.ranking, ("TopK", "_validate_initial", "_validate_updates")),
                          (mods.revisions, ("SnapshotReducer",)), (mods.ap, ("make",)),
                          (mods.v, ("make",))):
        a.need(all(callable(getattr(module, n, None)) for n in names), "library interface")
    return mods


def runtime():
    a.need(os.environ.get("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
           "use PYTHONHASHSEED=280173 without -I or -E")
    a.need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
           and getattr(sys, "_is_gil_enabled", lambda: True)() and gc.isenabled() and __debug__,
           "use regular GIL CPython 3.13 or 3.15 with checks and GC enabled")
    return dict(python=".".join(map(str, sys.version_info[:3])), os=platform.system(),
                machine=platform.machine(), hash_seed=HASH_SEED)


def _failure(stage, method, seed, turn, ex):
    # Exception messages can include local paths and reprs of complete inputs.
    reason = str(ex) if type(ex) is a.Invalid else type(ex).__name__
    if not re.fullmatch(r"[A-Za-z0-9 _-]{1,80}", reason):
        reason = "Exception"
    return dict(status="failed", stage=stage, method=method, seed=seed,
                turn=turn, reason=reason)


def run_slot(mods, held, code, seeds, *, pin=None, tick=None, repeat=False):
    path = app_path(held, code)
    if not path.is_file():
        return {"status": "missing"}
    stage, method, seed, turn = "load", "workload", 0, 0
    family = a.FAMILY[code]
    try:
        app = _module(code, path, pin)
        jobs = {}
        label = None
        for seed in seeds:
            stage, method, turn = "prepare", "workload", 0
            name, payload, expected, job = a.prepare(app, family, seed)
            a.need(label is None or name == label, "label changed")
            a.need(all(s["input"] != job["input"] for s in jobs.values()), "identical inputs")
            label = name
            order = a.orders(code, seed)
            ns = []
            for turn, row in enumerate(order):
                if turn and tick is None and not repeat:
                    break
                cells = []
                for method in row:
                    stage = "copy"
                    arg = a.fresh(family, payload)
                    stage = "call"
                    replies, durations = a.execute(mods, app, family, method, arg,
                                                   tick if turn else None)
                    stage = "answer"
                    a.compare(family, replies, expected)
                    a.need(arg == payload, "input changed")
                    if durations is not None:
                        cells.append(durations)
                    del replies, arg
                if cells:
                    ns.append(cells)
            if tick is not None:
                job.update(order=order, ns=ns)
            jobs[str(seed)] = job
        return dict(status="ok", label=label, jobs=jobs)
    except Exception as ex:
        return _failure(stage, method, seed, turn, ex)
    finally:
        sys.modules.pop("_applications_" + code, None)


def status(code, item):
    if item["status"] == "failed":
        return (f"{code} FAILED {item['stage']} {item['method']} seed {item['seed']} "
                f"pass {item['turn']} {item['reason']}")
    return f"{code} {item['status']}"


def collect(held, freeze, environment, tick, *, verbose=False):
    mods = libraries(freeze)
    entries = {}
    for code in a.CODES:
        pin = freeze["record"]["apps"][code]
        item = run_slot(mods, held, code, a.SEEDS, pin=pin, tick=tick)
        entries[code] = item
        if verbose:
            print(status(code, item), file=sys.stderr, flush=True)
    return seal(dict(format=FORMAT, runtime=environment, freeze=freeze["sha256"],
                     entries=entries))


def _hash(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def _check_job(code, seed, job):
    names = {"input", "output", "requests", "order", "ns"}
    size = job["requests"]
    a.need(_integer(size, 4, 64) and _hash(job["input"]) and _hash(job["output"]),
           "identity or request count")
    if a.FAMILY[code] == "RANK":
        names.update(("n", "k", "updates"))
        n, k = job["n"], job["k"]
        a.need(_integer(n, 256, 8192) and _integer(k, 1, n) and
               _integer(job["updates"], 0, min(n * size, 60000)) and
               n * size <= 240000 and k * size <= 80000, "rank job")
    else:
        names.update(("total_bytes", "max_bytes"))
        n, m = job["total_bytes"], job["max_bytes"]
        a.need(_integer(n, 80000, 1600000) and _integer(m, 1, min(n, 131072))
               and n <= size * m, "snapshot job")
    a.need(set(job) == names and job["order"] == a.orders(code, seed), "fields or schedule")
    times = job["ns"]
    a.need(type(times) is list and len(times) == a.ROUNDS and
           all(type(row) is list and len(row) == 5 and
               all(type(cell) is list and len(cell) == 2 and
                   _integer(cell[0], 1, 2**63 - 1) and _integer(cell[1], 1, cell[0])
                   for cell in row) for row in times), "clock data")


def _check_slot(code, item, submitted):
    status_ = item["status"]
    if not submitted:
        a.need(item == {"status": "missing"}, "missing slot")
    elif status_ == "failed":
        a.need(set(item) == {"status", "seed", "stage", "method", "turn", "reason"}
               and item["stage"] in ("load", "prepare", "copy", "call", "answer")
               and item["method"] in ("workload", *a.METHODS[a.FAMILY[code]])
               and type(item["seed"]) is int and item["seed"] in (0, *a.SEEDS)
               and _integer(item["turn"], 0, a.ROUNDS) and type(item["reason"]) is str
               and re.fullmatch(r"[A-Za-z0-9 _-]{1,80}", item["reason"]), "diagnostic")
    else:
        a.need(status_ == "ok" and set(item) == {"status", "label", "jobs"} and
               a.label(item["label"]) and set(item["jobs"]) == set(map(str, a.SEEDS)),
               "slot fields")
        for seed in a.SEEDS:
            _check_job(code, seed, item["jobs"][str(seed)])
        a.need(len({job["input"] for job in item["jobs"].values()}) == 2,
               "same input twice")


def logical(item):
    if item["status"] != "ok":
        return item
    jobs = {s: {k: v for k, v in job.items() if k not in ("order", "ns")}
            for s, job in item["jobs"].items()}
    return dict(status="ok", label=item["label"], jobs=jobs)


def verify(data, freeze, *, replay=None):
    body = unseal(data)
    a.need(set(body) == {"format", "runtime", "freeze", "entries"} and
           body["format"] == FORMAT and body["freeze"] == freeze["sha256"]
           and set(body["entries"]) == set(a.CODES), "record header")
    env = body["runtime"]
    a.need(set(env) == {"python", "os", "machine", "hash_seed"} and
           all(type(v) is str and re.fullmatch(r"[A-Za-z0-9._-]+", v) for v in env.values())
           and env["hash_seed"] == HASH_SEED and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]),
           "runtime metadata")
    mods = libraries(freeze) if replay is not None else None
    for code in a.CODES:
        item = body["entries"][code]
        pin = freeze["record"]["apps"][code]
        _check_slot(code, item, pin is not None)
        if replay is not None and pin:
            actual = run_slot(mods, replay, code, a.SEEDS, pin=pin, repeat=item["status"] != "ok")
            a.need(wire(actual) == wire(logical(item)), "replay differs " + code)
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", nargs="?", const="all", choices=("all", *a.CODES), metavar="CODE")
    mode.add_argument("--measure", action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--" + name, type=Path, nargs="+", metavar="FILE")
    mode.add_argument("--report", type=Path, nargs=2, metavar=("PY313", "PY315"))
    parser.add_argument("--held-directory", type=Path, default=HERE, metavar="PATH")
    parser.add_argument("--out", type=Path, metavar="NEW")
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out):
        parser.error("enable checks and use --measure with --out NEW")
    held = args.held_directory.resolve()
    if args.freeze:
        data = manifest(held)
        libraries(data)
        save(HERE / "freeze.json", data)
        print(sum(bool(v) for v in data["record"]["apps"].values()), "of 99 submitted", data["sha256"])
    elif args.check:
        mods = libraries()
        counts = {"ok": 0, "missing": 0, "failed": 0}
        for code in a.CODES if args.check == "all" else [args.check]:
            item = run_slot(mods, held, code, a.VISIBLE)
            counts[item["status"]] += 1
            print(status(code, item))
        print(counts)
        if counts["failed"] or not counts["ok"]:
            raise SystemExit(1)
    elif args.measure:
        if args.out.exists():
            parser.error("output already exists")
        freeze = locked(held)
        data = collect(held, freeze, runtime(), perf_counter_ns, verbose=True)
        verify(data, locked(held))
        save(args.out, data)
        print("Saved", data["sha256"])
    else:
        freeze = locked(held)
        if args.report:
            import tables
            records = [verify(read(path), freeze) for path in args.report]
            print(tables.render(*records), end="")
            return
        for path in args.replay or args.verify:
            body = verify(read(path), freeze, replay=held if args.replay else None)
            print(path.name, "checked", sum(x["status"] == "ok"
                                           for x in body["entries"].values()), "complete slots")


if __name__ == "__main__":
    main()
