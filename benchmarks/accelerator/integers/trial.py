"""Frozen controls, fresh application inputs and complete integer-program transactions."""
from collections import Counter
from contextlib import contextmanager
import gc
from importlib import import_module, util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    import controls as c
    import oracle as o
    import records as r
    import study as s
    from oracle import need
finally:
    sys.path.pop(0)
for helper in (c, o, r, s):
    need(Path(helper.__file__).resolve() == HERE.parent/(helper.__name__ + ".py"), "wrong control")

FORMAT = "integer-program-1"
SEEDS = (41864291, 96127513)
PARTS = 9
ROUNDS = 10
SOURCES = ("PLAN.md", "trial.py", "evidence.py", "driver.py", "tables.py", "check.py")
PARAMETERS = {
    "Portable": ("auto", 4096),
    "Native": ("auto", 4096),
    "Portable0": ("direct", 0),
    "Native0": ("direct", 0),
    "Forced": ("reuse", 4096),
}
NATIVE = ("Native", "Native0", "Forced")
RECIPES = ("Integrated", *PARAMETERS)
METHODS = (*c.METHODS, *PARAMETERS)
COUNTED = tuple(m for m in METHODS if m != "Special")


def manifest():
    """Verify the earlier freeze, then pin this harness and the new release separately."""
    parent = s.locked(s.HERE)
    root = HERE/"frozen"/"speedups"
    package = {}
    for path in sorted(root.rglob("*")):
        need(not path.is_symlink(), "no package symlinks")
        if path.is_file():
            need(path.suffix in (".py", ".c", ".h", ".typed", ".pyi"), "unexpected package file")
            package[path.relative_to(root).as_posix()] = s.digest(path.read_bytes())
    need({"__init__.py", "accelerator.py", "fastprogram.py", "_integers.py", "_native_build.py",
          "_extensions.py", "fused.c"}
         <= package.keys(), "incomplete package snapshot")
    sources = {name: s.digest((HERE/name).read_bytes()) for name in SOURCES}
    need(c.CAPACITY == 4096 and len(METHODS) == len(set(METHODS)) == ROUNDS, "method contract")
    return dict(format=FORMAT, parent=s.fingerprint(parent), legacy=parent["sources"],
                apps=parent["apps"], package=package, sources=sources, families=o.FAMILY,
                seeds=list(SEEDS), parameters=PARAMETERS, methods=METHODS,
                parts=PARTS, rounds=ROUNDS, hash_seed=s.HASH_SEED)


def locked():
    pinned = s.read(HERE/"sources.json")
    need(s.wire(pinned) == s.wire(manifest()), "changed study files")
    return pinned


def load_package(name, folder):
    """Use separate package names so both ranking modules resolve within their release."""
    folder = folder.resolve()
    init = folder/"__init__.py"
    if name not in sys.modules:
        spec = util.spec_from_file_location(name, init, submodule_search_locations=[str(folder)])
        package = util.module_from_spec(spec)
        sys.modules[name] = package
        try:
            spec.loader.exec_module(package)
        except BaseException:
            del sys.modules[name]
            raise
    need(Path(sys.modules[name].__file__).resolve() == init, "wrong package")
    return import_module(name + ".accelerator").Accelerator


def origins():
    for name, folder in (("_release017", s.ROOT/"speedups"), ("speedups", HERE/"frozen"/"speedups")):
        for key, module in list(sys.modules.items()):
            if key == name or key.startswith(name + "."):
                need(Path(module.__file__).resolve().is_relative_to(folder.resolve()), "package drift")


def call(fn, clock):
    if clock is None:
        return fn(), None
    start = clock()
    output = fn()
    elapsed = clock()-start
    need(o.integer(elapsed, 1), "timer resolution")
    return output, elapsed


@contextmanager
def engines(clock=None):
    """Exactly one temporary source build per process. No call to a clock during replay."""
    original = load_package("_release017", s.ROOT/"speedups")
    current = load_package("speedups", HERE/"frozen"/"speedups")
    native = import_module("speedups.fastprogram")
    origins()
    with TemporaryDirectory(prefix="integer-build-") as tmp:
        binary, build = call(lambda: native.build(tmp), clock)
        need(binary.is_file() and binary.resolve().parent == Path(tmp).resolve(), "binary location")
        configs, costs = {}, {}
        configs["Integrated"], costs["Integrated"] = call(
            lambda: original(capacity=c.CAPACITY, strategy="auto", verify=False), clock)
        for name, (strategy, capacity) in PARAMETERS.items():
            options = dict(strategy=strategy, capacity=capacity, verify=False)
            if name in NATIVE:
                create = lambda: current.from_native(program_path=binary, **options)
            else:
                create = lambda: current(**options)
            configs[name], costs[name] = call(create, clock)
        meta = dict(binary=s.digest(binary.read_bytes()), size=binary.stat().st_size,
                    build_ns=build, config_ns=costs)
        yield configs, meta
        origins()
        need(meta["binary"] == s.digest(binary.read_bytes()), "loaded binary changed")


def schedule(code, seed, kind):
    def rank(role, token):
        return s.fingerprint([FORMAT, code, seed, kind, role, token])

    warm = sorted(METHODS, key=lambda m: rank("warm", m))
    names = sorted(METHODS, key=lambda m: rank("labels", m))
    rows = [[names[(i+j) % 10] for j in (0, 1, 9, 2, 8, 3, 7, 4, 6, 5)] for i in range(10)]
    return [warm, *sorted(rows, key=lambda row: rank("passes", row))]


