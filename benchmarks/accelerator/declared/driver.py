"""Test declarations, then compare complete streams from pinned sources."""
import argparse
from contextlib import contextmanager
import gc
from hashlib import sha256
from importlib import import_module, util
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PIN = "940c2f9eafeca5cba0f15d1fde9f8440626867d4"
VERSION = "declared-table-1"
SEEDS = (122692939, 73450921)
TRAFFIC = ("ordinary", "adverse")
JOBS = tuple((seed, kind) for seed in SEEDS for kind in TRAFFIC)
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
FAMILY = {c: ("PLAIN", "WATCH", "RANK")[i % 3] for i, c in enumerate(CODES)}
BUILDS = ("313", "315")
HASH = "280173"
METHODS = ("Direct", "Across", "Special", "Program", "Native", "Table")
BASE = "benchmarks/accelerator/"
PACKAGE = ("__init__.py", "accelerator.py", "_integers.py", "_table.py", "_extensions.py",
           "fastprogram.py", "_native_build.py", "fused.c", "ranking.py")
SOURCES = ("driver.py", "tables.py", "check.py", "PLAN.md")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def mark(data):
    return digest(wire(data))


def read(path):
    raw = path.read_bytes()
    need(len(raw) < 1_900_000, "oversized recording")
    obj = json.loads(raw)
    need(wire(obj)+b"\n" == raw and obj == {"data": obj["data"], "sha256": mark(obj["data"])},
         "record integrity")
    return obj["data"]


def save(path, data, repeat=False):
    if repeat and path.exists():
        need(wire(read(path)) == wire(data), "conflicting "+path.name)
        return
    raw = wire(dict(data=data, sha256=mark(data)))+b"\n"
    need(len(raw) < 1_900_000, "record too large")
    with path.open("xb") as file:
        file.write(raw)
    print(path.name, len(raw), mark(data))


def contract_file(path):
    def unique(pairs):
        result = dict(pairs)
        need(len(pairs) == len(result), "duplicate JSON key")
        return result
    raw = path.read_bytes()
    rows = json.loads(raw, object_pairs_hook=unique)
    need(set(rows) == set(CODES), "review coverage")
    for r in rows.values():
        need(set(r) == {"size", "reason", "octets", "evidence", "edge"} and
             type(r["size"]) is int and 0 <= r["size"] <= 4096 and
             type(r["octets"]) is bool and
             (r["reason"] == "accepted" if r["size"] else
              r["reason"] in ("negative", "large", "holes", "uncertain") and not r["octets"])
             and re.fullmatch("[ -~]{70,350}", r["evidence"])
             and re.fullmatch("[ -~]{35,200}", r["edge"]), "declaration")
    need(sum(bool(r["size"]) for r in rows.values()) == 33, "expected 33 offers")
    return rows, digest(raw)


def path_for(code):
    return BASE+code+"/workload.py"


def archive(repo, *, apps=True):
    paths = ["speedups/"+f for f in PACKAGE]+[BASE+"controls.py", BASE+"oracle.py"]
    if apps:
        paths.extend(map(path_for, CODES))
    raw = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "archive",
                          "--format=tar", PIN, "--", *paths], check=True, stdout=subprocess.PIPE,
                         env={**os.environ, "GIT_NO_LAZY_FETCH": "1",
                              "GIT_OPTIONAL_LOCKS": "0"}).stdout
    result = {}
    with tarfile.open(mode="r:", fileobj=BytesIO(raw)) as tar:
        for entry in tar:
            if entry.isdir():
                continue
            need(entry.isfile() and entry.name in paths and entry.name not in result,
                 "unexpected archive entry")
            result[entry.name] = tar.extractfile(entry).read()
    need(set(paths) == set(result), "incomplete commit")
    return result


def manifest(src, review):
    return dict(format=VERSION, commit=PIN, contracts=review, seeds=list(SEEDS),
                methods=list(METHODS), codes=list(CODES),
                local={f: digest((HERE/f).read_bytes()) for f in SOURCES},
                archived={key: digest(value) for key, value in src.items()})


def source_lock(repo, contracts):
    declarations, fingerprint = contract_file(contracts)
    src = archive(repo)
    lock = read(HERE/"sources.json")
    need(wire(lock) == wire(manifest(src, fingerprint)), "source drift")
    return declarations, src, lock


