"""SHA-first enrollment, application admission and complete-stream passes."""
from collections import Counter
import gc
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys

import controls as c
import oracle as o
from oracle import need

HERE = Path(__file__).resolve().parent
ROOT = HERE / "frozen"
FORMAT = "integrated-1"
HASH_SEED = "280173"
VISIBLE = (1, 2)
SEEDS = (15552943, 86710781)
ROUNDS = 10
LIMIT = 3_600_000
SOURCES = ("PLAN.md", "driver.py", "study.py", "oracle.py", "controls.py",
           "records.py", "tables.py", "check.py")
PRODUCTION = ("speedups/accelerator.py", "speedups/ranking.py", "speedups/__init__.py")
STRATEGIES = ("direct", "reuse", "replay", "patch", "batch")
COUNTED = ("Direct", "Frame", "Across", "Integrated")


def wire(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, ensure_ascii=True,
                      separators=(",", ":")).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def fingerprint(data):
    return digest(wire(data))


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "oversized recording")
    data = json.loads(raw)
    need(set(data) == {"record", "sha256"} and raw == wire(data) + b"\n" and
         data["sha256"] == fingerprint(data["record"]), "invalid canonical record")
    return data["record"]


def save(path, data):
    stamp = fingerprint(data)
    raw = wire(dict(record=data, sha256=stamp)) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with path.open("xb") as file:
        file.write(raw)
    print(path.name, stamp, len(raw), "bytes")


def manifest(base):
    files = {name: digest((HERE/name).read_bytes()) for name in SOURCES}
    files.update({name: digest((ROOT/name).read_bytes()) for name in PRODUCTION})
    apps = {}
    for code in o.CODES:
        path = base/code/"workload.py"
        apps[code] = digest(path.read_bytes()) if path.is_file() else None
    need(any(apps.values()), "no application files")
    return dict(format=FORMAT, sources=files, apps=apps, seeds=list(SEEDS), families=o.FAMILY,
                methods=list(c.METHODS), capacity=c.CAPACITY)


def locked(base):
    frozen = read(HERE/"sources.json")
    need(wire(frozen) == wire(manifest(base)), "changed sources or occupancy")
    return frozen


def implementation():
    sys.path.insert(0, str(ROOT))
    try:
        from speedups.accelerator import Accelerator
        for path in PRODUCTION:
            if not path.endswith(".py"):
                continue
            module = path.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
            if module in sys.modules:
                need(Path(sys.modules[module].__file__).resolve() == (ROOT/path).resolve(),
                     "wrong implementation path")
        return Accelerator
    finally:
        sys.path.pop(0)


