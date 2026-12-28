"""Fixed portability trial for two frozen optimizers on independent applications."""

import argparse
from collections import Counter
from functools import cache, partial
import gc
from hashlib import sha256
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SCHEMA = "portability-v1"
SEEDS = (930311, 149213)
HASH_SEED = "280173"
KINDS = ("ordinary", "adverse")
METHODS = ("Direct", "Simple", "General", "Special")
LETTERS = tuple((chr(64 + (i-1)//26) if i > 26 else "") + chr(65 + (i-1)%26)
                for i in range(1, 100))
FAMILY = {k: "READ" if i % 2 else "FIND" for i, k in enumerate(LETTERS, 1)}
PINS = {
    "../trial.py": "6cdc7fb8efd3f4807f92a9f4c89cb854f15806e6b0fde6f28d31a7be5227578c",
    "../ideas/CL/experiment.py": "da6fdf5e0ea213ee5f3c6682c6fd2b1749406c4fe41e90e8cbc28fde5a53ea01",
    "../ideas/CE/experiment.py": "60acd43aa7277f30ddb5bded08978672239edac1bb2ea4585897dd144788d36e",
}
LIMIT = 4_000_000


def need(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(blob):
    return sha256(blob).hexdigest()


def seal(value):
    return dict(record=value, sha256=digest(wire(value)))


def unseal(envelope):
    need(type(envelope) is dict and set(envelope) == {"record", "sha256"}
         and envelope["sha256"] == digest(wire(envelope["record"])), "record checksum")
    return envelope["record"]


def unique(pairs):
    value = dict(pairs)
    need(len(pairs) == len(value), "duplicate JSON keys")
    return value


def read(path):
    raw = path.read_bytes()
    need(len(raw) <= LIMIT, "record too large")
    return json.loads(raw, object_pairs_hook=unique)


def save(path, value):
    raw = wire(value) + b"\n"
    need(len(raw) <= LIMIT, "record too large")
    with path.open("xb") as output:
        output.write(raw)


def sources():
    for name, pin in PINS.items():
        need(digest((HERE / name).read_bytes()) == pin, "changed original " + name)
    return {**PINS, **{name: digest((HERE / name).read_bytes())
                       for name in ("trial.py", "PLAN.md", "check.py", "tables.py")}}


def freeze(directory, exclusions):
    omit = {}
    for arg in exclusions:
        code, sep, reason = arg.partition("=")
        need(code in FAMILY and code not in omit and sep and re.fullmatch("[a-z][a-z0-9-]{0,47}", reason),
             "use one CODE=lowercase-reason per rejection")
        omit[code] = reason
    entries = {}
    for code in LETTERS:
        path = directory / code / "workload.py"
        pin = digest(path.read_bytes()) if path.exists() else None
        status = "rejected" if code in omit else "included" if pin else "missing"
        entries[code] = dict(interface=FAMILY[code], sha256=pin, status=status, reason=omit.get(code))
    return seal(dict(schema=SCHEMA, sources=sources(), entries=entries))


def enrollment(envelope):
    data = unseal(envelope)
    need(set(data) == {"schema", "sources", "entries"} and data["schema"] == SCHEMA
         and data["sources"] == sources(), "driver or optimizer changed")
    entries = data["entries"]
    need(type(entries) is dict and set(entries) == set(LETTERS), "assignment inventory")
    for code in LETTERS:
        item = entries[code]
        need(set(item) == {"interface", "status", "reason", "sha256"}
             and item["interface"] == FAMILY[code], code + " interface")
        pin, status, reason = item["sha256"], item["status"], item["reason"]
        need(pin is None or re.fullmatch("[0-9a-f]{64}", pin), code + " source hash")
        if status == "included":
            need(reason is None and digest((HERE / code / "workload.py").read_bytes()) == pin,
                 code + " missing or changed workload")
        elif status == "rejected":
            need(re.fullmatch("[a-z][a-z0-9-]{0,47}", reason), code + " rejection")
        else:
            need(status == "missing" and reason is None and pin is None, code + " enrollment")
    return [k for k in LETTERS if entries[k]["status"] == "included"]


def load(relative, pin):
    """Compile the checked bytes, avoiding a stale bytecode cache."""
    path = HERE / relative
    src = path.read_bytes()
    need(digest(src) == pin, "changed module " + relative)
    name = "_port_" + relative.replace("/", "_").replace(".", "_")
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(src, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def optimizers():
    cl, ce = "../ideas/CL/experiment.py", "../ideas/CE/experiment.py"
    return {"READ": load(cl, PINS[cl]).Reuse, "FIND": load(ce, PINS[ce]).TwoTouch}


def fresh(payload):
    rows, requests = payload
    # tuple(existing_tuple) may return the same object, with an existing hash.
    return tuple(tuple(list(row)) for row in rows), tuple(list(requests))


def direct_read(fn, rows, requests):
    return tuple(map(fn, rows))


def whole(fn, rows, requests):
    return tuple(map(cache(fn), rows))


def direct_find(fn, rows, requests):
    result = []
    for wanted in requests:
        for i, row in enumerate(rows):
            if fn(row) == wanted:
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def eager(fn, rows, requests):
    table = {}
    for i, row in enumerate(rows):
        table.setdefault(fn(row), i)
    return tuple(table.get(k, -1) for k in requests)


def methods(kind, mod, factory):
    if kind == "READ":
        fn = mod.compute
        direct, simple = direct_read, whole

        def general(rows, requests):
            return tuple(map(factory(fn), rows))
    else:
        fn = mod.project
        direct, simple = direct_find, eager

        def general(rows, requests):
            return tuple(map(factory(rows, fn).find, requests))
    return dict(Direct=partial(direct, fn), Simple=partial(simple, fn),
                General=general, Special=mod.special)


def inputs(kind, payload):
    need(type(payload) is tuple and len(payload) == 2, "expected (rows, requests)")
    rows, req = payload
    need(type(rows) is type(req) is tuple and rows and type(rows[0]) is tuple, "tuple inputs")
    n, width = len(rows), len(rows[0])
    need(3 <= width <= 20 and all(type(r) is tuple and len(r) == width and
         all(type(v) is int and -(1 << 30) <= v < 1 << 30 for v in r) for r in rows),
         "row shape or integer bounds")
    if kind == "READ":
        need(128 <= n <= 768 and not req, "READ dimensions")
    else:
        need(256 <= n <= 2048 and 12 <= len(req) <= 96 and n*len(req) <= 120000
             and all(type(v) is int for v in req) and len(set(req)) >= 2, "FIND dimensions")
    return dict(rows=n, width=width, requests=len(req), input=digest(ascii(payload).encode("ascii")))


def stamp(kind, answer, n):
    need(type(answer) is tuple and len(answer) == n, "answer shape")
    for v in answer:
        need(type(v) is int or (kind == "READ" and type(v) is tuple and 2 <= len(v) <= 6
             and all(type(i) is int for i in v)), "answer type")
    return ascii(answer).encode("ascii")


class Indexed:
    """Spot-check that READ can run using only plain integer indexing."""
    __slots__ = ("row",)
    __iter__ = None
    __hash__ = None

    def __init__(self, row):
        self.row = row

    def __getitem__(self, key):
        need(type(key) is int, "READ needs a plain integer index")
        return self.row[key]

    def __bool__(self):
        raise TypeError("READ cannot test a row as a whole")

    def __eq__(self, other):
        raise TypeError("READ cannot compare whole rows")


def prepare(kind, mod, factory, payload):
    info = inputs(kind, payload)
    rows, req = fresh(payload)
    calls = 0
    fn = mod.compute if kind == "READ" else mod.project

    def counted(row):
        nonlocal calls
        calls += 1
        return fn(row)

    if kind == "READ":
        expected = tuple(fn(r) for r in rows)
        target = stamp(kind, expected, len(rows))
        need(stamp(kind, tuple(fn(Indexed(r)) for r in rows), len(rows)) == target, "READ access")
        detail = Counter()
        general = tuple(map(factory(counted, detail), rows))
        direct_calls, simple_calls = len(rows), len(set(rows))
        need(calls == detail["wide"] + detail["bypass"] + detail["stores"], "READ counter mismatch")
        info.update(wide=detail["wide"], bypass=detail["bypass"])
    else:
        keys = tuple(map(fn, rows))
        need(all(type(x) is int for x in keys) and len(set(keys)) < len(keys), "FIND keys")
        first = {}
        for i in reversed(range(len(keys))):
            first[keys[i]] = i
        expected = tuple(first.get(v, -1) for v in req)
        need(-1 in expected, "FIND needs a missing request")
        target = stamp(kind, expected, len(req))
        general = tuple(map(factory(rows, counted).find, req))
        direct_calls = sum(len(rows) if i == -1 else i + 1 for i in expected)
        simple_calls = len(rows)
        need(calls <= 2 * len(rows), "FIND visited a row too often in aggregate")
    need(stamp(kind, general, len(expected)) == target, "instrumented optimizer disagreement")
    info.update(output=digest(target), direct_calls=direct_calls, simple_calls=simple_calls,
                general_calls=calls)
    return info, target


def orders(key):
    warm = sorted(METHODS, key=lambda m: digest(f"{key}/{m}".encode("ascii")))
    rows = [warm]
    for block in range(2):
        starts = sorted(range(4), key=lambda i: digest(f"{key}/{block}/{i}".encode("ascii")))
        rows.extend([METHODS[(i+d) % 4] for d in (0, 1, 3, 2)] for i in starts)
    return rows


def exercise(key, kind, builds, payload, target, timed):
    n = len(payload[0 if kind == "READ" else 1])
    schedule = orders(key)
    costs = {m: [] for m in METHODS}
    warm = {}
    for index, row in enumerate(schedule if timed else [METHODS]):
        for name in row:
            run = builds[name]
            rows, req = fresh(payload)
            if timed:
                gc.collect(0)
                start = perf_counter_ns()
                result = run(rows, req)
                elapsed = perf_counter_ns() - start
                need(elapsed > 0, "clock resolution")
                if index:
                    costs[name].append(elapsed)
                else:
                    warm[name] = elapsed
            else:
                result = run(rows, req)
            need(stamp(kind, result, n) == target, f"{key} {name} wrong answer")
            del rows, req, result
    return dict(order=schedule, ns=costs, warmup_ns=warm) if timed else {}


def program(code, entry, factory, action):
    src = load(code + "/workload.py", entry["sha256"])
    kind = FAMILY[code]
    builds = methods(kind, src, factory)
    results, seen = {}, {}
    for seed in SEEDS:
        jobs = src.cases(seed)
        need(type(jobs) is dict and tuple(jobs) == KINDS, "ordinary then adverse")
        width = None
        for label, payload in jobs.items():
            key = f"{code}/{label}/{seed}"
            info, target = prepare(kind, src, factory, payload)
            need(width is None or info["width"] == width, "inconsistent row width")
            width = info["width"]
            need(info["input"] != seen.get(label), label + " same input on both seeds")
            seen[label] = info["input"]
            if action != "verify":
                info.update(exercise(key, kind, builds, payload, target, action == "measure"))
            results[key] = info
    return results


def environment():
    need(os.environ.get("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
         "use PYTHONHASHSEED=280173 without -I or -E")
    need(sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)()
         and gc.isenabled(), "use regular GIL CPython with collection enabled")
    return dict(python=platform.python_version(), os=platform.system(),
                machine=platform.machine(), hash_seed=HASH_SEED)


def check_env(env):
    need(type(env) is dict and set(env) == {"python", "os", "machine", "hash_seed"}
         and env["hash_seed"] == HASH_SEED and re.fullmatch(r"3\.(13|15)\.\d+", env["python"])
         and all(type(x) is str and re.fullmatch(r"[A-Za-z0-9_.-]+", x) for x in env.values()),
         "expected CPython 3.13 or 3.15")


def times(key, row):
    need(row["order"] == orders(key), key + " schedule")
    warm, raw = row["warmup_ns"], row["ns"]
    need(type(warm) is type(raw) is dict and set(warm) == set(raw) == set(METHODS), key + " labels")
    for m in METHODS:
        need(type(raw[m]) is list and len(raw[m]) == 8
             and all(type(x) is int and x > 0 for x in [warm[m], *raw[m]]), (key, m, "clocks"))


def collect(manifest, timed):
    codes = enrollment(manifest)
    need(codes, "no included applications")
    env = environment() if timed else None
    if timed:
        check_env(env)
    entries = unseal(manifest)["entries"]
    factories = optimizers()
    cases, failures = {}, []
    for code in codes:
        try:
            data = program(code, entries[code], factories[FAMILY[code]], "measure" if timed else "check")
            if timed:
                for key, row in data.items():
                    times(key, row)
            cases.update(data)
            print(code, "passed", file=sys.stderr, flush=True)
        except Exception as exc:
            if timed:
                raise RuntimeError(f"aborting at {code}: {exc}") from exc
            failures.append(code)
            print(code, type(exc).__name__, str(exc)[:300], file=sys.stderr, flush=True)
    need(not failures, "failed applications " + ", ".join(failures))
    need(codes == enrollment(manifest), "enrollment changed")
    return seal(dict(schema=SCHEMA, manifest=manifest, runtime=env, seeds=list(SEEDS),
                     sequence=list(cases), cases=cases)) if timed else None


def verify(data, manifest, replay=False):
    r = unseal(data)
    need(type(r) is dict and set(r) == {"schema", "manifest", "runtime", "seeds", "sequence", "cases"}
         and r["schema"] == SCHEMA and wire(r["seeds"]) == wire(list(SEEDS))
         and wire(r["manifest"]) == wire(manifest), "header")
    check_env(r["runtime"])
    codes = enrollment(manifest)
    entries = unseal(manifest)["entries"]
    jobs = r["cases"]
    need(codes and type(jobs) is dict and len(jobs) == 4*len(codes), "job inventory")
    factories = optimizers()
    names = []
    for code in codes:
        expected = program(code, entries[code], factories[FAMILY[code]], "replay" if replay else "verify")
        for key, fields in expected.items():
            row = jobs[key]
            need(type(row) is dict and set(row) == set(fields) | {"order", "ns", "warmup_ns"}
                 and wire({k: row[k] for k in fields}) == wire(fields), key + " evidence")
            times(key, row)
            names.append(key)
    need(names == r["sequence"], "job sequence")
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--" + name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--" + name, type=Path, nargs="+", metavar="FILE")
    parser.add_argument("--manifest", type=Path, default=HERE / "sources.json")
    parser.add_argument("--held-directory", type=Path, help="hash-only workload root during freeze")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=reason")
    parser.add_argument("--out", type=Path, metavar="NEW.json")
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != args.measure:
        parser.error("enable checks and use --out only for --measure")
    if (args.held_directory or args.reject) and not args.freeze:
        parser.error("--held-directory and --reject apply only to --freeze")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new output path in an existing directory")
    try:
        if args.freeze:
            directory = args.held_directory or HERE
            need(directory.is_dir(), "missing workload directory")
            manifest = freeze(directory, args.reject)
            save(args.manifest, manifest)
            print(manifest["sha256"], Counter(i["status"] for i in unseal(manifest)["entries"].values()))
            return
        manifest = read(args.manifest)
        if args.check or args.measure:
            result = collect(manifest, args.measure)
            need(wire(read(args.manifest)) == wire(manifest), "changed manifest")
            if args.measure:
                verify(result, manifest)
                save(args.out, result)
                print(result["sha256"])
            return
        for path in args.verify or args.replay:
            record = verify(read(path), manifest, replay=bool(args.replay))
            print(path.name, len(record["cases"]), "jobs verified")
    except (ValueError, TypeError, KeyError, IndexError, RuntimeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
