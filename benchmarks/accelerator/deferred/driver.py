"""Pinned, matched, whole-stream comparison. Read PLAN.md before recording."""
import argparse
from contextlib import contextmanager
import gc
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
from time import perf_counter_ns
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PIN = "092902708e788fbc608a4e945f7914eee6a18569"
CANDIDATE = "9c227124914f71ef25c4a6ed37caf9bf1040a6b6250e3e4bb891959bbb9b8716"
BASE = "benchmarks/accelerator/"
ARCHIVE = ("speedups/__init__.py", "speedups/_integers.py", "speedups/accelerator.py",
           BASE+"controls.py", BASE+"oracle.py")
FILES = ("_deferred.py", "driver.py", "tables.py", "check.py", "PLAN.md")
FORMAT = "portable-defer-1"
SEED = 708173521
HASH = "280173"
METHODS = ("Direct", "Checked", "Eager", "Deferred")
FAMILIES = ("PLAIN", "WATCH", "RANK")
SLOTS = "G H I Y Z AA AN AO AP BF BG BH BU BV BW CM CN CO".split()
FAMILY = {slot: FAMILIES[i % 3] for i, slot in enumerate(SLOTS)}
PRESSURE = ("G", "AO", "BW")
BASE_CAP = 4096
PRIMARY = (("ordinary", BASE_CAP), ("adverse", BASE_CAP))
BUILDS = ("313", "315")


def jobs(code):
    return PRIMARY + ((("ordinary", 16), ("adverse", 1)) if code in PRESSURE else ())


def need(condition, why):
    if not condition:
        raise ValueError(why)


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def sha(raw):
    return sha256(raw).hexdigest()


def mark(data):
    return sha(wire(data))


def read(path):
    raw = path.read_bytes()
    need(len(raw) < 1_900_000, "oversized record")
    obj = json.loads(raw)
    need(wire(obj)+b"\n" == raw and obj == {"sha256": mark(obj["data"]), "data": obj["data"]},
         "record checksum")
    return obj["data"]


def save(path, data, repeat=False):
    if repeat and path.exists():
        need(wire(data) == wire(read(path)), "different existing "+path.name)
        return
    raw = wire(dict(data=data, sha256=mark(data)))+b"\n"
    need(len(raw) < 1_900_000, "record too large")
    with path.open("xb") as file:
        file.write(raw)
    print(path.name, mark(data), len(raw), "bytes")


def application(code):
    return BASE+code+"/workload.py"


def archive(repo, *, apps=True):
    """Read only named Python files at the exact commit. No checkout or extraction."""
    wanted = ARCHIVE + (tuple(map(application, SLOTS)) if apps else ())
    proc = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "archive",
                           "--format=tar", PIN, "--", *wanted], check=True,
                          env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
                          stdout=subprocess.PIPE)
    src = {}
    with tarfile.open(mode="r:", fileobj=BytesIO(proc.stdout)) as tar:
        for member in tar:
            if member.isdir():
                continue
            need(member.isfile() and member.name in wanted and member.name not in src,
                 "unexpected archive member")
            src[member.name] = tar.extractfile(member).read()
    need(set(src) == set(wanted), "incomplete archive")
    return src


def manifest(src):
    local = {name: sha((HERE/name).read_bytes()) for name in FILES}
    need(local["_deferred.py"] == CANDIDATE, "different backend")
    return dict(format=FORMAT, commit=PIN, seed=SEED, slots=SLOTS, methods=list(METHODS),
                pressure=list(PRESSURE), files=local, archived={k: sha(v) for k, v in src.items()})


def locked(src):
    lock = read(HERE/"sources.json")
    need(wire(lock) == wire(manifest(src)), "source lock")
    return lock


