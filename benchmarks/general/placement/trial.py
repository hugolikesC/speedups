"""Freeze, check, measure and replay the six-way first-fit comparison."""
import argparse
from copy import deepcopy
import gc
from hashlib import sha256
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from operation import ContractError, copy_input, failure, literal, need, oracle, validate

FORMAT = "placement-1"
LIMIT = 3_800_000
HASH_SEED = "280173"
CODES = tuple(("" if i < 26 else chr(64 + i//26)) + chr(65 + i%26) for i in range(99))
KINDS = ("ordinary", "adverse")
SOURCES = ("PLAN.md", "trial.py", "tables.py", "operation.py", "check.py")
PRIOR = {"program": "../programs/AH/trial.py", "rival": "../challenge/AH/competitor.py",
         "chart": "../outsiders/AH/workloads.py"}
BINDINGS = dict(Direct=("program", "direct"), Strong=("program", "strong"),
                Optimized=("program", "optimized"), Chart=("chart", "special"),
                Special=("app", "special"), AH=("rival", "competitor"))
METHODS = tuple(BINDINGS)
CONTROLS = METHODS[:-1]


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def seal(body):
    return dict(record=body, sha256=digest(wire(body)))


def unseal(data):
    need(type(data) is dict and set(data) == {"record", "sha256"}
         and digest(wire(data["record"])) == data["sha256"], "checksum")
    return data["record"]


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "oversized file")
    data = json.loads(raw)
    need(wire(data) + b"\n" == raw, "canonical JSON")
    unseal(data)
    return data


def save(path, data):
    raw = wire(data) + b"\n"
    need(len(raw) < LIMIT, "record size")
    with path.open("xb") as out:
        out.write(raw)
    print(path.name, data["sha256"], len(raw), "bytes")


def seeds(pins):
    result = []
    index = 0
    raw = wire(pins)
    while len(result) < 2:
        key = f"{FORMAT}/seed/{index}/".encode("ascii")
        # Above the old six- and seven-digit seeds, within the 31-bit contract.
        value = 10_000_000 + int(digest(key+raw), 16) % (2**31 - 10_000_000)
        if value not in result:
            result.append(value)
        index += 1
    return result


def manifest(held=None):
    root = held or HERE
    need(root.is_dir(), "expected a directory with CODE/workload.py")
    apps = {}
    for code in CODES:
        path = root / code / "workload.py"
        apps[code] = digest(path.read_bytes()) if path.is_file() else None
    need(any(apps.values()), "no applications")
    pins = {k: digest((HERE / k).read_bytes()) for k in (*SOURCES, *PRIOR.values())}
    return seal(dict(format=FORMAT, sources=pins, applications=apps, seeds=seeds(apps)))


def locked():
    source = read(HERE / "sources.json")
    need(wire(manifest()) == wire(source), "changed source, enrollment or seeds")
    return source


def batch(spec):
    need(type(spec) is str and re.fullmatch("[1-9][0-9]?/(1|9|11)", spec), "batch I/1, I/9 or I/11")
    i, n = map(int, spec.split("/"))
    need(i <= n, "batch number")
    return CODES[(i-1)*99//n:i*99//n]


def runtime():
    need(sys.implementation.name == "cpython" and not sys.flags.ignore_environment and
         os.environ.get("PYTHONHASHSEED") == HASH_SEED and gc.isenabled() and
         getattr(sys, "_is_gil_enabled", lambda: True)(), "regular CPython with GC and PYTHONHASHSEED=280173")
    return dict(python=platform.python_version(), os=platform.system(), arch=platform.machine(),
                hashseed=HASH_SEED)


def version(env):
    need(type(env) is dict and set(env) == {"python", "os", "arch", "hashseed"} and
         env["hashseed"] == HASH_SEED and env["os"] == "Darwin" and env["arch"] == "arm64"
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "recorded build")
    return env["python"].rsplit(".", 1)[0]


def schedule(key):
    """Two distinct balanced six-row squares plus an excluded warmup."""
    def order(tag, item):
        return digest(f"{key}/{tag}/{item}".encode("ascii"))

    labels = sorted(range(6), key=lambda x: order("methods", x))
    rows = []
    for offset in range(6):
        row = [(v+offset) % 6 for v in (0, 1, 5, 2, 4, 3)]
        for values in (row, [1-v if v < 2 else v for v in row]):
            rows.append("".join(str(labels[i]) for i in values))
    return ["012345", *sorted(rows, key=lambda x: order("order", x))]


def problem(where, exc):
    message = str(exc) if type(exc) is ContractError else type(exc).__name__
    return where + "-" + re.sub("[^a-zA-Z0-9_]", "-", message)[:56]


def load(path, pin, name):
    raw = path.read_bytes()
    need(digest(raw) == pin, "changed source at import")
    try:
        spec = util.spec_from_file_location("_placement_" + name, path)
        module = util.module_from_spec(spec)
        sys.modules[spec.name] = module
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as exc:
        return None, problem("import", exc)
    return module, None


def bind(code, app, lock):
    modules = {"app": (app, None)}
    for key, relative in PRIOR.items():
        modules[key] = load(HERE / relative, lock["sources"][relative], key + "_" + code)
    functions, issues = {}, {}
    for method, (module, attr) in BINDINGS.items():
        source, error = modules[module]
        if error:
            issues[method] = error + "@0"
            continue
        try:
            fn = getattr(source, attr)
            need(callable(fn), "method")
            functions[method] = fn
        except (Exception, SystemExit) as exc:
            issues[method] = problem("api", exc) + "@0"
    return functions, issues


def run_job(key, payload, functions, issues, *, full, tick):
    try:
        source, size = validate(payload)
        answer, work = oracle(payload)
        output, length = literal(answer)
    except (Exception, SystemExit) as exc:
        return dict(error=problem("reference", exc))
    order = schedule(key)
    saved, times, errors = [], {m: [] for m in METHODS}, issues.copy()
    for step, row in enumerate(order if full else order[:1]):
        for digit in row:
            method = METHODS[int(digit)]
            if method in errors:
                continue
            arg = copy_input(payload, {})
            fn = functions[method]
            if tick is not None:
                gc.collect(0)
                start = tick()
            try:
                result = fn(arg)
            except (Exception, SystemExit) as exc:
                errors[method] = f"{problem('call', exc)}@{step}"
                need(arg == payload, "input changed during exception")
                del arg
                continue
            if tick is not None:
                elapsed = tick() - start
                need(type(elapsed) is int and 0 < elapsed < 2**63, "clock reading")
            need(arg == payload, "changed input")
            del arg
            mismatch = failure(result, answer)
            if mismatch:
                errors[method] = f"{mismatch}@{step}"
            else:
                saved.append(result)
                if tick is not None:
                    times[method].append(elapsed)
            del result
    need(literal(payload) == (source, size), "source mutation")
    need(all(result == answer for result in saved), "changed saved reply")
    row = dict(input=source, input_bytes=size, output=output, output_bytes=length, work=work,
               order=order, errors=errors)
    if tick is not None:
        row["ns"] = times
    return row


def evaluate(code, lock, *, visible=False, full=False, tick=None):
    need(tick is None or full, "timing requires full schedule")
    pin = lock["applications"][code]
    if pin is None:
        return dict(error="missing-application")
    app, error = load(HERE/code/"workload.py", pin, "workload_" + code)
    if error:
        return dict(error=error)
    try:
        label = app.label()
        need(type(label) is str and len(label) <= 100 and
             re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", label) and label == app.label(), "label")
    except (Exception, SystemExit) as exc:
        return dict(error=problem("label", exc))
    functions, issues = bind(code, app, lock)
    test_seeds = (1, 2) if visible else lock["seeds"]
    jobs = {}
    for seed in test_seeds:
        try:
            both = (app.cases(seed), app.cases(seed))
            for cases in both:
                need(type(cases) is dict and set(cases) == set(KINDS)
                     and all(type(k) is str for k in cases), "case names")
        except (Exception, SystemExit) as exc:
            for kind in KINDS:
                jobs[f"{code}/{kind}/{seed}"] = dict(error=problem("cases", exc))
            continue
        for kind in KINDS:
            key = f"{code}/{kind}/{seed}"
            try:
                first, second = both[0][kind], both[1][kind]
                validate(first)
                validate(second)
                need(first == second, "generation changed")
            except (Exception, SystemExit) as exc:
                jobs[key] = dict(error=problem("input", exc))
                continue
            jobs[key] = run_job(key, first, functions, issues, full=full, tick=tick)
    for kind in KINDS:
        left, right = (jobs[f"{code}/{kind}/{s}"] for s in test_seeds)
        if "input" in left and left["input"] == right.get("input"):
            left["error"] = right["error"] = "identical-seeds"
    return dict(label=label, jobs=jobs)


def problems(item):
    if "error" in item:
        return [item["error"]]
    issues = []
    for key, row in item["jobs"].items():
        if "error" in row:
            issues.append(key + "=" + row["error"])
        for name, error in row.get("errors", {}).items():
            issues.append(f"{key}/{name}={error}")
    return sorted(issues)


def record(frozen, group, env, tick):
    version(env)
    codes = batch(group)
    programs = {c: evaluate(c, frozen["record"], full=True, tick=tick) for c in codes}
    return seal(dict(format=FORMAT, lock=frozen["sha256"], runtime=env, batch=group,
                     sequence=list(codes), programs=programs))


def strip(program):
    """Check exact timing prefixes. Return all non-clock evidence and a replay flag."""
    item = deepcopy(program)
    late = False
    for key, row in item.get("jobs", {}).items():
        if "order" not in row:
            continue
        ns = row.pop("ns")
        need(set(ns) == set(METHODS), "timing keys")
        for method, values in ns.items():
            error = row["errors"].get(method)
            n = int(error.rsplit("@", 1)[-1]) if error else 13
            need(type(values) is list and len(values) == n <= 13 and
                 all(type(v) is int and 0 < v < 2**63 for v in values), "invalid time prefix " + key)
            late |= bool(error and n)
    return item, late


def verify(data, frozen, replay=False):
    body = unseal(data)
    need(set(body) == {"format", "lock", "runtime", "batch", "sequence", "programs"} and
         body["format"] == FORMAT and body["lock"] == frozen["sha256"], "header")
    version(body["runtime"])
    codes = batch(body["batch"])
    need(body["sequence"] == list(codes) and type(body["programs"]) is dict
         and set(body["programs"]) == set(codes), "record coverage")
    for code in codes:
        item, late = strip(body["programs"][code])
        expected = evaluate(code, frozen["record"], full=replay or late)
        need(wire(item) == wire(expected), "replay disagreement " + code)
    return body


def show(programs):
    count = 0
    for code, item in programs.items():
        bad = problems(item)
        if bad:
            count += 1
            print(code, ", ".join(bad), file=sys.stderr)
    print(len(programs), "applications,", count, "with issues")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", choices=(*CODES, "all"), nargs="?", const="all")
    mode.add_argument("--measure", action="store_true")
    for action in ("verify", "replay"):
        mode.add_argument("--" + action, type=Path, nargs="+")
    parser.add_argument("--held-directory", type=Path)
    parser.add_argument("--batch", metavar="I/N")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != args.measure or (args.held_directory and not args.freeze):
        parser.error("enable checks, --out only for measurement, --held-directory only for enrollment")
    if args.batch and not args.measure and args.check != "all":
        parser.error("--batch applies to --measure or --check all")
    if args.freeze:
        frozen = manifest(args.held_directory)
        save(HERE / "sources.json", frozen)
        print("Transfer seeds", *frozen["record"]["seeds"])
        return
    frozen = locked()
    if args.measure:
        from time import perf_counter_ns
        if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
            parser.error("choose a new output file")
        data = record(frozen, args.batch or "1/1", runtime(), perf_counter_ns)
        need(wire(locked()) == wire(frozen), "changed inputs")
        save(args.out, data)
        show(data["record"]["programs"])
    elif args.check:
        codes = batch(args.batch or "1/1") if args.check == "all" else (args.check,)
        issues = show({c: evaluate(c, frozen["record"], visible=True) for c in codes})
    else:
        for path in args.verify or args.replay:
            data = read(path)
            verify(data, frozen, replay=bool(args.replay))
            print(path.name, data["sha256"], "verified")
    need(wire(locked()) == wire(frozen), "changed inputs")
    if args.check and issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
