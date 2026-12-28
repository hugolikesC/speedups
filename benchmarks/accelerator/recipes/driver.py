"""End-to-end recipes for the portable Accelerator. See PLAN.md before use."""
import argparse
import gc
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
FMT = "accelerator-recipes-1"
SOURCES = ("driver.py", "tables.py", "check.py", "PLAN.md")
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
BUILDS = ("313", "315")
PROFILES = ("local", "turnover")
ARMS = ("Python", "Auto", "Reuse", "Policy")
EXTRA = ("Verified", "TinyVerified")
SEED = 1782439619
HASH = "280173"
LIMIT = 1_900_000


class Problem(ValueError):
    pass


def need(test, reason):
    if not test:
        raise Problem(reason)


def wire(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def mark(data):
    return digest(wire(data))


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "oversized record")
    value = json.loads(raw)
    need(value == {"data": value["data"], "sha256": mark(value["data"])}
         and wire(value)+b"\n" == raw, "record integrity")
    return value["data"]


def save(path, data, *, repeat=False):
    if repeat and path.exists():
        need(wire(read(path)) == wire(data), "different existing record")
        return
    raw = wire({"data": data, "sha256": mark(data)})+b"\n"
    need(len(raw) < LIMIT, "record too large")
    with path.open("xb") as out:
        out.write(raw)
    print(path.name, len(raw), "bytes", mark(data))


def manifest(exclude):
    root = HERE/"frozen"/"speedups"
    need((root/"__init__.py").is_file() and (root/"accelerator.py").is_file(),
         "missing frozen runtime")
    need(set(exclude) <= set(CODES) and all(re.fullmatch("[A-Za-z0-9 .,_/+()-]{1,140}", s)
                                            for s in exclude.values()), "invalid exclusion")
    files = [HERE/name for name in SOURCES] + sorted(root.rglob("*.py"))
    sources = {str(f.relative_to(HERE).as_posix()): digest(f.read_bytes()) for f in files}
    entries = {}
    for code in CODES:
        file = HERE/code/"example.py"
        entries[code] = digest(file.read_bytes()) if file.is_file() else None
    need(any(entries.values()), "empty collection")
    return dict(format=FMT, sources=sources, entries=entries, excluded=exclude, seed=SEED)


def locked():
    saved = read(HERE/"sources.json")
    need(wire(saved) == wire(manifest(saved["excluded"])), "frozen sources changed")
    return saved


def load_runtime():
    root = HERE/"frozen"
    need("speedups" not in sys.modules, "start a fresh interpreter")
    need(not (root/"unused-bytecode").exists(), "bytecode shadow")
    sys.path.insert(0, str(root))
    sys.dont_write_bytecode = True
    sys.pycache_prefix = str(root/"unused-bytecode")
    from speedups.accelerator import Accelerator
    for module, name in (("speedups", "__init__"), ("speedups.accelerator", "accelerator")):
        path = Path(sys.modules[module].__file__).resolve()
        need(path == (root/"speedups"/(name+".py")).resolve(), "different speedups installed")
    return Accelerator


def checked_runtime(lock):
    pinned = {(HERE/file).resolve() for file in lock["sources"] if file.startswith("frozen/")}
    for name, module in tuple(sys.modules.items()):
        if module is not None and (name == "speedups" or name.startswith("speedups.")):
            filename = getattr(module, "__file__", None)
            need(filename and Path(filename).resolve() in pinned, "unregistered runtime import")


