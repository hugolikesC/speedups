"""Checked TopK with two matched native alternatives and five Python controls."""
import argparse
from contextlib import contextmanager
import gc
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
import app_trials as a
sys.path.pop(0)

FORMAT = "native-topk-1"
HASH_SEED = "280173"
CODES = {"known": tuple(c for c in a.CODES if a.FAMILY[c] == "RANK"), "fresh": a.CODES}
SEEDS = {"known": (5291741, 8762309), "fresh": (6491387, 3246503)}
NATIVE = {"Rebuild": "rebuild", "Order": "order", "Front": "front"}
METHODS = (*a.METHODS["RANK"], *NATIVE)
ROUNDS = 8
SOURCES = ("driver.py", "check.py", "tables.py", "PLAN.md", "../app_trials.py")
LIBRARIES = {"ranking": "speedups/ranking.py", "fasttop": "speedups/fasttop.py",
             "helper": "speedups/_native_build.py", "c": "speedups/top.c",
             "ap": "benchmarks/sets/AP/engine.py"}


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def seal(value):
    return dict(record=value, sha256=a.digest(wire(value)))


def unseal(data):
    a.need(type(data) is dict and set(data) == {"record", "sha256"}
           and a.digest(wire(data["record"])) == data["sha256"], "checksum")
    return data["record"]


def save(path, data):
    raw = wire(data) + b"\n"
    a.need(len(raw) < 3_600_000, "record size")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, data["sha256"], len(raw), "bytes")


def read(path):
    raw = path.read_bytes()
    a.need(len(raw) < 3_600_000, "record size")
    data = json.loads(raw)
    a.need(wire(data) + b"\n" == raw, "expected canonical JSON")
    unseal(data)
    return data


def slots(base, panel):
    result = {}
    for code in CODES[panel]:
        path = base / code / "workload.py"
        result[code] = a.digest(path.read_bytes()) if path.is_file() else None
    a.need(any(result.values()), "no sources for " + panel)
    return result


def manifest(held, previous=None):
    """With a prior lock, development commands need no access to the fresh sources."""
    common = {path: a.digest((HERE/path).read_bytes()) for path in SOURCES}
    common.update({path: a.digest((ROOT/path).read_bytes()) for path in LIBRARIES.values()})
    fresh = previous if previous is not None else slots(held, "fresh")
    a.need(set(fresh) == set(CODES["fresh"]), "fresh slots")
    return seal(dict(format=FORMAT, primary="Front", methods=list(METHODS),
                     seeds={k: list(v) for k, v in SEEDS.items()}, common=common,
                     panels=dict(known=slots(HERE.parent, "known"), fresh=fresh)))


def locked(held, include_fresh=True):
    data = read(HERE/"freeze.json")
    previous = None if include_fresh else data["record"]["panels"]["fresh"]
    a.need(wire(data) == wire(manifest(held, previous)), "changed sources or enrollment")
    return data


def module(name, path, pin, package=""):
    raw = path.read_bytes()
    a.need(a.digest(raw) == pin, "changed source at load")
    key = ("speedups." if package else "") + "_native_rank_" + name
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        del sys.modules[key]
    return mod


@contextmanager
def libraries(frozen, tick=None):
    """Use the pinned helper and ranking sources with the checkout as package root."""
    common = frozen["record"]["common"]
    sys.path.insert(0, str(ROOT))
    try:
        import speedups
        a.need(Path(speedups.__file__).resolve().parent == (ROOT/"speedups").resolve(),
               "expected the source checkout")
        mods = SimpleNamespace()
        for key in ("ranking", "fasttop", "ap"):
            path = LIBRARIES[key]
            package = "speedups" if key != "ap" else ""
            setattr(mods, key, module(key, ROOT/path, common[path], package))
        a.need(all(callable(getattr(mods.ranking, name, None)) for name in
                   ("TopK", "_validate_initial", "_validate_updates")) and callable(mods.ap.make),
               "Python interfaces")
        with TemporaryDirectory() as folder:
            if tick is not None:
                t0 = tick()
            binary = mods.fasttop.build(Path(folder))
            if tick is not None:
                t1 = tick()
            mods.make = mods.fasttop.load(binary)
            setup = None
            if tick is not None:
                t2 = tick()
                setup = dict(build_ns=t1-t0, load_ns=t2-t1)
            a.need(callable(mods.make), "native factory")
            yield mods, setup
    finally:
        sys.path.pop(0)


