"""Freeze sources and answers, measure independent streams, verify and replay."""
import argparse
import gc
import os
from pathlib import Path
import platform
import re
import sys
import sysconfig
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures import SEEDS, SPECS, STAGES, digest, inputs, reference
from methods import CAPACITY, METHODS, check, counts, ensure, run
import release as r

COMMIT = "940c2f9eafeca5cba0f15d1fde9f8440626867d4"
PACKAGE = "801a6295257a631c9d890778c398b729ff077dd370ce1f605d818f34d2033162"
FORMAT = "finite-domains-1"
HASH_SEED = "473195"
ROUNDS = 8


def jobs():
    """The prefix is a fresh shorter stream, never a timer inside the full one."""
    data = {}
    for spec in SPECS:
        for seed in SEEDS:
            payload = inputs(spec, seed)
            replies = reference(spec, payload)
            key = f"{spec.name}/{seed}"
            data[key+"/full"] = (spec, payload, replies)
            if spec.frames > 1:
                data[key+"/first"] = (spec, (payload[0], payload[1][:1]), replies[:1])
    return {k: data[k] for k in sorted(data, key=lambda name: r.stamp([FORMAT, name]))}


def meta(spec, payload, expected):
    initial, frames = payload
    fields = dict(initial)
    effective = 0
    for _, changes in frames:
        effective += sum(fields[key] != value for key, value in changes)
        fields.update(changes)
    return dict(input=digest(payload), answer=digest(expected), family=spec.family,
                frames=len(frames), items=sum(len(x) for x, _ in frames),
                distinct=len({x for keys, _ in frames for x in keys}), effective=effective,
                returned=sum(map(len, expected)))


def manifest(data, hashes):
    ensure(r.stamp(hashes) == PACKAGE, "package release changed")
    return dict(format=FORMAT, commit=COMMIT, package=hashes, scripts=r.scripts(),
                seeds=SEEDS, specs=SPECS, methods=METHODS, capacity=CAPACITY,
                rounds=ROUNDS, hash_seed=HASH_SEED, sequence=list(data),
                jobs={key: meta(*job) for key, job in data.items()})


def locked(data):
    pin = r.read(r.HERE/"sources.json")
    hashes = pin["package"]
    ensure(hashes and all(re.fullmatch("[0-9a-f]{64}", v) for v in hashes.values())
           and r.wire(pin) == r.wire(manifest(data, hashes)), "changed inputs, scripts or answers")
    return pin


def schedule(key):
    def order(role, seq):
        return sorted(seq, key=lambda x: r.stamp([FORMAT, key, role, x]))

    rounds = [order("warm", METHODS)]
    for block in range(2):
        names = order(f"names{block}", METHODS)
        rows = [[names[(i+j) % 4] for j in (0, 1, 3, 2)] for i in range(4)]
        rounds.extend(order(f"rows{block}", rows))
    return rounds


def fresh(payload):
    initial, frames = payload
    return (tuple(iter(initial)), tuple(
        (memoryview(keys).tobytes() if type(keys) is bytes else tuple(iter(keys)), tuple(iter(changes)))
        for keys, changes in frames))


def execute(data, factory, clock=None):
    rows = {}
    for key, (spec, payload, expected) in data.items():
        order = schedule(key)
        ns = []
        for sequence in (order if clock else order[:1]):
            readings = []
            for name in sequence:
                arg = fresh(payload)
                if clock:
                    gc.collect(0)
                    before = clock()
                    result = run(name, factory, spec, arg)
                    elapsed = clock() - before
                    ensure(elapsed > 0, "insufficient timer resolution")
                    readings.append(elapsed)
                else:
                    result = run(name, factory, spec, arg)
                check(result, expected)
                del result, arg
            if readings:
                ns.append(readings)
        work = {name: counts(name, factory, spec, payload, expected) for name in METHODS[:-1]}
        rows[key] = dict(order=order, ns=ns, work=work)
    return rows