def example(code, lock):
    path = HERE/code/"example.py"
    src = path.read_bytes()
    need(digest(src) == lock["entries"][code], "entry changed")
    spec = importlib.util.spec_from_file_location("_recipe_"+code, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = obj
    try:
        exec(compile(src, str(path), "exec", dont_inherit=True), obj.__dict__)
    finally:
        del sys.modules[spec.name]
    return obj


def pack(value, limit):
    pending = [value]
    while pending:
        x = pending.pop()
        if type(x) is tuple:
            pending.extend(x)
        else:
            need(type(x) in (int, str, bytes, bool, type(None)), "invalid nested value")
    raw = repr(value).encode("utf-8")
    need(len(raw) < limit, "size bound")
    return raw


def payload(value):
    need(type(value) is tuple, "payload type")
    frames = value[1] if len(value) == 2 else value
    need(type(frames) is tuple and 8 <= len(frames) <= 32, "frame count")
    raw = pack(value, 2**21)
    return dict(frames=len(frames), input=digest(raw), size=len(raw))


def generated(app, seed):
    data = app.inputs(seed)
    need(type(data) is dict and tuple(data) == PROFILES and
         all(type(k) is str for k in data), "profile names")
    return data


def call(app, factory, arm, data):
    if arm == "Python":
        return app.direct(data)
    if arm == "Auto":
        engine = factory()
    elif arm == "Reuse":
        engine = factory(strategy="reuse")
    elif arm == "Policy":
        engine = factory(strategy="direct")
    elif arm == "Verified":
        engine = factory(verify=True)
    else:
        engine = factory(strategy="reuse", capacity=3, verify=True)
    return app.integrated(engine, data)


def run(app, factory, arm, data, n, tick=None):
    # The complete output remains live as the call frame and engine are dropped.
    re.purge()
    gc.collect(0)
    if tick:
        start = tick()
    answer = call(app, factory, arm, data)
    elapsed = tick()-start if tick else None
    need(type(answer) is tuple and len(answer) == n, "answer shape")
    raw = pack(answer, 2**20)
    return raw, elapsed


def schedule(code, profile):
    # Williams square. Every ordered pair of distinct treatments occurs once.
    prefix = [FMT, SEED, code, profile]
    digits = sorted("0123", key=lambda x: mark([prefix, "digit", x]))
    rows = ["".join(digits[(offset+j) % 4] for j in (0, 1, 3, 2)) for offset in range(4)]
    warm = sorted("0123", key=lambda x: mark([prefix, "warm", x]))
    return ["".join(warm), *sorted(rows, key=lambda x: mark([prefix, x]))]


def unavailable(lock, code):
    if code in lock["excluded"]:
        return dict(status="excluded", reason=lock["excluded"][code])
    if lock["entries"][code] is None:
        return dict(status="missing")


def failure(stage, exc):
    reason = str(exc) if type(exc) is Problem else type(exc).__name__
    if not re.fullmatch(r"[A-Za-z0-9 _-]{1,80}", reason):
        reason = "Exception"
    return dict(status="failed", stage=stage, reason=reason)


def inspect(code, lock, factory):
    skip = unavailable(lock, code)
    if skip:
        return skip
    stage = "import"
    try:
        app = example(code, lock)
        stage = "label"
        label = app.label()
        need(type(label) is str and label.strip() and re.fullmatch("[a-zA-Z0-9 -]{1,70}", label)
             and app.label() == label, "label")
        evidence = {}
        for seed in (1, 2):
            stage = f"inputs-{seed}"
            inputs = generated(app, seed)
            again = generated(app, seed)
            jobs = {}
            for profile in PROFILES:
                data = inputs[profile]
                meta = payload(data)
                need(meta == payload(again[profile]), "variable generation")
                expected = None
                for arm in ARMS+EXTRA:
                    stage = f"{seed}/{profile}/{arm}"
                    output, _ = run(app, factory, arm, data, meta["frames"])
                    if expected is None:
                        expected = output
                    need(output == expected, "different answers")
                jobs[profile] = dict(meta, output=digest(expected), reply=len(expected))
            stage = f"distinct-{seed}"
            need(jobs["local"]["input"] != jobs["turnover"]["input"], "identical profiles")
            evidence[str(seed)] = jobs
        need(all(evidence["1"][v]["input"] != evidence["2"][v]["input"]
                 for v in PROFILES), "identical seeds")
        return dict(status="ok", label=label, checks=evidence)
    except (Exception, SystemExit) as exc:
        return failure(stage, exc)


def attempt(code, profile, app, factory, admitted, tick):
    stage = "inputs"
    try:
        data = generated(app, SEED)[profile]
        meta = payload(data)
        need(all(meta["input"] != sample[profile]["input"]
                 for sample in admitted["checks"].values()), "repeated admission input")
        stage = "Python"
        expected, _ = run(app, factory, "Python", data, meta["frames"])
        stage = "Verified"
        checked, _ = run(app, factory, "Verified", data, meta["frames"])
        need(checked == expected, "different answers")
        del data, checked
        order = schedule(code, profile)
        ns = []
        for i, seq in enumerate(order):
            sample = []
            for digit in seq:
                arm = ARMS[int(digit)]
                stage = f"{i}/{arm}"
                data = generated(app, SEED)[profile]
                need(meta == payload(data), "variable generation")
                raw, t = run(app, factory, arm, data, meta["frames"], tick)
                need(raw == expected, "different answers")
                sample.append(t)
                del raw, data
            ns.append(sample)
        return dict(meta, status="ok", output=digest(expected), reply=len(expected), order=order, ns=ns)
    except (Exception, SystemExit) as exc:
        return failure(stage, exc)


def run_entry(code, lock, factory, admitted, tick):
    if admitted["status"] != "ok":
        return admitted
    try:
        app = example(code, lock)
        need(app.label() == admitted["label"], "different label")
    except (Exception, SystemExit) as exc:
        return failure("load", exc)
    results = {v: attempt(code, v, app, factory, admitted, tick) for v in PROFILES}
    if all(item["status"] == "ok" for item in results.values()):
        if results["local"]["input"] == results["turnover"]["input"]:
            return dict(status="failed", stage="inputs", reason="identical profiles")
    return dict(status="tested", jobs=results)


def runtime():
    need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
         and getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.optimize
         and gc.isenabled() and not sys.flags.ignore_environment, "runtime settings")
    return dict(build=f"3{sys.version_info.minor}", micro=sys.version_info.micro,
                system=platform.system(), machine=platform.machine(),
                seed=os.environ.get("PYTHONHASHSEED"))