def schedule(panel, code, seed):
    prefix = f"{FORMAT}/{panel}/{code}/{seed}/"

    def key(tag, value):
        return a.digest((prefix + tag + "/" + str(value)).encode("ascii"))

    warm = sorted(METHODS, key=lambda name: key("warm", name))
    labels = sorted(METHODS, key=lambda name: key("methods", name))
    rows = [[labels[(i+j) % 8] for j in (0, 1, 7, 2, 6, 3, 5, 4)] for i in range(8)]
    return [warm, *sorted(rows, key=lambda row: key("row", row[0]))]


def execute(mods, app, name, payload, tick):
    """Same boundary for construction, ordered answers and release as in the parent."""
    initial, k, requests = payload
    mode = NATIVE.get(name)
    control = mode is None and name != "TopK"
    check = mods.ranking._validate_updates
    if tick is not None:
        gc.collect(0)
        start = tick()
    engine = (mods.make(initial, k, mode) if mode else
              a._rank_engine(mods, app, name, initial, k))
    apply = engine.apply
    replies = []
    for i, batch in enumerate(requests):
        if control:
            if type(batch) is not tuple:
                raise TypeError("batch")
            if batch:
                check(initial, batch)
        replies.append(apply(batch))
        if i == 0 and tick is not None:
            ready = tick()
    del apply, engine
    if tick is None:
        return replies, None
    stop = tick()
    a.need(start < ready <= stop, "clock resolution")
    return replies, [stop-start, ready-start]


def failure(stage, method, seed, turn, exc):
    # A user exception message might contain an absolute path or the actual input.
    reason = str(exc) if type(exc) is a.Invalid else type(exc).__name__
    if not re.fullmatch("[a-zA-Z0-9 _-]{1,80}", reason):
        reason = "Exception"
    return dict(status="failed", stage=stage, method=method, seed=seed, turn=turn, reason=reason)


def run_slot(mods, base, panel, code, pin, seeds, *, tick=None, repeat=False):
    if pin is None:
        return dict(status="missing")
    stage, method, seed, turn = "load", "workload", 0, 0
    try:
        app = module(panel+"_"+code, base/code/"workload.py", pin)
        jobs = {}
        label = None
        for seed in seeds:
            stage, method, turn = "prepare", "workload", 0
            title, payload, expected, job = a.prepare(app, "RANK", seed)
            a.need((title, payload, expected, job) == a.prepare(app, "RANK", seed),
                   "not deterministic")
            a.need(label in (None, title), "changed label")
            a.need(all(x["input"] != job["input"] for x in jobs.values()), "identical inputs")
            label = title
            order, ns = schedule(panel, code, seed), []
            for turn, row in enumerate(order):
                if turn and tick is None and not repeat:
                    break
                readings = []
                for method in row:
                    stage = "copy"
                    arg = a.fresh("RANK", payload)
                    stage = "call"
                    answers, spent = execute(mods, app, method, arg, tick if turn else None)
                    stage = "answer"
                    a.compare("RANK", answers, expected)
                    a.need(arg == payload, "changed input")
                    if spent is not None:
                        readings.append(spent)
                    del answers, arg
                if readings:
                    ns.append(readings)
            if tick is not None:
                job.update(order=order, ns=ns)
            jobs[str(seed)] = job
        return dict(status="ok", label=label, jobs=jobs)
    except (Exception, SystemExit) as exc:
        return failure(stage, method, seed, turn, exc)


