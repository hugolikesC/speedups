"""Common schedule, timing and record checks for sequential byte edits."""
from __future__ import annotations

import gc
from hashlib import sha256
import math
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns
from types import SimpleNamespace

import sequence_trials as t

DESIGNS = ("A", "B", "D", "E", "H")
GROUPS = "IJKLMNOPQRS"


def orders(key, methods):
    t.need(len(methods) == len(set(methods)) == 8, "eight distinct method names")
    study = SimpleNamespace(DIRECT=("one", "two"), BLOCKS=1)
    names = dict(zip((*study.DIRECT, *t.CANDIDATES), methods, strict=True))
    return [[names[k] for k in row] for row in t.orderings(study, key)]


def inputs(initial, edits):
    h = sha256()

    def put(data):
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)

    put(initial)
    for start, stop, data in edits:
        put(start.to_bytes(8, "big") + stop.to_bytes(8, "big") + data)
    return h.hexdigest()


def answers(replies, encode):
    h = sha256()
    for reply in replies:
        blob = encode(reply)
        h.update(len(blob).to_bytes(8, "big"))
        h.update(blob)
    return h.hexdigest()


def timed(factory, edits):
    """Load modules and prepare initial arguments outside the measurement."""
    gc.collect(0)
    start = perf_counter_ns()
    engine = factory()
    replies = [engine.value()]
    first = perf_counter_ns()
    for left, right, data in edits:
        replies.append(engine.replace(left, right, data))
    del engine
    stop = perf_counter_ns()
    return (stop-start, first-start), replies


def compare(got, expected, encode, label):
    t.need(len(got) == len(expected), f"{label} answer count")
    for i, (a, b) in enumerate(zip(got, expected, strict=True)):
        t.need(encode(a) == b, f"{label} at revision {i}")


def exercise(key, factories, edits, expected, encode, clock=False):
    """Call factories without exposing the rest of the edit stream."""
    stamps = list(map(encode, expected))
    if not clock:
        for label, factory in factories.items():
            engine = factory()
            replies = [engine.value()]
            for i, (left, right, data) in enumerate(edits, 1):
                replies.append(engine.replace(left, right, data))
                t.need(encode(engine.value()) == stamps[i], f"{key} {label} value {i}")
            del engine
            compare(replies, stamps, encode, f"{key} {label}")
            del replies
        return
    schedule = orders(key, factories)
    times = {label: [] for label in factories}
    for index, row in enumerate(schedule):
        for label in row:
            pair, replies = timed(factories[label], edits)
            compare(replies, stamps, encode, f"{key} {label}")
            del replies
            if index:
                times[label].append(pair)
    return dict(order=schedule, ns=times)


def twice_median(case, name, field=0):
    values = sorted(pair[field] for pair in case["ns"][name])
    t.need(len(values) == 8, "balanced pass count")
    return values[3] + values[4]


def winner(cases):
    # The product of the Whole medians is the same for every candidate.
    # Integer arithmetic preserves ties over all streams and runtimes.
    products = {label: math.prod(twice_median(case, label) for case in cases.values())
                for label in DESIGNS}
    return min(DESIGNS, key=lambda name: (products[name], name)), products


def platform_info():
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           f"run with PYTHONHASHSEED={t.HASH_SEED} and without -I or -E")
    t.need(__debug__ and gc.isenabled() and sys.implementation.name == "cpython" and
           getattr(sys, "_is_gil_enabled", lambda: True)(), "use checked GIL CPython")
    return dict(python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), hash_seed=t.HASH_SEED)


def check_platform(env):
    t.need(set(env) == {"python", "machine", "os", "hash_seed"} and
           env["hash_seed"] == t.HASH_SEED and re.fullmatch(r"3\.\d+\.\d+", env["python"]) and
           all(type(v) is str and re.fullmatch(r"[A-Za-z0-9._-]+", v) for v in env.values()),
           "environment")


def check_times(key, case, methods):
    t.need(case["order"] == orders(key, methods), key + " order")
    t.need(set(case["ns"]) == set(methods), key + " methods")
    for label, values in case["ns"].items():
        t.need(type(values) is list and len(values) == 8, key + " repetitions")
        for total, setup in values:
            t.need(type(total) is type(setup) is int and 0 < setup <= total,
                   f"{key} {label} clock")


def pins(folder, names):
    return {name: t.digest((Path(folder) / name).read_bytes()) for name in sorted(names)}


def seal(record):
    return dict(record=record, sha256=t.fingerprint(record))


def unseal(data):
    t.need(set(data) == {"record", "sha256"} and
           data["sha256"] == t.fingerprint(data["record"]), "record digest")
    return data["record"]