def load(path, code, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "changed source at load")
    spec = importlib.util.spec_from_file_location("_accelerator_application_" + code, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    finally:
        del sys.modules[spec.name]
    return module


def schedule(code, seed, kind):
    def order(tag, item):
        return digest(f"{FORMAT}/{code}/{seed}/{kind}/{tag}/{item}".encode("ascii"))

    names = sorted(c.METHODS, key=lambda m: order("names", m))
    warm = sorted(c.METHODS, key=lambda m: order("warm", m))
    rows = [[names[(i+j) % 5] for j in (0, 1, 4, 2, 3)] for i in range(5)]
    rows += [row[::-1] for row in rows]
    return [warm, *sorted(rows, key=lambda row: order("rows", "/".join(row)))]


def failed(stage, seed, kind, method, turn, exc):
    why = str(exc) if type(exc) is o.Invalid else type(exc).__name__
    if re.fullmatch("[a-zA-Z0-9 _-]{1,80}", why) is None:
        why = "Exception"
    return dict(status="failed", stage=stage, seed=seed, kind=kind, method=method, turn=turn, reason=why)


def description(code, item):
    if item["status"] != "failed":
        return code + " " + item["status"]
    return (f"{code} {item['stage']} {item['seed']} {item['kind']} "
            f"{item['method']} pass {item['turn']} {item['reason']}")


def work_ok(work, info):
    need(set(work) == set(COUNTED), "counted methods")
    for name in COUNTED:
        x = work[name]
        keys = {"evaluations", "downstream"}
        if name == "Integrated":
            keys.add("strategies")
        need(set(x) == keys and all(o.integer(x[key], 0) for key in ("evaluations", "downstream")),
             "work counters")
    for name, field in (("Direct", "inputs"), ("Frame", "frame_items")):
        need(work[name]["evaluations"] == work[name]["downstream"] == info[field], "direct count")
    need(info["unique_items"] <= work["Across"]["evaluations"] <= info["frame_items"] and
         work["Across"]["downstream"] == info["unique_scores"], "cross-frame count")
    choices = work["Integrated"]["strategies"]
    need(type(choices) is dict and all(type(key) is str and key in STRATEGIES
         and o.integer(n, 1, info["frames"]) for key, n in choices.items())
         and sum(choices.values()) == info["frames"], "strategy frame counts")


def run(accelerator, base, code, pin, *, registered=None, tick=None, full=False, visible=False):
    """Admission uses all seeds. Record/replay uses the two frozen test seeds."""
    if pin is None:
        return dict(status="missing")
    if registered and registered["status"] != "eligible":
        return registered
    stage, seed, kind, method, turn = "load", 0, "both", "workload", 0
    family = o.FAMILY[code]
    try:
        app = load(base/code/"workload.py", code, pin)
        stage = "interface"
        title, k = o.descriptor(app, family)
        if registered:
            need((title, k) == (registered["label"], registered["k"]), "interface drift")
        functions = c.bind(accelerator, app, family)
        admission = registered is None
        seeds = VISIBLE if visible else (VISIBLE + SEEDS if admission else SEEDS)
        jobs = {}
        identifiers = {name: set() for name in o.KINDS}
        for seed in seeds:
            stage, kind, method, turn = "generate", "both", "workload", 0
            cases = o.generate(app, family, seed, k)
            if admission:
                need(cases == o.generate(app, family, seed, k), "unstable generation")
            need((title, k) == o.descriptor(app, family), "dynamic interface")
            for kind in o.KINDS:
                key = f"{seed}/{kind}"
                stage, method, turn = "oracle", "workload", 0
                payload = cases[kind]
                expected, info = o.answer(app, family, payload, k)
                need(info["input"] not in identifiers[kind], "same stream across seeds")
                identifiers[kind].add(info["input"])
                if registered:
                    need(info == registered["jobs"][key], "changed input or reference")
                order = schedule(code, seed, kind)
                ns = []
                for turn, row in enumerate(order if full or tick is not None else order[:1]):
                    readings = []
                    for method in row:
                        stage = "call"
                        fn = functions[method]
                        arg = o.fresh(payload)
                        if tick is not None and turn:
                            gc.collect(0)
                            start = tick()
                            result = fn(arg)
                            elapsed = tick() - start
                            need(o.integer(elapsed, 1), "timer resolution")
                            readings.append(elapsed)
                        else:
                            result = fn(arg)
                        stage = "answer"
                        o.compare(result, expected)
                        need(arg == payload, "input changed")
                        del result, arg
                    if readings:
                        ns.append(readings)
                if not admission or seed == VISIBLE[0]:
                    stage = "counts"
                    work = {}
                    for method in COUNTED:
                        arg = o.fresh(payload)
                        result, counters = c.counters(accelerator, app, family, arg, method)
                        o.compare(result, expected)
                        need(arg == payload, "diagnostic changed input")
                        work[method] = counters
                        del result, arg
                    work_ok(work, info)
                jobs[key] = info if admission else dict(info=info, work=work, order=order, ns=ns)
        return dict(status="eligible" if admission else "ok", label=title, k=k, jobs=jobs)
    except (Exception, SystemExit) as exc:
        return failed(stage, seed, kind, method, turn, exc)


def admit(accelerator, base, frozen):
    slots = {code: run(accelerator, base, code, frozen["apps"][code]) for code in o.CODES}
    return dict(format=FORMAT, freeze=fingerprint(frozen), entries=slots)


def display(entries):
    print(dict(Counter(item["status"] for item in entries.values())))
    for code, item in entries.items():
        if item["status"] not in ("eligible", "ok"):
            print(description(code, item))