def status(code, item):
    if item["status"] == "failed":
        return (f"{code} {item['stage']} {item['method']} seed {item['seed']} "
                f"pass {item['turn']} {item['reason']}")
    return code + " " + item["status"]


def runtime():
    a.need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15)) and
           getattr(sys, "_is_gil_enabled", lambda: True)() and gc.isenabled()
           and os.environ.get("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
           "use regular CPython 3.13 or 3.15 with GC and PYTHONHASHSEED=280173, without -I or -E")
    return dict(python=platform.python_version(), machine=platform.machine(), os=platform.system(),
                hash_seed=HASH_SEED)


def collect(held, frozen, panel, env, tick):
    base = HERE.parent if panel == "known" else held
    pins = frozen["record"]["panels"][panel]
    entries = {}
    with libraries(frozen, tick) as (mods, setup):
        for code in CODES[panel]:
            item = run_slot(mods, base, panel, code, pins[code], SEEDS[panel], tick=tick)
            entries[code] = item
            print(status(code, item), file=sys.stderr, flush=True)
    return seal(dict(format=FORMAT, panel=panel, runtime=env, setup=setup,
                     freeze=frozen["sha256"], sequence=list(CODES[panel]), entries=entries))


def integer(n, low=1, high=2**63-1):
    return type(n) is int and low <= n <= high


def check_job(panel, code, seed, job):
    a.need(set(job) == {"n", "k", "requests", "updates", "input", "output", "ns", "order"}
           and all(re.fullmatch("[0-9a-f]{64}", job[k]) for k in ("input", "output")),
           "job fields")
    n, k, q = job["n"], job["k"], job["requests"]
    a.need(integer(n, 256, 8192) and integer(k, 1, n) and integer(q, 4, 64) and
           n*q <= 240000 and k*q <= 80000 and integer(job["updates"], 0, min(n*q, 60000)),
           "job dimensions")
    ns = job["ns"]
    a.need(job["order"] == schedule(panel, code, seed) and type(ns) is list and len(ns) == ROUNDS
           and all(type(row) is list and len(row) == len(METHODS)
                   and all(type(cell) is list and len(cell) == 2
                           and integer(cell[0]) and integer(cell[1], 1, cell[0]) for cell in row)
                   for row in ns), "order or durations")


def check_slot(item, panel, code, pin):
    if pin is None:
        a.need(item == dict(status="missing"), "missing source")
    elif item["status"] == "failed":
        a.need(set(item) == {"status", "stage", "method", "turn", "seed", "reason"}
               and integer(item["turn"], 0, ROUNDS) and type(item["seed"]) is int
               and re.fullmatch("[a-zA-Z0-9 _-]{1,80}", item["reason"]), "failure syntax")
        work = item["stage"] in ("load", "prepare")
        a.need(item["stage"] in ("load", "prepare", "copy", "call", "answer")
               and (item["seed"] == 0 if item["stage"] == "load" else item["seed"] in SEEDS[panel])
               and ((item["method"] == "workload" and item["turn"] == 0)
                    if work else item["method"] in METHODS), "failure phase")
    else:
        a.need(item["status"] == "ok" and set(item) == {"status", "label", "jobs"}
               and a.label(item["label"]) and set(item["jobs"]) == set(map(str, SEEDS[panel])),
               "recorded application")
        for seed in SEEDS[panel]:
            check_job(panel, code, seed, item["jobs"][str(seed)])
        a.need(len({v["input"] for v in item["jobs"].values()}) == 2, "same input twice")


def logical(item):
    if item["status"] != "ok":
        return item
    jobs = {seed: {k: v for k, v in job.items() if k not in ("order", "ns")}
            for seed, job in item["jobs"].items()}
    return dict(status="ok", label=item["label"], jobs=jobs)