def runtime():
    ensure(sys.implementation.name == "cpython" and gc.isenabled() and sys.flags.no_site and
           not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED
           and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
           and getattr(sys, "_is_gil_enabled", lambda: True)(),
           "measure with regular CPython 3.13 or 3.15 and PYTHONHASHSEED=473195 -B -S")
    return dict(python=platform.python_version(), os=platform.system(),
                machine=platform.machine(), hash_seed=HASH_SEED)


def logical(rows):
    return {key: dict(row, ns=[]) for key, row in rows.items()}


def validate(record, data, pin):
    env, rows = record["runtime"], record["rows"]
    ensure(record.keys() == {"runtime", "freeze", "rows"} and
           record["freeze"] == r.stamp(pin) and rows.keys() == data.keys(), "record identity")
    ensure(env.keys() == {"python", "os", "machine", "hash_seed"} and
           re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]) and
           re.fullmatch(r"[A-Za-z0-9._-]{1,32}", env["machine"]) and
           env["os"] in ("Darwin", "Linux") and env["hash_seed"] == HASH_SEED, "runtime")
    for key, (spec, (_, frames), _) in data.items():
        row = rows[key]
        ensure(row.keys() == {"order", "ns", "work"} and row["order"] == schedule(key)
               and row["work"].keys() == set(METHODS[:-1]), "method coverage or order")
        ns = row["ns"]
        ensure(type(ns) is list and len(ns) == ROUNDS+1 and all(
            type(values) is list and len(values) == len(METHODS)
            and all(type(v) is int and 0 < v < 2**63 for v in values) for values in ns), "durations")
        info = pin["jobs"][key]
        for method, trace in row["work"].items():
            ensure(type(trace) is list and len(trace) == len(frames), "trace length")
            for (keys, _), calls in zip(frames, trace):
                limit = spec.size if method == "Domain" else len(keys)
                ensure(type(calls) is list and len(calls) == len(STAGES[spec.task])
                       and all(type(c) is int and 0 <= c <= calls[0] <= limit for c in calls),
                       "callback evidence")
                if method == "Direct":
                    ensure(set(calls) == {limit}, "direct call count")
                if method == "Memo":
                    ensure(len(set(calls)) == 1 and calls[0] <= len(set(keys)), "memo call count")
            ensure(sum(step[0] for step in trace) >= info["distinct"], "incomplete coverage")
    return env["python"].rsplit(".", 1)[0]


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = cli.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "measure", "check"):
        action.add_argument("--"+name, action="store_true")
    for name in ("verify", "replay"):
        action.add_argument("--"+name, type=Path, nargs="+", metavar="FILE")
    cli.add_argument("--source", type=Path, help="local copy of the pinned speedups package directory")
    cli.add_argument("--out", type=Path, metavar="NEW")
    args = cli.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        cli.error("use -B without -O")
    if args.measure != bool(args.out) or (args.out and (
            args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir())):
        cli.error("--measure requires --out with an unused path")
    if args.source and (args.freeze or args.verify):
        cli.error("use --source with --check, --measure or --replay")
    data = jobs()
    if args.freeze:
        r.save(r.HERE/"sources.json", manifest(data, r.hashes(r.archive(COMMIT))))
        return
    pin = locked(data)
    files = args.verify or args.replay or []
    records = [r.read(path) for path in files]
    for record in records:
        validate(record, data, pin)
    if len(records) > 1:
        ensure(all(logical(row["rows"]) == logical(records[0]["rows"]) for row in records),
               "different work across recordings")
    if args.verify:
        print("Verified structure, inputs and reference answers for", len(records), "recordings")
        return
    env = runtime() if args.measure else None
    with r.engine(r.sources(COMMIT, PACKAGE, args.source)) as factory:
        rows = execute(data, factory, perf_counter_ns if args.measure else None)
    ensure(r.scripts() == pin["scripts"], "changed runner")
    if args.measure:
        record = dict(runtime=env, rows=rows, freeze=r.stamp(pin))
        validate(record, data, pin)
        r.save(args.out, record)
    else:
        for record in records:
            ensure(logical(record["rows"]) == rows, "reply or work replay changed")
        print("Checked", len(rows), "jobs and", len(records), "recordings without timing")


if __name__ == "__main__":
    main()