def module(src, name):
    spec = ModuleType("_declared_"+name.replace("/", "_").replace(".", "_"))
    spec.__file__ = name
    sys.modules[spec.__name__] = spec
    try:
        exec(compile(src[name], name, "exec", dont_inherit=True), spec.__dict__)
    finally:
        del sys.modules[spec.__name__]
    return spec


def error(exc):
    name = type(exc).__name__
    return name if re.fullmatch(r"[A-Za-z0-9_]{1,60}", name) else "Exception"


def failed(stage, exc):
    reason = str(exc) if isinstance(exc, ValueError) else error(exc)
    if not re.fullmatch("[a-zA-Z0-9 _-]{1,90}", reason):
        reason = error(exc)
    return dict(status="failed", stage=stage, reason=reason)


def evaluate(app, family, state, x):
    active = valid = True

    def read(name):
        nonlocal valid
        if not active or type(name) is not str or name not in state:
            valid = False
            raise KeyError(name)
        return state[name]

    try:
        raw = app.score(x) if family == "PLAIN" else app.score(x, read)
    except (Exception, SystemExit) as exc:
        return "read" if not valid else "score-"+error(exc)
    finally:
        active = False
    if not valid:
        return "read"
    if type(raw) is not int:
        return "score-TypeError"
    try:
        value = app.post(raw)
    except (Exception, SystemExit) as exc:
        return "post-"+error(exc)
    return (raw, value) if type(value) is int else "post-TypeError"


def sweep(app, family, payload, k, size, octets):
    """Visit every frame and integer ID, even after a counterexample."""
    initial, frames = payload
    state = dict(initial)
    fingerprint = sha256()
    errors, replies = {}, []
    unused = 0

    def note(reason, item):
        row = errors.setdefault(reason, [0, step, item])
        row[0] += 1

    for step, (changes, items) in enumerate(frames):
        state.update(changes)
        requested = set()
        for x in items:
            if 0 <= x < size:
                requested.add(x)
            else:
                note("range", x)
        unused += size-len(requested)
        row, values = [], []
        for x in range(size):
            result = evaluate(app, family, state, x)
            row.append(result)
            if type(result) is str:
                note(result, x)
                continue
            value = result[1]
            if octets and not 0 <= value <= 255:
                note("octet", x)
            values.append(value)
        fingerprint.update(ascii(row).encode("ascii")+b"\n")
        if not errors:
            gathered = tuple(values[i] for i in items)
            if k:
                order = sorted(range(len(items)), key=gathered.__getitem__, reverse=True)
                gathered = tuple(order[:k])
            replies.append(gathered)
    return dict(visits=len(frames)*size, unused=unused, trace=fingerprint.hexdigest(),
                errors=errors), tuple(replies)


def inspect_slot(src, oracle, code, declaration):
    size, family = declaration["size"], FAMILY[code]
    if not size:
        return dict(status="excluded", reason=declaration["reason"])
    try:
        app = module(src, path_for(code))
        label, k = oracle.descriptor(app, family)
    except (Exception, SystemExit) as exc:
        return failed("interface", exc)
    seen, jobs = set(), {}
    for seed in SEEDS:
        try:
            cases = oracle.generate(app, family, seed, k)
            need(cases == oracle.generate(app, family, seed, k), "variable inputs")
            need((label, k) == oracle.descriptor(app, family), "changed interface")
        except (Exception, SystemExit) as exc:
            for kind in TRAFFIC:
                jobs[f"{seed}/{kind}"] = failed("generate", exc)
            continue
        for kind in TRAFFIC:
            key = f"{seed}/{kind}"
            stage, checked = "sweep", None
            try:
                checked, dense = sweep(app, family, cases[kind], k, size, declaration["octets"])
                stage = "oracle"
                answer, info = oracle.answer(app, family, cases[kind], k)
                need((kind, info["input"]) not in seen, "same inputs across seeds")
                seen.add((kind, info["input"]))
                stage = "declaration"
                need(not checked["errors"], "domain violations")
                oracle.compare(dense, answer)
                jobs[key] = dict(status="ok", domain=checked, info=info)
            except (Exception, SystemExit) as exc:
                jobs[key] = failed(stage, exc)
                if checked is not None:
                    jobs[key]["domain"] = checked
    status = "eligible" if all(row["status"] == "ok" for row in jobs.values()) else "failed"
    return dict(status=status, label=label, k=k, jobs=jobs)