def verify(data, frozen, *, mods=None, base=None):
    body = unseal(data)
    panel = body["panel"]
    a.need(set(body) == {"format", "panel", "runtime", "setup", "freeze", "sequence", "entries"}
           and body["format"] == FORMAT and body["freeze"] == frozen["sha256"] and panel in CODES
           and body["sequence"] == list(CODES[panel]) and set(body["entries"]) == set(CODES[panel]),
           "coverage or freeze")
    env, setup = body["runtime"], body["setup"]
    a.need(set(env) == {"python", "os", "machine", "hash_seed"} and env["hash_seed"] == HASH_SEED
           and env["os"] == "Darwin" and env["machine"] == "arm64"
           and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "runtime metadata")
    a.need(set(setup) == {"build_ns", "load_ns"} and all(integer(v) for v in setup.values()),
           "setup costs")
    for code in CODES[panel]:
        item = body["entries"][code]
        pin = frozen["record"]["panels"][panel][code]
        check_slot(item, panel, code, pin)
        if mods is not None and pin:
            actual = run_slot(mods, base, panel, code, pin, SEEDS[panel],
                              repeat=item["status"] == "failed")
            a.need(wire(actual) == wire(logical(item)), f"replay differs {panel}/{code}")
    return body


def check_visible(frozen, held, panels, code):
    ok = failed = 0
    with libraries(frozen) as (mods, _):
        for panel in panels:
            base = HERE.parent if panel == "known" else held
            pins = frozen["record"]["panels"][panel]
            for c in CODES[panel]:
                if code not in (c, "all"):
                    continue
                item = run_slot(mods, base, panel, c, pins[c], a.VISIBLE)
                ok += item["status"] == "ok"
                failed += item["status"] == "failed"
                print(panel, status(c, item))
    print(ok, "complete,", failed, "failed")
    return ok > 0 and not failed


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", nargs="?", choices=("all", *a.CODES), const="all", metavar="CODE")
    mode.add_argument("--measure", action="store_true")
    for flag in ("verify", "replay"):
        mode.add_argument("--"+flag, nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--panel", choices=tuple(CODES))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out) or (args.measure and not args.panel):
        parser.error("enable checks and use --measure with both --panel and --out NEW")
    if args.panel and not (args.measure or args.check):
        parser.error("--panel applies to --check or --measure")
    held = args.held_directory.resolve()
    if args.freeze:
        data = manifest(held)
        save(HERE/"freeze.json", data)
        for panel, members in data["record"]["panels"].items():
            print(panel, sum(v is not None for v in members.values()), "of", len(members))
        return
    if args.check or args.measure:
        panels = (args.panel,) if args.panel else tuple(CODES)
        fresh = "fresh" in panels
        frozen = locked(held, fresh)
        if args.check:
            ok = check_visible(frozen, held, panels, args.check)
            a.need(wire(frozen) == wire(locked(held, fresh)), "source drift")
            if not ok:
                raise SystemExit(1)
        else:
            if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
                parser.error("choose a new recording path")
            data = collect(held, frozen, args.panel, runtime(), perf_counter_ns)
            verify(data, locked(held, fresh))
            save(args.out, data)
        return
    paths = args.verify or args.replay
    records = [read(file) for file in paths]
    fresh = any(data["record"]["panel"] == "fresh" for data in records)
    frozen = locked(held, fresh)
    for path, data in zip(paths, records):
        body = verify(data, frozen)
        print(path.name, "verified", sum(x["status"] == "ok" for x in body["entries"].values()),
              "complete applications")
    if args.replay:
        with libraries(frozen) as (mods, _):
            for path, data in zip(paths, records):
                base = HERE.parent if data["record"]["panel"] == "known" else held
                verify(data, frozen, mods=mods, base=base)
                print(path.name, "replayed")
        a.need(wire(frozen) == wire(locked(held, fresh)), "source drift during replay")


if __name__ == "__main__":
    main()
