"""Freeze and replay complete comparisons of the 99 redesigns."""
import argparse
from copy import deepcopy
import gc
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate as e
from evaluate import need

CODES = tuple(("" if i < 26 else chr(64 + i//26)) + chr(65 + i%26) for i in range(99))
FORMAT = "improvements-1"
LIMIT = 3_000_000
HASH_SEED = "280173"
SOURCES = ("PLAN.md", "evaluate.py", "trial.py", "tables.py", "check.py")


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def seal(body):
    return dict(record=body, sha256=e.digest(wire(body)))


def unseal(data):
    need(type(data) is dict and set(data) == {"record", "sha256"} and
         data["sha256"] == e.digest(wire(data["record"])), "checksum")
    return data["record"]


def unique(pairs):
    value = dict(pairs)
    need(len(value) == len(pairs), "duplicate key")
    return value


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "record size")
    return json.loads(raw, object_pairs_hook=unique)


def save(path, data):
    raw = wire(data) + b"\n"
    need(len(raw) < LIMIT, "record size")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, data["sha256"], len(raw), "bytes")


def paths(code, held=None):
    return dict(program=HERE.parent / "programs" / code / "trial.py",
                rival=HERE.parent / "challenge" / code / "competitor.py",
                application=HERE.parent / "outsiders" / code / "workloads.py",
                redesign=(held or HERE) / code / "improved.py")


def seeds(pins):
    values, i = [], 0
    raw = wire(pins)
    while len(values) < 4:
        prefix = f"{FORMAT}/seed/{i}/".encode("ascii")
        candidate = 100_000 + int(e.digest(prefix + raw), 16) % 900_000
        if candidate not in (*values, 361091, 724763, 582461, 917533):
            values.append(candidate)
        i += 1
    return dict(original=values[:2], transfer=values[2:])


def manifest(held=None):
    if held is not None:
        need(held.is_dir(), "expected directory of redesigns")
    pins = {c: {role: e.digest(p.read_bytes()) if p.is_file() else None
                for role, p in paths(c, held).items()} for c in CODES}
    for role in ("program", "rival", "application", "redesign"):
        need(any(row[role] for row in pins.values()), "empty enrollment for " + role)
    sources = {name: e.digest((HERE / name).read_bytes()) for name in SOURCES}
    return seal(dict(format=FORMAT, pins=pins, sources=sources, seeds=seeds(pins)))


def locked():
    frozen = read(HERE / "sources.json")
    need(wire(frozen) == wire(manifest()), "changed manifest or sources")
    return frozen


def batch(group):
    need(type(group) is str and re.fullmatch("[1-9][0-9]?/(9|11)", group), "batch i/9 or i/11")
    i, n = map(int, group.split("/"))
    need(i <= n, "unknown batch")
    return CODES[(i-1)*99//n:i*99//n]


def environment():
    need(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED and
         sys.implementation.name == "cpython" and gc.isenabled() and
         getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular CPython with GC enabled and PYTHONHASHSEED=280173")
    return dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=HASH_SEED)


def build(env):
    need(type(env) is dict and set(env) == {"os", "machine", "hash_seed", "python"}
         and env["os"] == "Darwin" and env["machine"] == "arm64" and env["hash_seed"] == HASH_SEED
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "recording platform")
    return env["python"].rsplit(".", 1)[0]


def load(code, pins):
    modules, problems = {}, {}
    for role, path in paths(code).items():
        if pins[role] is None:
            problems[role] = "missing-" + role
            continue
        raw = path.read_bytes()
        need(e.digest(raw) == pins[role], "import drift")
        name = f"_improvements_{code}_{role}"
        try:
            spec = util.spec_from_file_location(name, path)
            module = util.module_from_spec(spec)
            sys.modules[name] = module
            exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
            modules[role] = module
        except (Exception, SystemExit) as exc:
            problems[role] = e.reason("import-" + role, exc)
    return modules, problems


def target(code, lock, *, visible=False, full=False, tick=None):
    modules, missing = load(code, lock["pins"][code])
    result = {}
    for stage in e.STAGES:
        values = (1, 2) if visible else lock["seeds"][stage]
        result[stage] = e.evaluate(code, stage, modules, missing, values, tick=tick, full=full)
    return result


def diagnose(code, stages):
    bad = False
    for stage, result in stages.items():
        issues = e.issues(result)
        details = issues + result.get("warnings", [])
        if details:
            print(code, stage, ", ".join(details), file=sys.stderr)
        bad |= bool(issues)
    return bad


def record(group, frozen, env, tick):
    build(env)
    codes = batch(group)
    programs = {c: target(c, frozen["record"], full=True, tick=tick) for c in codes}
    return seal(dict(format=FORMAT, manifest=frozen["sha256"], runtime=env,
                     batch=group, sequence=list(codes), programs=programs))


def strip(stages):
    """Validate even partial times. Return the untimed evidence and late failure flag."""
    other = deepcopy(stages)
    late = False
    for stage, item in other.items():
        names = e.METHODS[stage]
        for key, job in item.get("jobs", {}).items():
            if "error" in job:
                continue
            ns = job.pop("ns")
            need(type(ns) is dict and set(ns) == set(names), "method coverage " + key)
            steps = len(job["order"])
            for name in names:
                values = ns[name]
                problem = job["errors"].get(name)
                count = steps if problem is None else int(problem.rsplit("@", 1)[-1])
                need(type(values) is list and len(values) == count <= steps and
                     all(type(x) is int and 0 < x < 2**63 for x in values), "invalid times " + key)
                late |= bool(problem and count)
    return other, late


def verify(data, frozen, replay=False):
    value = unseal(data)
    need(set(value) == {"format", "manifest", "runtime", "batch", "sequence", "programs"} and
         value["format"] == FORMAT and value["manifest"] == frozen["sha256"], "header")
    build(value["runtime"])
    codes = batch(value["batch"])
    need(value["sequence"] == list(codes) and type(value["programs"]) is dict and
         set(value["programs"]) == set(codes), "coverage")
    for code in codes:
        evidence, late = strip(value["programs"][code])
        expected = target(code, frozen["record"], full=replay or late)
        need(wire(evidence) == wire(expected), "replay disagreement " + code)
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", choices=(*CODES, "all"), nargs="?", const="all")
    mode.add_argument("--measure", action="store_true")
    for op in ("verify", "replay"):
        mode.add_argument("--" + op, type=Path, nargs="+")
    p.add_argument("--batch", metavar="I/N")
    p.add_argument("--out", type=Path)
    p.add_argument("--held-directory", type=Path)
    args = p.parse_args()
    if not __debug__ or bool(args.out) != args.measure or (args.held_directory and not args.freeze):
        p.error("enable checks, --out only with --measure, --held-directory only with --freeze")
    if (args.measure and not args.batch) or (args.batch and not args.measure and args.check != "all"):
        p.error("use --batch i/9 or i/11 with --measure or --check all")
    if args.freeze:
        frozen = manifest(args.held_directory)
        save(HERE / "sources.json", frozen)
        print(frozen["record"]["seeds"])
        return
    frozen = locked()
    if args.check:
        codes = batch(args.batch) if args.batch else (CODES if args.check == "all" else (args.check,))
        failures = sum(diagnose(c, target(c, frozen["record"], visible=True)) for c in codes)
        print(len(codes), "targets,", failures, "with issues")
    elif args.measure:
        from time import perf_counter_ns
        if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
            p.error("use a new file in an existing directory")
        data = record(args.batch, frozen, environment(), perf_counter_ns)
        need(wire(locked()) == wire(frozen), "changed inputs")
        save(args.out, data)
        for code, item in data["record"]["programs"].items():
            diagnose(code, item)
    else:
        for path in args.verify or args.replay:
            data = read(path)
            verify(data, frozen, replay=bool(args.replay))
            print(path.name, data["sha256"], "verified")
    need(wire(locked()) == wire(frozen), "changed inputs")
    if args.check and failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
