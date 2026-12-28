"""Whole-job calibration and balanced tests on the same measured jobs."""
from functools import partial
import gc
from hashlib import sha256
import json

from examples import TRAIN, HELD, LOADS, generate, group, oracle

VERSION = "whole-streams-1"
TRAINING = tuple((s, p) for s in TRAIN for p in LOADS)
TEST = tuple((s, p) for s in HELD for p in LOADS)
OPTIONS = dict(min_gain=10, max_loss=20)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def stamp(data):
    return sha256(ascii(data).encode("ascii")).hexdigest()


def describe(task):
    jobs = []
    for seed, profile in TRAINING+TEST:
        data = generate(task, seed, profile)
        reply = oracle(task, data)
        need(task.hand(data) == reply, "handwritten control disagreement")
        jobs.append(dict(seed=seed, profile=profile, group=group(data), input=stamp(data),
                         answer=stamp(reply)))
    need(len({j["input"] for j in jobs}) == len(jobs), "duplicate jobs")
    return dict(methods=list(task.methods), width=task.width, size=task.size, k=task.k,
                emit=task.emit, revision=VERSION+"-"+task.name, jobs=jobs)


def schedule(task, index):
    def shuffle(tag, items):
        return sorted(items, key=lambda v: stamp((VERSION, task.name, index, tag, v)))
    names = shuffle("labels", ("hand", *task.methods, "learned"))
    n = len(names)
    first = [(i+1)//2 if i % 2 else -(i//2) for i in range(n)]
    rows = [[names[(j+i) % n] for i in first] for j in range(n)]
    if n % 2:
        rows += [r[::-1] for r in rows]
    return [shuffle("warm", names), *shuffle("rows", rows)]


def twice(times):
    a = sorted(times)
    return a[(len(a)-1)//2] + a[len(a)//2]


def positive(x):
    return type(x) is int and 0 < x < 2**63


def receipt(plan, revision):
    return dict(profile=plan.profile(revision).decode("ascii"), elapsed=plan.elapsed_ns,
                decisions=[list(d) for d in plan.decisions],
                log=[[i, label, name, list(ns)] for i, label, name, ns in plan.timings])


def choose(methods, sample_rows):
    """Only the reference sets guard thresholds. Equal totals keep the earlier method."""
    baseline = best = sum(row["reference"] for row in sample_rows)
    selected = "reference"
    for method in methods[1:]:
        cost = sum(row[method] for row in sample_rows)
        if (cost < best and 100*cost <= 90*baseline and
                all(100*r[method] <= 120*r["reference"] for r in sample_rows)):
            selected, best = method, cost
    return selected


def fit_check(task, meta, row):
    fit = row["receipt"]
    methods = task.methods
    n = len(methods)
    rounds = 6 if n == 3 else 4
    need(set(fit) == {"profile", "elapsed", "decisions", "log"} and
         type(fit["log"]) is list and len(fit["log"]) == len(TRAINING)*n, "calibration fields")
    used, groups = 0, {}
    for i, job in enumerate(meta["jobs"][:len(TRAINING)]):
        label = job["group"]
        values = {}
        for j, name in enumerate(methods):
            index, feature, method, ns = fit["log"][i*n+j]
            need(type(index) is int and index == i and feature is label and method == name and
                 type(ns) is list and len(ns) == rounds and all(map(positive, ns)), "calibration data")
            values[name] = twice(ns)
            used += sum(ns)
        groups.setdefault(label, []).append(values)
    decisions = [[label, choose(methods, examples)] for label, examples in groups.items()]
    profile = dict(format="speedups.profile.1", revision=meta["revision"], grouped=True, choices=decisions)
    need(positive(fit["elapsed"]) and used <= fit["elapsed"] <= row["tune"]
         and stamp(fit["decisions"]) == stamp(decisions) and
         fit["profile"] == json.dumps(profile, separators=(",", ":")), "policy drift")
    return dict(decisions)


def validate(task, meta, row):
    need(set(row) == {"bind", "generate", "tune", "receipt", "held"} and
         all(positive(row[k]) for k in ("bind", "generate", "tune"))
         and len(row["held"]) == len(TEST), "study fields")
    choices = fit_check(task, meta, row)
    for i, job in enumerate(row["held"]):
        label = meta["jobs"][len(TRAINING)+i]["group"]
        order = schedule(task, i)
        ns = job["ns"]
        need(set(job) == {"route", "order", "ns"} and job["order"] == order
             and job["route"] == choices.get(label, "reference") and
             type(ns) is list and len(ns) == len(order) and
             all(type(line) is list and len(line) == len(order[0]) and all(map(positive, line))
                 for line in ns), "held dispatch or duration")


def controls(task, jobs):
    methods = dict(hand=task.hand, reference=jobs.reference, configured=jobs)
    for name in task.methods[2:]:
        methods[name] = partial(jobs.run, name)
    return methods


def check_job(meta, job, output, expected):
    need(type(output) is tuple and output == expected and stamp(output) == meta["answer"],
         "wrong complete answer")
    need(stamp(job) == meta["input"], "input drift")


def exercise(task, engine, meta, *, clock=None, replay=None):
    """Training inputs are generated before any held invocation in a run."""
    tick = clock if clock else lambda: 0
    gc.collect(0)
    start = tick()
    jobs = task.bind(engine)
    bind = tick() - start
    need(jobs.methods == task.methods, "route list")
    start = tick()
    samples = tuple(generate(task, seed, load) for seed, load in TRAINING)
    generation = tick() - start
    methods = controls(task, jobs)
    plan = None
    if clock is not None:
        gc.collect(0)
        start = clock()
        plan = jobs.tune(samples, group=group, **OPTIONS)
        elapsed = clock()-start
        info = receipt(plan, meta["revision"])
    elif replay:
        info = replay["receipt"]
        plan = jobs.restore(info["profile"].encode("ascii"), revision=meta["revision"], group=group)
        need([list(d) for d in plan.decisions] == info["decisions"] and
             plan.profile(meta["revision"]).decode("ascii") == info["profile"]
             and plan.elapsed_ns == 0 and not plan.timings, "restored policy")
        elapsed = 0
    if plan is not None:
        methods["learned"] = plan.apply
    for data, facts in zip(samples, meta["jobs"]):
        wanted = oracle(task, data)
        for fn in methods.values():
            check_job(facts, data, fn(data), wanted)
    if plan is None:
        return
    choices = dict(plan.decisions)
    del samples
    held = []
    for i, (seed, load) in enumerate(TEST):
        facts = meta["jobs"][len(TRAINING)+i]
        base = generate(task, seed, load)
        route = plan.name_for(base)
        need(route == choices.get(facts["group"], "reference"), "dispatch disagreement")
        wanted = oracle(task, base)
        order = schedule(task, i)
        ns = []
        for sequence in order if clock is not None else order[:1]:
            times = []
            for name in sequence:
                data = generate(task, seed, load)
                fn = methods[name]
                gc.collect(0)
                start = tick()
                output = fn(data)
                elapsed_ns = tick()-start
                times.append(elapsed_ns)
                check_job(facts, data, output, wanted)
                del data, output
            ns.append(times)
        held.append(dict(route=route, order=order, ns=ns))
    return dict(bind=bind, generate=generation, tune=elapsed, receipt=info, held=held)