@contextmanager
def runtime(src):
    """Load isolated copies from pinned bytes with empty package search paths."""
    names = []

    def module(name, filename, raw, package=False):
        need(name not in sys.modules, "use a fresh interpreter")
        obj = ModuleType(name)
        obj.__file__ = filename
        obj.__package__ = name if package else name.rpartition(".")[0]
        if package:
            obj.__path__ = []
        sys.modules[name] = obj
        names.append(name)
        exec(compile(raw, filename, "exec", dont_inherit=True), obj.__dict__)
        return obj

    try:
        oracle = module("_delay_oracle", BASE+"oracle.py", src[BASE+"oracle.py"])
        control = module("_delay_controls", BASE+"controls.py", src[BASE+"controls.py"])
        need(all(oracle.FAMILY[c] == FAMILY[c] for c in SLOTS), "family mapping")
        engines = {}
        for label in METHODS[1:]:
            name = "_delay_"+label
            module(name, "speedups/__init__.py", src["speedups/__init__.py"], True)
            integers = module(name+"._integers", "speedups/_integers.py", src["speedups/_integers.py"])
            engine = module(name+".accelerator", "speedups/accelerator.py", src["speedups/accelerator.py"])
            if label == "Deferred":
                code = (HERE/"_deferred.py").read_bytes()
                need(sha(code) == CANDIDATE, "candidate changed")
                other = module(name+"._deferred", "_deferred.py", code)
                integers._Portable = other.Deferred
            engines[label] = engine.Accelerator, integers._Portable

        def load(code):
            path = application(code)
            return module("_delay_case_"+code, path, src[path])

        yield SimpleNamespace(oracle=oracle, direct=control.direct, engines=engines, load=load)
    finally:
        for name in reversed(names):
            del sys.modules[name]


def orders(code, kind, cap):
    def key(purpose, item):
        return mark([FORMAT, SEED, code, kind, cap, purpose, item])
    names = sorted("0123", key=lambda x: key("labels", x))
    warm = "".join(sorted("0123", key=lambda x: key("warm", x)))
    rows = ["".join(names[(i+j) % 4] for j in (0, 1, 3, 2)) for i in range(4)]
    return [warm, *sorted(rows, key=lambda r: key("row", r))]


def stream(rt, arm, app, family, cap, data, observe=None):
    if arm == "Direct":
        return rt.direct(app, family, data)
    engine, expected_type = rt.engines[arm]
    config = (engine(strategy="direct", capacity=0) if arm == "Checked" else
              engine(strategy="auto", capacity=cap))
    initial, frames = data
    state = None if family == "PLAIN" else dict(initial)
    k = app.k() if family == "RANK" else None
    op = config.integers(app.score, app.post, initial=state, k=k)
    if observe is None:
        return tuple(op.apply(items, dict(changes)) for changes, items in frames)
    need(type(op._program) is expected_type and op.backend == "python", "wrong engine")
    out = []
    for changes, items in frames:
        out.append(op.apply(items, dict(changes)))
        observe(op.stats, len(items))
    return tuple(out)


def work(rt, arm, app, family, cap, data, answer):
    count = [0, 0]
    trace = []

    def evaluate(*args):
        count[0] += 1
        return app.score(*args)

    def transform(x):
        count[1] += 1
        return app.post(x)

    def observe(stats, n):
        size, calls, posts, route = stats
        need(all(type(x) is int for x in stats[:3]) and size == n and count == [calls, posts]
             and 0 <= posts <= calls <= n and route in ("reuse", "direct", "replay"),
             "callback count")
        need((route != "replay" or calls == 0) and (route != "direct" or calls == posts == n)
             and (arm != "Checked" or route == "direct"), "reported route")
        trace.append(list(stats))
        count[:] = 0, 0

    proxy = SimpleNamespace(score=evaluate, post=transform, k=getattr(app, "k", None))
    arg = rt.oracle.fresh(data)
    result = stream(rt, arm, proxy, family, cap, arg, observe)
    rt.oracle.compare(result, answer)
    need(data == arg, "changed input")
    if arm == "Direct":
        expected = sum(len(items) for _, items in data[1])
        need(count == [expected, expected], "direct callbacks")
        return dict(score=expected, post=expected)
    return dict(score=sum(r[1] for r in trace), post=sum(r[2] for r in trace),
                trace=mark(trace), routes=[sum(r[3] == s for r in trace)
                                           for s in ("direct", "reuse", "replay")])


