"""Charge an entire fresh H, F or T report to each call."""
import gc
from hashlib import sha256
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"streams"
SHARED = {
    "driver.py": "fe9ee62ff2f30509032362214c5e42fa544c8f8088c8ffffc4d2200480e8dfab",
    "examples.py": "877e715bf38f80c7f70285b93163b5b23e3d76005265dc3982813a4429564a3a",
    "protocol.py": "18cdd7e78fa56ae52c8fcc9fd0ab2effabbc2c45f42636bfbc326881e3aa2258",
}


def helpers():
    """Reuse the registered archive reader, native builder, CLI and validators."""
    for name, digest in SHARED.items():
        if sha256((BASE/name).read_bytes()).hexdigest() != digest:
            raise ValueError("changed helper " + name)
    spec = spec_from_file_location("on_demand_runner", BASE/"driver.py")
    module = module_from_spec(spec)
    before = sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before
    for name in ("protocol", "examples"):
        module.need(Path(sys.modules[name].__file__).resolve() == BASE/(name+".py"), "wrong helper")
    return module


runner = helpers()
old, x = runner.p, sys.modules["examples"]
need, positive, OPTIONS = old.need, old.positive, old.OPTIONS
runner.HERE = HERE
runner.COMMIT = "1e8057bac7ec49e118de3ab4432e325310bd142d"
runner.PACKAGE = "27ce1f7f918bb70b60573fab8501a604d24011f770246f81682559aac3356045"
runner.FILES = ("PLAN.md", "driver.py", "tables.py", "check.py", *("../streams/"+s for s in SHARED))
runner.p = sys.modules[__name__]

VERSION = "first-report-1"
TRAIN = tuple((s, load) for s in (17296351, 41859707) for load in x.LOADS)
HELD = tuple((s, load) for s in (29501743, 80731639) for load in x.LOADS)
ARMS = "HFT"
PARTS = {"H": ("run",), "F": ("bind", "run"), "T": ("bind", "generate", "tune", "run")}


def schedule(task, index):
    orders = ["".join(seq) for seq in permutations(ARMS)]
    return sorted(orders, key=lambda seq: old.stamp((VERSION, task.name, index, seq)))


def revision(task, index, order):
    return f"{VERSION}/{task.name}/{index}/{order}"


def predict(task, data, native):
    """For these five fixed contracts only. Check the route with a live counter too."""
    if task.hand is x.events or (task.integers and not native):
        return "reference"
    a, b = data[0], data[-1]
    if task.initial:
        a, b = a[0], b[0]
    sample = a[:64] + b[:64]
    if 4*len(set(sample)) > 3*len(sample):
        return "reference"
    return "integer" if task.integers else "map"


def describe(task):
    jobs = []
    for seed, load in TRAIN + HELD:
        data = x.generate(task, seed, load)
        jobs.append(dict(seed=seed, profile=load, group=x.group(data),
                         input=old.stamp(data), answer=old.stamp(x.oracle(task, data)),
                         portable=predict(task, data, False),
                         native=predict(task, data, True) if task.integers else None))
    need(len(TRAIN) == len(old.TRAINING) and len({j["input"] for j in jobs}) == len(jobs),
         "sample count or duplicate job")
    return dict(jobs=jobs, methods=list(task.methods),
                orders=[schedule(task, i) for i in range(len(HELD))])


def validate(task, meta, row):
    need(set(row) == {"backend", "held"} and row["backend"] in ("portable", "native")
         and type(row["held"]) is list and len(row["held"]) == len(HELD), "report count")
    for i, job in enumerate(row["held"]):
        facts = meta["jobs"][len(TRAIN)+i]
        need(set(job) == {"first", "trials"} and job["first"] == facts[row["backend"]]
             and type(job["trials"]) is list and len(job["trials"]) == 6, "first route or trial count")
        for order, trial in zip(meta["orders"][i], job["trials"]):
            need(set(trial) == {"order", *ARMS} and trial["order"] == order, "schedule")
            for arm in ARMS:
                entry = trial[arm]
                extra = {"receipt", "choice", "samples"} if arm == "T" else set()
                fields = PARTS[arm]
                need(set(entry) == {"input", "answer", "total", *fields, *extra}
                     and all(entry[key] == facts[key] for key in ("input", "answer"))
                     and all(positive(entry[key]) for key in (*fields, "total"))
                     and sum(entry[key] for key in fields) == entry["total"], "job identity or clock")
            fit = trial["T"]
            need(fit["samples"] == [j["input"] for j in meta["jobs"][:len(TRAIN)]], "training jobs")
            choices = old.fit_check(task, dict(meta, revision=revision(task, i, order)), fit)
            need(fit["choice"] == choices.get(facts["group"], "reference"), "T route")


check_sections = runner.validate


def validate_record(record, lock):
    version = check_sections(record, lock)
    for backend in ("portable", "native"):
        if record[backend]:
            for row in record[backend]["rows"].values():
                need(row["backend"] == backend, "wrong backend")
    return version


runner.validate = validate_record