def integers(config, app, family, payload, observe=None, backend=None):
    initial, frames = payload
    state = None if family == "PLAIN" else dict(initial)
    k = app.k() if family == "RANK" else None
    op = config.integers(app.score, app.post, initial=state, k=k)
    if observe is None:
        result = tuple(op.apply(items, dict(changes)) for changes, items in frames)
    else:
        need(op.backend == backend, "wrong backend")
        rows = []
        for changes, items in frames:
            rows.append(op.apply(items, dict(changes)))
            observe(op.stats, len(items))
        result = tuple(rows)
    del op
    return result


def bind(configs, app, family):
    prior = configs["Integrated"]
    result = c.bind(lambda **options: prior, app, family)
    for name in PARAMETERS:
        config = configs[name]
        result[name] = lambda payload, config=config: integers(config, app, family, payload)
    return result


def telemetry(config, method, app, family, payload, instrument):
    """Match reported per-frame counts to independently observed invocations."""
    trace = []
    calls = [0, 0]

    def score(*args):
        calls[0] += 1
        return app.score(*args)

    def post(value):
        calls[1] += 1
        return app.post(value)

    def observe(row, n):
        a, b, label = row.evaluations, row.downstream, row.strategy
        allowed = s.STRATEGIES if method == "Integrated" else ("direct", "reuse", "replay")
        need(o.integer(row.inputs, n, n) and o.integer(a, 0, n) and o.integer(b, 0, a)
             and type(label) is str and label in allowed, "invalid telemetry")
        need(label != "direct" or a == b == n, "direct work")
        need(label != "replay" or a == b == 0, "replay work")
        if method in ("Portable0", "Native0"):
            need(label == "direct", "zero capacity did not run directly")
        if method == "Forced":
            need(label != "direct", "forced reuse bypassed")
        if instrument:
            need(calls == [a, b], "reported calls differ from observed calls")
            calls[:] = (0, 0)
        trace.append((n, a, b, label))

    funcs = SimpleNamespace(score=score, post=post, k=getattr(app, "k", None)) if instrument else app
    if method == "Integrated":
        result = c.integrated(lambda **options: config, funcs, family, payload, observe)
    else:
        backend = "native" if method in NATIVE else "python"
        result = integers(config, funcs, family, payload, observe, backend)
    counts = dict(evaluations=sum(x[1] for x in trace), downstream=sum(x[2] for x in trace),
                  strategies=dict(Counter(x[3] for x in trace)), trace=s.fingerprint(trace))
    return result, counts


def diagnostics(configs, method, app, family, payload, expected):
    if method not in RECIPES:
        arg = o.fresh(payload)
        result, counts = c.counters(None, app, family, arg, method)
        o.compare(result, expected)
        need(payload == arg, "changed diagnostic input")
        return counts
    readings = []
    for instrument in (False, True):
        arg = o.fresh(payload)
        result, counts = telemetry(configs[method], method, app, family, arg, instrument)
        o.compare(result, expected)
        need(payload == arg, "changed diagnostic input")
        readings.append(counts)
    need(readings[0] == readings[1], "instrumentation changed work")
    return readings[0]


def run(code, frozen, prior=None, configs=None, clock=None, full=False):
    """Admission runs the oracle only. Later passes require its locked identities."""
    pin = frozen["apps"][code]
    if pin is None:
        return dict(status="missing")
    if prior and prior["status"] != "eligible":
        return prior
    family, stage, method, seed, kind, turn = o.FAMILY[code], "load", "workload", 0, "both", 0
    try:
        app = s.load(s.HERE/code/"workload.py", code, pin)
        stage = "interface"
        title, k = o.descriptor(app, family)
        if prior:
            need((title, k) == (prior["label"], prior["k"]), "interface drift")
            methods = bind(configs, app, family)
        jobs = {}
        seen = {traffic: set() for traffic in o.KINDS}
        for seed in SEEDS:
            stage, method, kind, turn = "generate", "workload", "both", 0
            cases = o.generate(app, family, seed, k)
            if not prior:
                need(cases == o.generate(app, family, seed, k), "unstable inputs")
            need((title, k) == o.descriptor(app, family), "interface drift")
            for kind in o.KINDS:
                key = f"{seed}/{kind}"
                stage, method, turn = "oracle", "workload", 0
                payload = cases[kind]
                expected, info = o.answer(app, family, payload, k)
                need(info["input"] not in seen[kind], "same stream across seeds")
                seen[kind].add(info["input"])
                if not prior:
                    jobs[key] = info
                    continue
                need(s.wire(info) == s.wire(prior["jobs"][key]), "changed inputs or reference")
                order = schedule(code, seed, kind)
                ns = []
                for turn, sequence in enumerate(order if clock is not None or full else order[:1]):
                    readings = []
                    for method in sequence:
                        stage = "call"
                        fn = methods[method]
                        arg = o.fresh(payload)
                        if clock is not None:
                            gc.collect(0)
                            start = clock()
                            result = fn(arg)
                            elapsed = clock()-start
                            need(o.integer(elapsed, 1), "timer resolution")
                            readings.append(elapsed)
                        else:
                            result = fn(arg)
                        stage = "answer"
                        o.compare(result, expected)
                        need(payload == arg, "input changed")
                        del result, arg
                    if readings:
                        ns.append(readings)
                stage, turn = "counts", ROUNDS
                work = {}
                for method in COUNTED:
                    work[method] = diagnostics(configs, method, app, family, payload, expected)
                jobs[key] = dict(info=info, work=work, order=order, ns=ns)
        return dict(status="ok" if prior else "eligible", label=title, k=k, jobs=jobs)
    except (Exception, SystemExit) as exc:
        return s.failed(stage, seed, kind, method, turn, exc)


def admission(frozen):
    return dict(format=FORMAT, freeze=s.fingerprint(frozen),
                entries={code: run(code, frozen) for code in o.CODES})