def subset(batch):
    need(re.fullmatch(r"[1-9][0-9]?/(1|3|9|11|33)", batch), "batch notation")
    i, n = map(int, batch.split("/"))
    need(i <= n and len(CODES) % n == 0, "batch limits")
    width = len(CODES)//n
    return CODES[(i-1)*width:i*width]


def header(lock, env, gates, batch, rows):
    return dict(format=FMT, lock=mark(lock), runtime=env, batch=batch, parts={},
                admissions=[] if gates is None else [mark(row) for row in gates],
                slots=list(subset(batch)), rows=rows)


def issue(row):
    return (set(row) == {"status", "stage", "reason"} and row["status"] == "failed"
            and re.fullmatch("[a-zA-Z0-9/-]{1,80}", row["stage"])
            and re.fullmatch("[a-zA-Z0-9 _-]{1,80}", row["reason"]))


def valid_meta(row):
    return (type(row["frames"]) is int and 8 <= row["frames"] <= 32
            and all(re.fullmatch("[a-f0-9]{64}", row[k]) for k in ("input", "output"))
            and all(type(row[k]) is int and 0 < row[k] < limit
                    for k, limit in (("size", 2**21), ("reply", 2**20))))


def admitted(gates, code):
    x, y = [g["rows"][code] for g in gates]
    if x["status"] != "ok" or y["status"] != "ok":
        return dict(status="blocked")
    if wire(x) != wire(y):
        return dict(status="disagree")
    return x


def validate_row(lock, code, row, gates):
    fields = {"frames", "input", "output", "size", "reply"}
    if gates is None:
        skip = unavailable(lock, code)
        if skip:
            need(row == skip, "different exclusion")
            return
        if issue(row):
            return
        need(set(row) == {"status", "label", "checks"} and row["status"] == "ok"
             and row["label"].strip() and re.fullmatch("[a-zA-Z0-9 -]{1,70}", row["label"])
             and set(row["checks"]) == {"1", "2"}, "admission check")
        for group in row["checks"].values():
            need(set(group) == set(PROFILES) and
                 all(set(r) == fields and valid_meta(r) for r in group.values()) and
                 group["local"]["input"] != group["turnover"]["input"], "profile inputs")
        need(all(row["checks"]["1"][v]["input"] != row["checks"]["2"][v]["input"]
                 for v in PROFILES), "seed variation")
        return
    pre = admitted(gates, code)
    if pre["status"] != "ok":
        need(pre == row, "incorrect enrollment")
        return
    if issue(row):
        return
    need(set(row) == {"status", "jobs"} and row["status"] == "tested"
         and set(row["jobs"]) == set(PROFILES), "missing measurement")
    inputs = set()
    for key, job in row["jobs"].items():
        if issue(job):
            continue
        need(set(job) == fields | {"status", "order", "ns"} and job["status"] == "ok"
             and valid_meta(job) and job["order"] == schedule(code, key)
             and job["input"] not in inputs
             and all(job["input"] != v[key]["input"] for v in pre["checks"].values()),
             "measurement structure")
        inputs.add(job["input"])
        ns = job["ns"]
        need(type(ns) is list and len(ns) == 5 and all(type(r) is list and len(r) == 4
             and all(type(n) is int and 0 < n < 2**63 for n in r) for r in ns), "nanoseconds")


