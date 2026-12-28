"""Fixed training contract, cheap input feature and exact duration replay."""
from itertools import count
import gc
import re

from pinned import need, wire

PROFILES = ("local", "turnover")
TRAIN = (743912867, 1260673619)
HELD = (505736713, 1930621193)
METHODS = ("reference", "integrated")
GUARDS = dict(rounds=4, min_gain=10, max_loss=20)


def similar(a, b, depth=2):
    """Bounded structural probe, inspecting at most three children at each level."""
    kind = type(a)
    if kind is not type(b):
        return False
    if kind not in (tuple, str, bytes):
        return a == b
    n = len(a)
    if n != len(b):
        return False
    if not n or kind is tuple and depth == 0:
        return True
    indices = range(n) if n < 3 else (0, n//2, n-1)
    if kind is tuple:
        hits = sum(similar(a[i], b[i], depth-1) for i in indices)
    else:
        hits = sum(a[i] == b[i] for i in indices)
    return hits*2 > len(indices)


def shape(payload):
    frames = payload[1] if len(payload) == 2 else payload
    return similar(frames[0], frames[-1])


POLICIES = {"Tuned": None, "Shape": shape}


def generated(app, seed):
    jobs = app.inputs(seed)
    need(type(jobs) is dict and all(type(k) is str for k in jobs)
         and tuple(jobs) == PROFILES, "profile names")
    return jobs


def training(app, seeds=TRAIN):
    out = []
    for seed in seeds:
        jobs = generated(app, seed)
        out.extend(jobs[key] for key in PROFILES)
    return tuple(out)


def alternative(app, factory):
    def integrated(payload):
        return app.integrated(factory(), payload)
    return integrated


def twice(times):
    a, b, c, d = sorted(times)
    return b + c


def decide(samples):
    """Independent integer check for a single nondeclining alternative."""
    ref = [twice(row[0]) for row in samples]
    alt = [twice(row[1]) for row in samples]
    if sum(alt)*100 > sum(ref)*(100-GUARDS["min_gain"]):
        return "reference"
    if any(a*100 > b*(100+GUARDS["max_loss"]) for a, b in zip(alt, ref)):
        return "reference"
    return "integrated" if sum(alt) < sum(ref) else "reference"


def valid_ns(value):
    return type(value) is int and 0 < value < 2**63


def validate(receipt, labels):
    need(set(receipt) == {"samples_ns", "fit_ns", "release_ns", "elapsed_ns", "log", "decisions"}
         and all(valid_ns(receipt[key]) for key in ("samples_ns", "fit_ns", "elapsed_ns"))
         and type(receipt["release_ns"]) is int and 0 <= receipt["release_ns"] < 2**63,
         "calibration costs")
    log = receipt["log"]
    need(type(log) is list and len(log) == 2*len(labels), "calibration coverage")
    groups = {}
    total = 0
    for i, label in enumerate(labels):
        samples = []
        for j, method in enumerate(METHODS):
            row = log[2*i+j]
            need(type(row) is list and len(row) == 4 and wire(row[:3]) == wire([i, label, method])
                 and type(row[3]) is list and len(row[3]) == GUARDS["rounds"]
                 and all(map(valid_ns, row[3])), "sample time or identity")
            samples.append(row[3])
            total += sum(row[3])
        groups.setdefault(wire(label), (label, []))[1].append(samples)
    expected = [[label, decide(rows)] for label, rows in groups.values()]
    need(wire(receipt["decisions"]) == wire(expected) and
         total <= receipt["elapsed_ns"] <= receipt["fit_ns"], "calibration rule or duration")


def name_for(receipt, label):
    for key, name in receipt["decisions"]:
        if wire(key) == wire(label):
            return name
    return "reference"


def tape(receipt):
    """Reconstruct alternating method order. Put all unmeasured overhead at the end."""
    tick = 0
    yield tick
    for i in range(len(receipt["log"])//2):
        for turn in range(GUARDS["rounds"]):
            first = (i+turn) % 2
            for method in (first, 1-first):
                yield tick
                tick += receipt["log"][2*i+method][3][turn]
                yield tick
    yield receipt["elapsed_ns"]


def fit(app, factory, tuner, integrated, group, *, clock=None, saved=None, inspect=None, seeds=TRAIN):
    """Train once. A clock runs the public API. Replay takes the same implementation's clock hook."""
    options = dict(group=group, **GUARDS)
    re.purge()
    gc.collect(0)
    if clock is not None:
        start = clock()
        examples = training(app, seeds)
        ready = clock()
        model = factory().tune(app.direct, {"integrated": integrated}, examples, **options)
        end = clock()
        costs = dict(samples_ns=ready-start, fit_ns=end-ready)
    else:
        examples = training(app, seeds)
        ticks = tape(saved) if saved else count()
        model = tuner(app.direct, {"integrated": integrated}, examples,
                      verify=False, clock=ticks.__next__, **options)
        if saved:
            need(next(ticks, None) is None, "unused replay time")
        costs = dict(samples_ns=1, fit_ns=model.elapsed_ns, release_ns=0)
        if saved:
            costs = {key: saved[key] for key in costs}
    if inspect:
        inspect(examples)
    if clock is not None:
        before = clock()
        del examples
        costs["release_ns"] = clock()-before
    receipt = dict(**costs, elapsed_ns=model.elapsed_ns,
                   log=[[i, label, name, list(ns)] for i, label, name, ns in model.timings],
                   decisions=[list(item) for item in model.decisions])
    if saved:
        need(wire(receipt) == wire(saved), "different tuning replay")
    return model, receipt


def expense(receipt, supplied=False):
    if supplied:
        return receipt["fit_ns"]
    return receipt["samples_ns"] + receipt["fit_ns"] + receipt["release_ns"]


def break_even(reference, tuned, cost):
    """Complete repeated mixes needed to pay cost. Inputs are sums of doubled medians."""
    saving = reference - tuned
    if saving <= 0:
        return None
    return (2*cost + saving-1)//saving