def run(rt, code, prior=None, tick=None):
    """Admission uses only the workload, schema and independent direct oracle."""
    if prior is not None and prior["status"] != "eligible":
        return prior
    o, family, stage = rt.oracle, FAMILY[code], "load"
    try:
        app = rt.load(code)
        stage = "descriptor"
        title, k = o.descriptor(app, family)
        stage = "inputs"
        data = o.generate(app, family, SEED, k)
        if prior is None:
            need(data == o.generate(app, family, SEED, k), "variable generation")
        need((title, k) == o.descriptor(app, family), "different descriptor")
        stage = "oracle"
        ref = {kind: o.answer(app, family, data[kind], k) for kind in o.KINDS}
        evidence = dict(status="eligible", label=title, k=k,
                        cases={kind: info for kind, (_, info) in ref.items()})
        if prior is None:
            return evidence
        need(wire(prior) == wire(evidence), "admission drift")
        records = {}
        for kind, cap in jobs(code):
            job = f"{kind}/{cap}"
            payload, expected = data[kind], ref[kind][0]
            order, readings = orders(code, kind, cap), []
            for turn, row in enumerate(order):
                ns = []
                for digit in row:
                    arm = METHODS[int(digit)]
                    stage = f"{job}/{turn}/{arm}"
                    arg = o.fresh(payload)
                    gc.collect(0)
                    if tick:
                        start = tick()
                    result = stream(rt, arm, app, family, cap, arg)
                    if tick:
                        elapsed = tick()-start
                        need(elapsed > 0, "timer resolution")
                        ns.append(elapsed)
                    o.compare(result, expected)
                    need(arg == payload, "changed input")
                    del result, arg
                if tick:
                    readings.append(ns)
            costs = {}
            for arm in METHODS:
                stage = f"{job}/work/{arm}"
                costs[arm] = work(rt, arm, app, family, cap, payload, expected)
            records[job] = dict(order=order, ns=readings, work=costs)
        return dict(status="ok", jobs=records)
    except (Exception, SystemExit) as exc:
        reason = str(exc) if isinstance(exc, (o.Invalid, ValueError)) else type(exc).__name__
        if not re.fullmatch("[a-zA-Z0-9 _-]{1,96}", reason):
            reason = type(exc).__name__
        return dict(status="failed", stage=stage, reason=reason)


def failure(x):
    return (set(x) == {"status", "stage", "reason"} and x["status"] == "failed"
            and re.fullmatch("[A-Za-z0-9/-]{1,80}", x["stage"])
            and re.fullmatch("[a-zA-Z0-9 _-]{1,96}", x["reason"]))


def admission(src, lock):
    with runtime(src) as rt:
        entries = {code: run(rt, code) for code in SLOTS}
    return dict(lock=mark(lock), entries=entries)


def registered(lock):
    data = read(HERE/"admission.json")
    need(set(data) == {"lock", "entries"} and data["lock"] == mark(lock)
         and set(data["entries"]) == set(SLOTS), "admission linkage")
    measures = ("fields", "frames", "k", "changes", "effective", "inputs",
                "frame_items", "unique_items", "unique_scores", "reads")
    for code, row in data["entries"].items():
        if failure(row):
            continue
        need(set(row) == {"status", "label", "k", "cases"} and row["status"] == "eligible"
             and re.fullmatch("[a-zA-Z0-9 -]{1,60}", row["label"])
             and type(row["k"]) is int and set(row["cases"]) == {"ordinary", "adverse"},
             "registration")
        for info in row["cases"].values():
            need(set(info) == set(measures) | {"input", "output"} and
                 all(type(info[m]) is int and info[m] >= 0 for m in measures)
                 and all(re.fullmatch("[a-f0-9]{64}", info[m]) for m in ("input", "output"))
                 and 8 <= info["frames"] <= 48 and 1024 <= info["inputs"] <= 24000
                 and 0 < info["unique_items"] <= info["frame_items"] <= info["inputs"]
                 and info["effective"] <= info["changes"] and info["k"] == row["k"]
                 and (1 <= info["k"] <= 256 if FAMILY[code] == "RANK" else info["k"] == 0)
                 and (info["fields"] == 0 if FAMILY[code] == "PLAIN" else 1 <= info["fields"] <= 128),
                 "workload dimensions")
    return data


def env():
    need(sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)()
         and not sys.flags.optimize and not sys.flags.ignore_environment and gc.isenabled(),
         "regular interpreter required")
    return dict(build=f"3{sys.version_info.minor}", micro=sys.version_info.micro,
                system=platform.system(), machine=platform.machine(),
                hash_seed=os.environ.get("PYTHONHASHSEED"))


def environment(value):
    need(set(value) == {"build", "micro", "system", "machine", "hash_seed"}
         and value["build"] in BUILDS and type(value["micro"]) is int and value["micro"] >= 0
         and value["system"] == "Darwin" and value["machine"] == "arm64"
         and value["hash_seed"] == HASH, "wrong build or PYTHONHASHSEED")
    return value["build"]