def admit(src, lock, contracts):
    o = module(src, BASE+"oracle.py")
    need(all(FAMILY[c] == o.FAMILY[c] for c in CODES), "family mapping")
    return dict(lock=mark(lock), slots={c: inspect_slot(src, o, c, contracts[c]) for c in CODES})


def timed(fn, tick):
    if tick is None:
        return fn(), None
    start = tick()
    result = fn()
    duration = tick()-start
    need(duration > 0, "timer resolution")
    return result, duration


@contextmanager
def engines(src, tick):
    """The optional extension is always rebuilt locally from the exact pinned C."""
    need(not any(m == "speedups" or m.startswith("speedups.") for m in sys.modules), "fresh process")
    with TemporaryDirectory(prefix="declared-") as directory:
        root = Path(directory)
        pkg = root/"speedups"
        pkg.mkdir()
        for name in PACKAGE:
            (pkg/name).write_bytes(src["speedups/"+name])
        spec = util.spec_from_file_location("speedups", pkg/"__init__.py",
                                            submodule_search_locations=[str(pkg)])
        package = util.module_from_spec(spec)
        sys.modules["speedups"] = package
        try:
            spec.loader.exec_module(package)
            api = import_module("speedups.accelerator").Accelerator
            native = import_module("speedups.fastprogram")
            library, build = timed(lambda: native.build(root/"bin"), tick)
            portable, py_load = timed(api, tick)
            compiled, load = timed(lambda: api.from_native(program_path=library), tick)
            need(compiled.integers(abs, abs).backend == "native", "backend")
            meta = dict(binary=digest(library.read_bytes()), size=library.stat().st_size,
                        build=build, load=load, portable=py_load)
            rt = SimpleNamespace(portable=portable, compiled=compiled,
                                 oracle=module(src, BASE+"oracle.py"),
                                 controls=module(src, BASE+"controls.py"))
            need(rt.controls.CAPACITY == compiled.capacity == portable.capacity == 4096
                 and compiled.strategy == portable.strategy == "auto"
                 and not compiled.verify and not portable.verify, "configuration")
            yield rt, meta
            need(meta["binary"] == digest(library.read_bytes()), "library changed")
            for name, obj in tuple(sys.modules.items()):
                if name == "speedups" or name.startswith("speedups."):
                    need(Path(obj.__file__).resolve().is_relative_to(root.resolve()), "package drift")
        finally:
            for name in tuple(sys.modules):
                if name == "speedups" or name.startswith("speedups."):
                    del sys.modules[name]


def table(config, app, family, size, payload):
    initial, frames = payload
    plain = family == "PLAIN"
    op = config.map(app.score) if plain else config.watch(app.score, dict(initial))
    op = op.then(app.post)
    if family == "RANK":
        op = op.top(app.k())
    op = op.table(size)
    if plain:
        return tuple(op.apply(items) for _, items in frames)
    return tuple(op.apply(items, dict(changes)) for changes, items in frames)


def integers(config, app, family, payload):
    initial, frames = payload
    state = None if family == "PLAIN" else dict(initial)
    k = app.k() if family == "RANK" else None
    op = config.integers(app.score, app.post, initial=state, k=k)
    return tuple(op.apply(items, dict(changes)) for changes, items in frames)


def bind(rt, app, family, size):
    ctrl = rt.controls.bind(lambda **options: rt.portable, app, family)
    return (ctrl["Direct"], ctrl["Across"], ctrl["Special"], ctrl["Integrated"],
            lambda payload: integers(rt.compiled, app, family, payload),
            lambda payload: table(rt.portable, app, family, size, payload))


def orders(code, job):
    def key(role, token):
        return mark([VERSION, code, job, role, token])
    warm = "".join(sorted("012345", key=lambda x: key("warm", x)))
    labels = sorted("012345", key=lambda x: key("labels", x))
    rows = ["".join(labels[(j+i) % 6] for j in (0, 1, 5, 2, 4, 3)) for i in range(6)]
    return [warm, *sorted(rows, key=lambda row: key("passes", row))]


