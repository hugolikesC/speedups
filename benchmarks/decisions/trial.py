"""Freeze, select one policy on development only, then run a separate application panel."""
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
import controls
import development
import engine as e
from guards import need, policy as guard

FORMAT = "decisions-1"
PHASES = ("development", "transfer")
HASH_SEED = "280173"
LIMIT = 3_800_000
SOURCES = ("PLAN.md", "trial.py", "tables.py", "check.py", "controls.py", "guards.py",
           "engine.py", "development.py")


def wire(data):
    return json.dumps(data, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def seal(body):
    return {"record": body, "sha256": e.digest(wire(body))}


def unseal(value):
    need(type(value) is dict and set(value) == {"record", "sha256"} and
         e.digest(wire(value["record"])) == value["sha256"], "checksum")
    return value["record"]


def unique(items):
    result = dict(items)
    need(len(result) == len(items), "duplicate JSON key")
    return result


def read(path):
    content = path.read_bytes()
    need(len(content) < LIMIT, "record size")
    return json.loads(content, object_pairs_hook=unique)


def store(path, data):
    blob = wire(data) + b"\n"
    need(len(blob) < LIMIT, "record size")
    with path.open("xb") as f:
        f.write(blob)
    print(path.name, data["sha256"], len(blob), "bytes")


def pins(root, codes, name):
    def pin(path):
        return e.digest(path.read_bytes()) if path.is_file() else None
    return {code: pin(root / code / name) for code in codes}


def policy_lock():
    return seal(dict(format=FORMAT, kind="policies", seeds=e.DEV_SEEDS,
                     sources={k: e.digest((HERE / k).read_bytes()) for k in SOURCES},
                     pins=pins(HERE / "policies", e.POLICIES, "policy.py")))


def development_lock():
    data = read(HERE / "policies.json")
    need(wire(data) == wire(policy_lock()), "changed policy, driver, plan or pin")
    return data


def application_lock(root):
    hold = development_lock()
    need(root.is_dir(), "expected a root containing CODE/workload.py")
    hashes = pins(root, e.APPS, "workload.py")
    need(any(hashes.values()), "no applications found")
    return seal(dict(format=FORMAT, kind="applications", policies=hold["sha256"], pins=hashes))


def enrollment(hold):
    data = read(HERE / "applications.json")
    body = unseal(data)
    need(set(body) == {"format", "kind", "policies", "pins"} and body["format"] == FORMAT and
         body["kind"] == "applications" and body["policies"] == hold["sha256"] and
         set(body["pins"]) == set(e.APPS) and all(
             v is None or re.fullmatch("[a-f0-9]{64}", v) for v in body["pins"].values()), "enrollment")
    return data


def load(path, pin, symbol):
    src = path.read_bytes()
    need(e.digest(src) == pin, "source changed during import")
    spec = util.spec_from_file_location("_decisions_" + symbol, path)
    module = util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(src, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def environment():
    need(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED and
         sys.implementation.name == "cpython" and gc.isenabled() and
         getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular CPython with GC and PYTHONHASHSEED=280173")
    return dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=HASH_SEED)


def runtime(env, phase):
    need(type(env) is dict and set(env) == {"python", "os", "machine", "hash_seed"} and
         env["hash_seed"] == HASH_SEED and env["os"] == "Darwin" and env["machine"] == "arm64"
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "recorded platform")
    tag = env["python"].rsplit(".", 1)[0]
    need(phase == "transfer" or tag == "3.13", "development selection uses CPython 3.13")
    return tag


def make_methods(hold, choice):
    methods = controls.BASE.copy()
    blocked = {}
    names = (("Chosen", choice["winner"]),) if choice else tuple((x, x) for x in e.POLICIES)
    for name, code in names:
        pin = hold["record"]["pins"][code]
        methods[name] = None
        if pin is None:
            blocked[name] = "missing-policy@0"
            continue
        try:
            method = load(HERE / "policies" / code / "policy.py", pin, "policy_" + code).make
            guard(method)
        except (Exception, SystemExit) as exc:
            blocked[name] = f"guard-{e.reason(exc)}@0"
        else:
            methods[name] = method
    if choice:
        methods["Special"] = None
    return methods, blocked


def application(code, frozen, seeds, methods, blocked, full, tick):
    pin = frozen["record"]["pins"][code]
    if pin is None:
        return {"error": "missing-application"}
    try:
        app = load(HERE / "parameters" / code / "workload.py", pin, "app_" + code)
    except (Exception, SystemExit) as exc:
        return {"error": "import-" + e.reason(exc)}
    return e.evaluate(code, app, seeds, methods, blocked, full=full, tick=tick)


def collect(ctx, env, *, full=False, tick=None, visible=False):
    hold, frozen, lock = ctx
    choice = lock["record"] if lock is not None else None
    methods, blocked = make_methods(hold, choice)
    seeds = [1, 2] if visible else (choice["seeds"] if choice else list(e.DEV_SEEDS))
    if choice is None:
        value = e.evaluate("development", development, seeds, methods, blocked, full=full, tick=tick)
        programs = {"development": value}
    else:
        programs = {}
        for code in e.APPS:
            programs[code] = application(code, frozen, seeds, methods, blocked, full, tick)
    return dict(format=FORMAT, phase="transfer" if choice else "development",
                lock=(lock or hold)["sha256"], runtime=env, seeds=seeds, methods=list(methods),
                blocked=blocked, programs=programs)


def diagnostics(body):
    issues = dict(body["blocked"])
    for code, program in body["programs"].items():
        if "error" in program:
            issues[code] = program["error"]
            continue
        for key, job in program["jobs"].items():
            if "error" in job:
                issues[key] = job["error"]
            for name, why in job.get("errors", {}).items():
                if name not in body["blocked"]:
                    issues[f"{key}/{name}"] = why
    return issues


def describe(body):
    issues = diagnostics(body)
    for item, reason in sorted(issues.items()):
        print(item, reason, file=sys.stderr)
    print(body["phase"], len(body["programs"]), "panels,", len(issues), "issues")
    return bool(issues)


def strip(body):
    """Validate every recorded prefix, then return a copy without durations."""
    proof = deepcopy(body)
    methods = proof["methods"]
    for program in proof["programs"].values():
        for key, job in program.get("jobs", {}).items():
            if "order" not in job:
                continue
            ns = job.pop("ns")
            need(type(ns) is dict and set(ns) == set(methods), key + " method coverage")
            for name, values in ns.items():
                why = job["errors"].get(name)
                count = len(job["order"]) if why is None else int(why.rsplit("@", 1)[-1])
                need(type(values) is list and len(values) == count <= len(job["order"]) and
                     all(type(t) is int and 0 < t < 2**63 for t in values),
                     key + " invalid clock prefix " + name)
    return proof


def verify(data, ctx, *, replay=False):
    body = unseal(data)
    phase = "transfer" if ctx[2] else "development"
    runtime(body["runtime"], phase)
    need(body["phase"] == phase, "wrong phase")
    proof = strip(body)
    # A late failure must reproduce in its own position even on a quick verification.
    late = any("@" in s and not s.endswith("@0") for s in diagnostics(body).values())
    expected = collect(ctx, body["runtime"], full=replay or late)
    need(wire(proof) == wire(expected), "recomputed records or answers differ")
    return body


def development_jobs(body):
    jobs = body["programs"]["development"]["jobs"]
    expected = [f"development/{name}/{s}" for s in e.DEV_SEEDS for name in development.NAMES]
    need(set(jobs) == set(expected) and body["methods"] == list(e.DEV), "development coverage")
    need(all("error" not in job and not set(job["errors"]) & set(controls.BASE)
             for job in jobs.values()), "invalid development fixture or control")
    return [jobs[k] for k in expected]


def ranking(body):
    jobs = development_jobs(body)
    products = {}
    for code in e.POLICIES:
        if code in body["blocked"] or any(code in row["errors"] for row in jobs):
            continue
        value = 1
        for job in jobs:
            value *= e.twice(job, code)
        products[code] = value
    need(products, "no eligible development policy")
    # Stable sorting keeps spreadsheet order for exact ties.
    return sorted(products, key=products.get)


def choose(hold, frozen, dev):
    body = unseal(dev)
    runtime(body["runtime"], "development")
    need(body["lock"] == hold["sha256"] and body["phase"] == "development", "development lock")
    strip(body)
    winner = ranking(body)[0]
    need(hold["record"]["pins"][winner] is not None, "missing selected policy")
    decision = dict(format=FORMAT, policies=hold["sha256"], applications=frozen["sha256"],
                    development=dev["sha256"], winner=winner)
    seeds = []
    counter = 0
    while len(seeds) < 2:
        h = e.digest(f"decisions/parameter/{counter}/".encode("ascii") + wire(decision))
        x = 1 + int(h, 16) % (2**31 - 1)
        if x not in (*seeds, 1, 2, *e.DEV_SEEDS):
            seeds.append(x)
        counter += 1
    return seal(dict(decision, seeds=seeds))


def context(phase):
    hold = development_lock()
    if phase == "development":
        return hold, None, None
    need(phase == "transfer", "unknown phase")
    frozen = enrollment(hold)
    lock = read(HERE / "choice.json")
    decision = choose(hold, frozen, read(HERE / "development.json"))
    need(wire(lock) == wire(decision), "changed development selection")
    # First access to application sources after the hash-only enrollment and locked choice.
    need(wire(frozen) == wire(application_lock(HERE / "parameters")), "changed application files")
    return hold, frozen, lock


def check_again(ctx):
    current = context("transfer" if ctx[2] else "development")
    need(wire(ctx) == wire(current), "inputs changed during run")


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group(required=True)
    for action in ("freeze", "enroll", "choose"):
        mode.add_argument("--" + action, action="store_true")
    for action in ("check", "measure"):
        mode.add_argument("--" + action, choices=PHASES)
    for action in ("verify", "replay"):
        mode.add_argument("--" + action, type=Path, nargs="+")
    p.add_argument("--held-directory", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if not __debug__ or bool(args.measure) != bool(args.out) or (args.held_directory and not args.enroll):
        p.error("enable checks, --out only for measurement, --held-directory only for enrollment")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        p.error("choose a new file in an existing directory")
    if args.freeze:
        lock = policy_lock()
        need(any(lock["record"]["pins"].values()), "no policies")
        store(HERE / "policies.json", lock)
    elif args.enroll:
        lock = application_lock(args.held_directory or HERE / "parameters")
        store(HERE / "applications.json", lock)
    elif args.choose:
        ctx = context("development")
        frozen = enrollment(ctx[0])
        dev = read(HERE / "development.json")
        verify(dev, ctx, replay=True)
        check_again(ctx)
        lock = choose(ctx[0], frozen, dev)
        store(HERE / "choice.json", lock)
        print("Selected", lock["record"]["winner"], "seeds", *lock["record"]["seeds"])
    elif args.check or args.measure:
        phase = args.check or args.measure
        ctx = context(phase)
        if args.check:
            body = collect(ctx, None, visible=True)
            check_again(ctx)
            if describe(body):
                raise SystemExit(1)
        else:
            from time import perf_counter_ns
            env = environment()
            runtime(env, phase)
            body = collect(ctx, env, full=True, tick=perf_counter_ns)
            check_again(ctx)
            strip(body)
            store(args.out, seal(body))
            describe(body)
    else:
        for path in args.verify or args.replay:
            data = read(path)
            ctx = context(unseal(data)["phase"])
            verify(data, ctx, replay=bool(args.replay))
            check_again(ctx)
            print(path.name, data["sha256"], "verified")


if __name__ == "__main__":
    main()
