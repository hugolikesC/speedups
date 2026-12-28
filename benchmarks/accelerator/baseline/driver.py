"""Compare the default and caller-supplied stream references against direct Python."""
import gc
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "streams"
SHARED = {
    "driver.py": "fe9ee62ff2f30509032362214c5e42fa544c8f8088c8ffffc4d2200480e8dfab",
    "examples.py": "877e715bf38f80c7f70285b93163b5b23e3d76005265dc3982813a4429564a3a",
    "protocol.py": "18cdd7e78fa56ae52c8fcc9fd0ab2effabbc2c45f42636bfbc326881e3aa2258",
}


def helpers():
    """Use an isolated instance of the registered runner for I/O, builds and CLI."""
    for name, digest in SHARED.items():
        if sha256((BASE / name).read_bytes()).hexdigest() != digest:
            raise ValueError("changed streams helper: " + name)
    spec = spec_from_file_location("paired_stream_runner", BASE / "driver.py")
    runner = module_from_spec(spec)
    before = sys.path[:]
    try:
        spec.loader.exec_module(runner)
    finally:
        sys.path[:] = before
    for name in ("protocol", "examples"):
        runner.need(Path(sys.modules[name].__file__).resolve() == BASE/(name+".py"), "wrong helper")
    return runner


runner = helpers()
old, x = runner.p, sys.modules["examples"]
need, positive = old.need, old.positive
runner.HERE = HERE
runner.COMMIT = "0702bf060d764d5d9f6bb4b10b764a713b09c354"
runner.PACKAGE = "ac1f662decfb76ef31e6c292949e93bc35d8a7116fdce42e104b88e37cea303a"
runner.FILES = ("PLAN.md", "driver.py", "tables.py", "check.py", *("../streams/"+s for s in SHARED))
runner.p = sys.modules[__name__]  # This instance uses the paired protocol defined below.

VERSION = "paired-baseline-1"
OPTIONS = old.OPTIONS
TRAIN = tuple((s, load) for s in (5194783, 36229541) for load in x.LOADS)
HELD = tuple((s, load) for s in (8434799, 23067197) for load in x.LOADS)
ORDERS = (("original", "baseline"), ("baseline", "original"))
ARMS = ("hand", *ORDERS[0])


def describe(task):
    jobs = []
    for seed, load in TRAIN + HELD:
        data = x.generate(task, seed, load)
        expected = x.oracle(task, data)
        info = dict(seed=seed, profile=load, group=x.group(data),
                    input=old.stamp(data), answer=old.stamp(expected))
        old.check_job(info, data, task.hand(data), expected)
        jobs.append(info)
    need(len(TRAIN) == len(old.TRAINING) and len({j["input"] for j in jobs}) == len(jobs),
         "unexpected sample counts or duplicates")
    return dict(jobs=jobs, methods=list(task.methods), orders=ORDERS)


def schedule(task, pair, index):
    def key(seq):
        return old.stamp((VERSION, task.name, pair, index, seq))
    rows = sorted(permutations(ARMS), key=key)
    warm = min(rows, key=lambda seq: key(("warm", *seq)))
    return [list(seq) for seq in (warm, *rows)]


def revision(task, pair, arm):
    return f"{VERSION}/{task.name}/{pair}/{arm}"


def validate(task, meta, entries):
    need(type(entries) is list and len(entries) == 2, "pair count")
    for pair, (entry, order) in enumerate(zip(entries, ORDERS)):
        need(set(entry) == {"order", "fits", "held"} and entry["order"] == list(order)
             and set(entry["fits"]) == set(order) and type(entry["held"]) is list
             and len(entry["held"]) == len(HELD), "pair coverage")
        choices = {}
        for arm in order:
            fit = entry["fits"][arm]
            need(set(fit) == {"bind", "generate", "tune", "receipt"} and
                 all(positive(fit[k]) for k in ("bind", "generate", "tune")), "setup")
            facts = dict(meta, revision=revision(task, pair, arm))
            choices[arm] = old.fit_check(task, facts, fit)
        for i, obs in enumerate(entry["held"]):
            label = meta["jobs"][len(TRAIN)+i]["group"]
            selected = {arm: choices[arm].get(label, "reference") for arm in order}
            seq = schedule(task, pair, i)
            need(set(obs) == {"routes", "order", "ns"} and obs["routes"] == selected
                 and obs["order"] == seq and type(obs["ns"]) is list and len(obs["ns"]) == len(seq)
                 and all(type(v) is list and len(v) == 3 and all(map(positive, v)) for v in obs["ns"]),
                 "dispatch or trial order")