def bind(task, engine, hand):
    p = engine.watch(task.score, dict(task.initial)) if task.initial else engine.map(task.score)
    p = p.then(task.post)
    if task.k:
        p = p.top(task.k)
    if task.emit:
        p = p.emit(x.NAMES, style="object")
    return p.streams(integers=task.integers, size=task.size, baseline=hand)


def replay_ticks(width, receipt):
    """Generate exactly the clock calls of the pinned two to four method tuner."""
    rounds = 6 if width == 3 else 4
    slots = (0, 1, -1, 2)[:width]
    at = 0
    yield at
    for i in range(len(TRAIN)):
        for r in range(rounds):
            for pos in (slots[::-1] if width == 3 and r >= 3 else slots):
                yield at
                j = (i + r + pos) % width
                at += receipt["log"][i*width+j][3][r] if receipt else 100+j
                yield at
    yield receipt["elapsed"] if receipt else at+100


def unclocked(jobs, samples, saved):
    # Use the same tuner with a supplied clock only during checks and replay.
    from speedups._tune import Tuned
    ticks = replay_ticks(len(jobs.methods), saved["receipt"] if saved else None)
    plan = Tuned(jobs.reference, jobs._alternatives(), samples, group=x.group,
                 rounds=None, verify=False, clock=ticks.__next__, **OPTIONS)
    need(next(ticks, None) is None, "unexpected timer consumption")
    return plan


def observation(task, engine, meta, index, order, arm, expected, clock, saved):
    facts = meta["jobs"][len(TRAIN)+index]
    data = x.generate(task, *HELD[index])
    hand = task.hand
    tick = clock if clock else lambda: 0
    gc.collect(0)
    if arm == "H":
        start = tick()
        reply = hand(data)
        end = tick()
        result = dict(run=end-start)
    elif arm == "F":
        start = tick()
        jobs = bind(task, engine, hand)
        bound = tick()
        reply = jobs.first(data)
        end = tick()
        result = dict(bind=bound-start, run=end-bound)
    else:
        start = tick()
        jobs = bind(task, engine, hand)
        bound = tick()
        samples = tuple(x.generate(task, *sample) for sample in TRAIN)
        generated = tick()
        plan = jobs.tune(samples, group=x.group) if clock else unclocked(jobs, samples, saved)
        tuned = tick()
        reply = plan(data)
        end = tick()
        result = dict(bind=bound-start, generate=generated-bound, tune=tuned-generated, run=end-tuned,
                      receipt=old.receipt(plan, revision(task, index, order)),
                      choice=plan.name_for(data), samples=[old.stamp(s) for s in samples])
        need(result["samples"] == [j["input"] for j in meta["jobs"][:len(TRAIN)]], "changed samples")
        if saved:
            need(result["choice"] == saved["choice"] and
                 runner.wire(result["receipt"]) == runner.wire(saved["receipt"]), "T replay")
    if arm != "H":
        need(jobs.methods == task.methods, "wrong alternatives")
    result.update(total=end-start, input=old.stamp(data), answer=old.stamp(reply))
    need(type(reply) is tuple and expected == reply and result["answer"] == facts["answer"]
         and result["input"] == facts["input"], "held input or complete reply")
    return result


def audit_route(task, engine, facts, backend, expected):
    calls = 0

    def counted(data):
        nonlocal calls
        calls += 1
        return task.hand(data)

    job = x.generate(task, facts["seed"], facts["profile"])
    reply = bind(task, engine, counted).first(job)
    old.check_job(facts, job, reply, expected)
    method = facts[backend]
    need(calls == int(method == "reference"), "first route disagrees with counter")
    return method


def exercise(task, engine, meta, *, clock=None, replay=None):
    for module in ("_streams", "_output", "_integers", "_table", "_tune", "_profile", "ranking"):
        import_module("speedups." + module)
    backend = "native" if engine._native else "portable"
    if backend == "native":
        need(callable(getattr(engine._native.program, "first", None)), "missing native first call")
    held = []
    for index, sample in enumerate(HELD):
        expected = x.oracle(task, x.generate(task, *sample))
        orders = meta["orders"][index]
        trials = []
        for r, order in enumerate(orders if clock or replay else orders[:1]):
            trial = {"order": order}
            for arm in order:
                saved = replay["held"][index]["trials"][r][arm] if replay else None
                trial[arm] = observation(task, engine, meta, index, order, arm, expected, clock, saved)
            trials.append(trial)
        facts = meta["jobs"][len(TRAIN)+index]
        route = audit_route(task, engine, facts, backend, expected)
        held.append(dict(first=route, trials=trials))
    # Check the individual training alternatives separately after all timed calls.
    controls = old.controls(task, bind(task, engine, task.hand))
    for i, sample in enumerate(TRAIN):
        data = x.generate(task, *sample)
        expected = x.oracle(task, data)
        for fn in controls.values():
            old.check_job(meta["jobs"][i], data, fn(data), expected)
    return dict(backend=backend, held=held)


if __name__ == "__main__":
    runner.main()