def validate(record, lock, gates):
    env, batch = record["runtime"], record["batch"]
    tag = env["build"]
    expected_hash = HASH if gates or tag == "313" else "813941"
    need(set(env) == {"build", "system", "machine", "micro", "seed"} and tag in BUILDS and
         type(env["micro"]) is int and env["micro"] >= 0 and env["seed"] == expected_hash and
         env["machine"] == "arm64" and env["system"] == "Darwin", "platform or hash seed")
    if gates:
        need(env["micro"] == gates[BUILDS.index(tag)]["runtime"]["micro"], "build change")
    else:
        need(batch == "1/1" and not record["parts"], "complete admission required")
    expected = header(lock, env, gates, batch, {})
    need(set(record) == set(expected) and wire(dict(record, rows={}, parts={})) == wire(expected)
         and set(record["rows"]) == set(record["slots"]), "different header")
    for code, row in record["rows"].items():
        validate_row(lock, code, row, gates)
    parts = record["parts"]
    need(type(parts) is dict, "parts")
    if parts:
        need(batch == "1/1" and len(parts) in (3, 9, 11, 33), "bad join")
        for i in range(len(parts)):
            key = f"{i+1}/{len(parts)}"
            rows = {code: record["rows"][code] for code in subset(key)}
            need(mark(header(lock, env, gates, key, rows)) == parts[key], "join integrity")
    return tag


def admissions(lock):
    gates = [read(HERE/f"admit{tag}.json") for tag in BUILDS]
    need([validate(g, lock, None) for g in gates] == list(BUILDS), "admission order")
    return gates


def join(inputs, lock, gates):
    n = len(inputs)
    need(n in (3, 9, 11, 33), "batch count")
    full = header(lock, inputs[0]["runtime"], gates, "1/1", {})
    for piece in inputs:
        validate(piece, lock, gates)
        key = piece["batch"]
        need(key.endswith("/"+str(n)) and key not in full["parts"]
             and full["runtime"] == piece["runtime"], "overlapping or different batches")
        full["parts"][key] = mark(piece)
        full["rows"].update(piece["rows"])
    validate(full, lock, gates)
    return full


def execute(lock, factory, gates, env, batch, tick=None):
    result = header(lock, env, gates, batch, {})
    for code in result["slots"]:
        row = (run_entry(code, lock, factory, admitted(gates, code), tick)
               if gates else inspect(code, lock, factory))
        result["rows"][code] = row
        if row["status"] == "tested":
            statuses = [row["jobs"][v]["status"] for v in PROFILES]
        else:
            statuses = [row["status"]]
        print(code, *statuses, file=sys.stderr, flush=True)
    checked_runtime(lock)
    return result


def replay(record, lock, factory, gates):
    check = execute(lock, factory, gates, record["runtime"], record["batch"])
    for code in record["slots"]:
        row = record["rows"][code]
        if row["status"] == "tested":
            jobs = {key: (dict(job, ns=[[None]*4 for _ in range(5)]) if job["status"] == "ok"
                          else job) for key, job in row["jobs"].items()}
            row = dict(row, jobs=jobs)
        need(wire(check["rows"][code]) == wire(row), "different answer or status "+code)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--check", action="store_true")
    action.add_argument("--measure", action="store_true")
    action.add_argument("--join", nargs="+", type=Path)
    action.add_argument("--verify", nargs="+", type=Path)
    action.add_argument("--replay", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--batch", default="1/1")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=REASON")
    args = parser.parse_args(argv)
    need(bool(args.out) == bool(args.measure or args.join), "use --out with --measure or --join")
    need(args.batch == "1/1" or args.measure, "batches for measurement only")
    need(args.freeze or not args.reject, "exclude on freeze only")
    if args.freeze:
        omit = {}
        for item in args.reject:
            code, _, reason = item.partition("=")
            need(code not in omit, "duplicate exclusion")
            omit[code] = reason
        save(HERE/"sources.json", manifest(omit), repeat=True)
        return
    lock = locked()
    if args.verify or args.replay:
        factory = load_runtime() if args.replay else None
        for path in args.verify or args.replay:
            record = read(path)
            gates = admissions(lock) if record["admissions"] else None
            validate(record, lock, gates)
            if factory:
                replay(record, lock, factory, gates)
            print(path.name, "replayed" if factory else "verified")
    else:
        gates = None if args.check else admissions(lock)
        if args.out:
            need(not args.out.exists(), "choose a new output")
        if args.join:
            record = join([read(path) for path in args.join], lock, gates)
        else:
            env = runtime()
            # Check the platform and fixed seed before executing applications.
            valid_seed = HASH if args.measure or env["build"] == "313" else "813941"
            need(env["seed"] == valid_seed and env["system"] == "Darwin" and
                 env["machine"] == "arm64", "expected arm64 Darwin and PYTHONHASHSEED="+valid_seed)
            record = execute(lock, load_runtime(), gates, env, args.batch,
                             perf_counter_ns if args.measure else None)
        tag = validate(record, lock, gates)
        need(locked() == lock and (not gates or admissions(lock) == gates), "lock changed")
        save(args.out or HERE/f"admit{tag}.json", record, repeat=args.check)
    need(locked() == lock, "sources changed")


if __name__ == "__main__":
    main()