def measure_slot(rt, src, code, declaration, prior, tick):
    if prior["status"] != "eligible":
        return dict(status="blocked")
    family, phase = FAMILY[code], "load"
    try:
        app = module(src, path_for(code))
        label, k = rt.oracle.descriptor(app, family)
        need((label, k) == (prior["label"], prior["k"]), "different interface")
        methods = bind(rt, app, family, declaration["size"])
        evidence = {}
        for seed in SEEDS:
            phase = f"{seed}/generate"
            cases = rt.oracle.generate(app, family, seed, k)
            for kind in TRAFFIC:
                job = f"{seed}/{kind}"
                phase = job+"/oracle"
                data = cases[kind]
                answer, info = rt.oracle.answer(app, family, data, k)
                need(wire(info) == wire(prior["jobs"][job]["info"]), "different input or output")
                order = orders(code, job)
                ns = []
                for turn, row in enumerate(order):
                    times = []
                    for digit in row:
                        i = int(digit)
                        phase = f"{job}/{turn}/{METHODS[i]}"
                        fn = methods[i]
                        arg = rt.oracle.fresh(data)
                        gc.collect(0)
                        if tick:
                            start = tick()
                        reply = fn(arg)
                        if tick:
                            duration = tick()-start
                            need(duration > 0, "timer resolution")
                            times.append(duration)
                        rt.oracle.compare(reply, answer)
                        need(arg == data, "input mutation")
                        del arg, reply
                    if tick:
                        ns.append(times)
                evidence[job] = dict(order=order, ns=ns)
        return dict(status="ok", jobs=evidence)
    except (Exception, SystemExit) as exc:
        return failed(phase, exc)


def environment(data=None):
    if data is None:
        need(sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)()
             and gc.isenabled() and not sys.flags.optimize and not sys.flags.ignore_environment,
             "regular GIL CPython required")
        data = dict(system=platform.system(), machine=platform.machine(),
                    build=f"3{sys.version_info.minor}", micro=sys.version_info.micro,
                    hash_seed=os.environ.get("PYTHONHASHSEED"))
    need(set(data) == {"system", "machine", "build", "micro", "hash_seed"}
         and data["system"] == "Darwin" and data["machine"] == "arm64"
         and data["build"] in BUILDS and data["hash_seed"] == HASH
         and type(data["micro"]) is int and data["micro"] >= 0, "record environment")
    return data


def execute(src, lock, contracts, admission, env, tick):
    rows = {}
    with engines(src, tick) as (rt, setup):
        for code in CODES:
            prior = admission["slots"][code]
            row = measure_slot(rt, src, code, contracts[code], prior, tick)
            rows[code] = row
            if row["status"] != "blocked":
                print(code, row["status"], row.get("stage", ""), file=sys.stderr, flush=True)
    return dict(lock=mark(lock), admission=mark(admission), runtime=env, setup=setup, slots=rows)


def is_failure(row):
    return (row.get("status") == "failed" and re.fullmatch("[a-zA-Z0-9/-]{1,90}", row["stage"])
            and re.fullmatch("[a-zA-Z0-9 _-]{1,96}", row["reason"]))


def sha(value):
    return re.fullmatch("[0-9a-f]{64}", value) is not None


def positive(x):
    return type(x) is int and 0 < x < 2**63


