"""Shared clocks, answer verification and sealed records. No application imports."""

import gc
from hashlib import sha256
import json
import os
import platform
import re
import sys

from admission import windows
from literal_first import compile_auto
from patterns import collect, inspect, need, signature

METHODS = {"Direct": re.compile, "Auto": compile_auto}
STAGES = ("once", "series", "ready")
HASHSEED = "280173"
LIMIT = 3_800_000


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(obj):
    return sha256(wire(obj)).hexdigest()


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "record too large")
    env = json.loads(raw)
    need(env.keys() == {"record", "sha256"} and raw == wire(env)+b"\n"
         and env["sha256"] == digest(env["record"]), "record encoding or checksum")
    return env["record"]


def save(path, body):
    data = wire(dict(record=body, sha256=digest(body))) + b"\n"
    need(len(data) < LIMIT, "record too large")
    with path.open("xb") as out:
        out.write(data)
    print(path.name, digest(body), len(data), "bytes")


def runtime():
    need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
         and sys.dont_write_bytecode and sys.flags.no_site and not sys.flags.ignore_environment
         and os.environ.get("PYTHONHASHSEED") == HASHSEED and gc.isenabled()
         and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular GIL CPython 3.13 or 3.15 with PYTHONHASHSEED=280173 and -B -S")
    return dict(python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), hashseed=HASHSEED)


def orders(key, stage):
    def order(tag):
        return sorted(METHODS, key=lambda m: digest([key, stage, tag, m]))
    result = [order("warm")]
    for block in range(4):
        names = order(block)
        result.extend((names, names[::-1]))
    return result


def inspect_windows(job):
    raw, flags = job.source, job.flags
    direct, auto = re.compile(raw, flags), compile_auto(raw, flags)
    need(type(auto) is re.Pattern and (direct.flags, direct.groups, direct.groupindex) ==
         (auto.flags, auto.groups, auto.groupindex), "compiled metadata")
    if job.meta["shape"] == "Legacy":
        # The earlier protocol admits full-document scans only.
        return auto.pattern != raw
    text = job.docs[0]

    def snap(m):
        return (m.pos, m.endpos, signature(m)) if m is not None else None

    for pos, end in windows(job):
        args = text, pos, end
        need(tuple(map(snap, direct.finditer(*args))) == tuple(map(snap, auto.finditer(*args))),
             "bounded iteration")
        for kind in ("search", "match", "fullmatch"):
            need(snap(getattr(direct, kind)(*args)) == snap(getattr(auto, kind)(*args)),
                 "bounded " + kind)
    return auto.pattern != raw


def once(job, name, stage, tick):
    factory = METHODS[name]
    docs = job.docs[:1] if stage == "once" else job.docs
    expected = job.expected[:1] if stage == "once" else job.expected
    if tick is not None:
        re.purge()
    if stage == "ready":
        pattern = factory(job.source, job.flags)
    if tick is not None:
        gc.collect(0)
        begin = tick()
    if stage != "ready":
        pattern = factory(job.source, job.flags)
    held = collect(pattern.finditer, docs)
    if stage != "ready":
        del pattern
    if tick is not None:
        elapsed = tick()-begin
        need(type(elapsed) is int and elapsed > 0, "clock resolution")
    inspect(held, docs, expected)
    return elapsed if tick is not None else None


def measure(key, job, stages, tick):
    record = {"meta": dict(job.meta, changed=inspect_windows(job))}
    for stage in stages:
        if tick is not None:
            gc.collect()
        rounds = []
        schedule = orders(key, stage)
        for order in (schedule if tick is not None else schedule[:1]):
            row = []
            for name in order:
                try:
                    row.append([name, once(job, name, stage, tick)])
                except Exception as exc:
                    raise ValueError(f"failed {key} {name} {stage} pass {len(rounds)}") from exc
            rounds.append(row)
        if tick is not None:
            record[stage] = rounds
    return record


def verify_job(key, job, stages):
    need(job.keys() == {"meta", *stages}, "job fields")
    for stage in stages:
        for row, expected in zip(job[stage], orders(key, stage), strict=True):
            for pair, method in zip(row, expected, strict=True):
                need(type(pair) is list and len(pair) == 2 and pair[0] == method
                     and type(pair[1]) is int and pair[1] > 0, "duration or order")
    return job["meta"]


def medians(row, stage):
    values = {name: [] for name in METHODS}
    for rnd in row[stage][1:]:
        for name, duration in rnd:
            values[name].append(duration)
    def twice(series):
        ordered = sorted(series)
        return ordered[3]+ordered[4]
    return tuple(twice(values[name]) for name in METHODS)