def bind(task, engine, arm):
    args = {"baseline": task.hand} if arm == "baseline" else {}
    p = engine.watch(task.score, dict(task.initial)) if task.initial else engine.map(task.score)
    p = p.then(task.post)
    if task.k:
        p = p.top(task.k)
    if task.emit:
        p = p.emit(x.NAMES, style="object")
    return p.streams(integers=task.integers, size=task.size, **args)


def fit(task, engine, pair, arm, clock, replay):
    tick = clock or (lambda: 0)
    rev = revision(task, pair, arm)
    gc.collect(0)
    start = tick()
    jobs = bind(task, engine, arm)
    setup = tick() - start
    need(jobs.methods == task.methods, "wrong candidates")
    start = tick()
    samples = tuple(x.generate(task, *sample) for sample in TRAIN)
    generation = tick() - start
    if clock:
        gc.collect(0)
        start = tick()
        plan = jobs.tune(samples, group=x.group, **OPTIONS)
        cost = tick() - start
        result = dict(bind=setup, generate=generation, tune=cost, receipt=old.receipt(plan, rev))
    elif replay:
        result = replay["fits"][arm]
        info = result["receipt"]
        plan = jobs.restore(info["profile"].encode("ascii"), revision=rev, group=x.group)
        need([list(d) for d in plan.decisions] == info["decisions"] and
             plan.profile(rev).decode("ascii") == info["profile"]
             and not plan.timings and plan.elapsed_ns == 0, "profile replay")
    else:
        result = plan = None
    return result, plan, jobs, samples


def trial(task, engine, meta, pair, order, clock, replay):
    fits = {arm: fit(task, engine, pair, arm, clock, replay) for arm in order}
    for _, plan, jobs, samples in fits.values():
        controls = old.controls(task, jobs)
        if plan is not None:
            controls["plan"] = plan.apply
        for data, facts in zip(samples, meta["jobs"]):
            expected = x.oracle(task, data)
            for fn in controls.values():
                old.check_job(facts, data, fn(data), expected)
    if not (clock or replay):
        return
    result = dict(order=list(order), fits={a: fits[a][0] for a in order}, held=[])
    plans = {a: fits[a][1] for a in order}
    methods = {"hand": task.hand, **{a: plans[a].apply for a in order}}
    del fits, controls, samples, data
    tick = clock or (lambda: 0)
    for i, sample in enumerate(HELD):
        facts = meta["jobs"][len(TRAIN)+i]
        base = x.generate(task, *sample)
        expected = x.oracle(task, base)
        routes = {a: plans[a].name_for(base) for a in order}
        need(all(routes[a] == dict(plans[a].decisions).get(facts["group"], "reference")
                 for a in order), "dispatch")
        seq = schedule(task, pair, i)
        ns = []
        for sequence in seq if clock else seq[:1]:
            times = []
            for name in sequence:
                job = x.generate(task, *sample)
                call = methods[name]
                gc.collect(0)
                start = tick()
                reply = call(job)
                times.append(tick() - start)
                old.check_job(facts, job, reply, expected)
                del job, reply
            ns.append(times)
        result["held"].append(dict(routes=routes, order=seq, ns=ns))
    return result


def exercise(task, engine, meta, *, clock=None, replay=None):
    return [trial(task, engine, meta, i, order, clock, replay[i] if replay else None)
            for i, order in enumerate(ORDERS)]


if __name__ == "__main__":
    runner.main()