def registered(lock, contracts):
    data = read(HERE/"admission.json")
    need(set(data) == {"lock", "slots"} and data["lock"] == mark(lock)
         and set(data["slots"]) == set(CODES), "admission integrity")
    for code, row in data["slots"].items():
        size = contracts[code]["size"]
        if not size:
            need(row == dict(status="excluded", reason=contracts[code]["reason"]), "review exclusion")
            continue
        if "jobs" not in row:
            need(is_failure(row), "invalid interface failure")
            continue
        need(set(row) == {"status", "label", "k", "jobs"}
             and re.fullmatch("[a-zA-Z0-9 -]{1,60}", row["label"])
             and type(row["k"]) is int and
             (1 <= row["k"] <= 256 if FAMILY[code] == "RANK" else row["k"] == 0)
             and set(row["jobs"]) == {f"{seed}/{kind}" for seed, kind in JOBS}, "declaration jobs")
        full = True
        for result in row["jobs"].values():
            domain = result.get("domain")
            if domain is not None:
                need(set(domain) == {"visits", "unused", "trace", "errors"}
                     and positive(domain["visits"]) and domain["visits"] % size == 0
                     and 8*size <= domain["visits"] <= 48*size and sha(domain["trace"])
                     and type(domain["unused"]) is int and 0 <= domain["unused"] <= domain["visits"]
                     and type(domain["errors"]) is dict, "domain trace")
                for name, bad in domain["errors"].items():
                    need(re.fullmatch("[a-zA-Z0-9_-]{1,80}", name) and len(bad) == 3
                         and positive(bad[0]) and type(bad[1]) is int
                         and 0 <= bad[1] < domain["visits"]//size
                         and type(bad[2]) is int, "domain witness")
            if result["status"] != "ok":
                full = False
                need(is_failure(result), "admission failure")
                continue
            info = result["info"]
            need(set(result) == {"status", "domain", "info"} and domain and not domain["errors"]
                 and info["k"] == row["k"] and sha(info["input"]) and sha(info["output"])
                 and positive(info["frames"]) and info["frames"]*size == domain["visits"]
                 and domain["unused"] == domain["visits"]-info["frame_items"]
                 and positive(info["inputs"]) and 1024 <= info["inputs"] <= 24000,
                 "reference dimensions")
        need(row["status"] == ("eligible" if full else "failed"), "gate")
    return data


def validate(record, lock, admission):
    need(set(record) == {"lock", "admission", "runtime", "setup", "slots"}
         and record["lock"] == mark(lock) and record["admission"] == mark(admission)
         and set(record["slots"]) == set(CODES), "timing integrity")
    setup = record["setup"]
    need(set(setup) == {"binary", "size", "build", "load", "portable"} and sha(setup["binary"])
         and all(positive(setup[k]) for k in ("size", "build", "load", "portable")), "setup")
    for code, row in record["slots"].items():
        prior = admission["slots"][code]
        if prior["status"] != "eligible":
            need(row == dict(status="blocked"), "admission disagreement")
        elif not is_failure(row):
            need(set(row) == {"status", "jobs"} and row["status"] == "ok"
                 and set(row["jobs"]) == set(prior["jobs"]), "incomplete timing")
            for job, evidence in row["jobs"].items():
                ns = evidence["ns"]
                need(set(evidence) == {"order", "ns"} and evidence["order"] == orders(code, job)
                     and type(ns) is list and len(ns) == 7
                     and all(type(r) is list and len(r) == 6 and all(map(positive, r)) for r in ns),
                     "schedule or readings")
    return environment(record["runtime"])["build"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--measure", action="store_true")
    group.add_argument("--verify", nargs="+", type=Path)
    group.add_argument("--replay", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--contracts", type=Path, default=HERE/"contracts.json")
    args = parser.parse_args(argv)
    need(bool(args.out) == args.measure, "use --out with --measure")
    if args.freeze:
        _, fingerprint = contract_file(args.contracts)
        save(HERE/"sources.json", manifest(archive(args.repo), fingerprint), repeat=True)
        return
    contracts, src, lock = source_lock(args.repo, args.contracts)
    if args.check:
        data = admit(src, lock, contracts)
        save(HERE/"admission.json", data, repeat=True)
        registered(lock, contracts)
        for code, row in data["slots"].items():
            print(code, row["status"], row.get("reason", ""))
        return
    prior = registered(lock, contracts)
    if args.measure:
        need(not args.out.exists(), "choose a fresh output")
        record = execute(src, lock, contracts, prior, environment(), perf_counter_ns)
        validate(record, lock, prior)
        need(lock == manifest(src, contract_file(args.contracts)[1]) and
             registered(lock, contracts) == prior, "changed inputs")
        save(args.out, record)
        return
    for path in args.verify or [args.replay]:
        record = read(path)
        tag = validate(record, lock, prior)
        if args.replay:
            need(wire(admit(src, lock, contracts)) == wire(prior), "admission drift")
            actual = execute(src, lock, contracts, prior, record["runtime"], None)
            for code, row in record["slots"].items():
                if row["status"] == "ok":
                    for job in row["jobs"].values():
                        job["ns"] = []
                need(actual["slots"][code] == row, "replay disagreement "+code)
        print(tag, path.name, "replayed" if args.replay else "verified")


if __name__ == "__main__":
    main()