def execute(src, lock, prior, platform_data, tick):
    environment(platform_data)
    entries = {}
    with runtime(src) as rt:
        for code in SLOTS:
            row = run(rt, code, prior["entries"][code], tick)
            print(code, row["status"], row.get("stage", ""), file=sys.stderr, flush=True)
            entries[code] = row
    return dict(lock=mark(lock), admission=mark(prior), runtime=platform_data, entries=entries)


def check_work(trace, info):
    n, frames = info["inputs"], info["frames"]
    need(set(trace) == set(METHODS), "method coverage")
    for arm, row in trace.items():
        need(type(row["score"]) is int and type(row["post"]) is int
             and 0 <= row["post"] <= row["score"] <= n, "invalid calls")
        if arm == "Direct":
            need(row == dict(score=n, post=n), "unmatched direct")
            continue
        routes = row["routes"]
        need(set(row) == {"score", "post", "routes", "trace"}
             and re.fullmatch("[a-f0-9]{64}", row["trace"])
             and type(routes) is list and len(routes) == 3 and sum(routes) == frames
             and all(type(x) is int and x >= 0 for x in routes), "incomplete trace")
        if arm == "Checked":
            need(row["score"] == row["post"] == n and routes == [frames, 0, 0], "direct policy")


def validate(data, lock, prior):
    need(set(data) == {"lock", "admission", "runtime", "entries"}
         and data["lock"] == mark(lock) and data["admission"] == mark(prior)
         and set(data["entries"]) == set(SLOTS), "evidence linkage")
    for code, record in data["entries"].items():
        registered_slot = prior["entries"][code]
        if registered_slot["status"] != "eligible":
            need(record == registered_slot, "changed exclusion")
        elif not failure(record):
            need(set(record) == {"status", "jobs"} and record["status"] == "ok"
                 and set(record["jobs"]) == {f"{kind}/{cap}" for kind, cap in jobs(code)},
                 "incomplete slot")
            for kind, cap in jobs(code):
                row = record["jobs"][f"{kind}/{cap}"]
                need(set(row) == {"order", "ns", "work"}
                     and row["order"] == orders(code, kind, cap), "order")
                need(type(row["ns"]) is list and len(row["ns"]) == 5 and
                     all(type(seq) is list and len(seq) == 4 and
                         all(type(t) is int and 0 < t < 2**63 for t in seq)
                         for seq in row["ns"]), "invalid timings")
                check_work(row["work"], registered_slot["cases"][kind])
    return environment(data["runtime"])


def logical(row):
    if row["status"] != "ok":
        return row
    return dict(status="ok", jobs={k: dict(v, ns=[]) for k, v in row["jobs"].items()})


def replay(record, src, lock, prior):
    need(wire(admission(src, lock)) == wire(prior), "different admission")
    observed = execute(src, lock, prior, record["runtime"], None)
    for code, row in record["entries"].items():
        need(wire(logical(row)) == wire(observed["entries"][code]), "replay mismatch "+code)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--freeze", action="store_true")
    task.add_argument("--check", action="store_true")
    task.add_argument("--measure", action="store_true")
    task.add_argument("--verify", nargs="+", type=Path)
    task.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    need(bool(args.out) == args.measure, "--out required only with --measure")
    src = archive(args.repo)
    if args.freeze:
        save(HERE/"sources.json", manifest(src), repeat=True)
        return
    lock = locked(src)
    if args.check:
        prior = admission(src, lock)
        need(locked(src) == lock, "drift")
        save(HERE/"admission.json", prior, repeat=True)
        registered(lock)
        for code, status in prior["entries"].items():
            print(code, status["status"], status.get("stage", ""), status.get("reason", ""))
        return
    prior = registered(lock)
    if args.measure:
        need(not args.out.exists(), "new output required")
        record = execute(src, lock, prior, env(), perf_counter_ns)
        validate(record, lock, prior)
        need(locked(src) == lock and registered(lock) == prior, "lock changed during recording")
        save(args.out, record)
        return
    for path in args.verify or args.replay:
        record = read(path)
        tag = validate(record, lock, prior)
        if args.replay:
            replay(record, src, lock, prior)
        print(path.name, tag, "replayed" if args.replay else "verified")


if __name__ == "__main__":
    main()
