"""Paired stream costs of ordered reductions for two different input interfaces."""
from __future__ import annotations

import argparse
from functools import lru_cache
import gc
from hashlib import sha256
from itertools import accumulate
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns as tick

HERE = Path(__file__).resolve().parent
FROZEN = HERE / "frozen"
ROOT = HERE.parents[2]
sys.path[:0] = [str(FROZEN), str(HERE)]

import controls
import scenarios
from speedups.accelerator import Accelerator
import speedups._edited

SCHEMA = "ordered-edits-v1"
HASH_SEED = "280173"
LOCK = HERE / "sources.json"
PACKAGE = ("__init__.py", "accelerator.py", "_edited.py")
FILES = ("trial.py", "scenarios.py", "controls.py", "tables.py", "test_trial.py",
         "PLAN.md", "README.md", *("frozen/speedups/" + f for f in PACKAGE))
GROUPS = {"snapshots": ("Full", "MemoFull", "Snapshots"),
          "splices": ("Blocks", "Specialist", "Edits")}
METHODS = GROUPS["snapshots"] + GROUPS["splices"]


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def digest(value):
    return sha256(wire(value)).hexdigest()


def fingerprint(values):
    # Every element is an exact int, bytes or a tuple thereof.
    h = sha256()
    for value in values:
        encoded = repr(value).encode("ascii")
        h.update(len(encoded).to_bytes(8, "big"))
        h.update(encoded)
    return h.hexdigest()


def save(path, value):
    data = wire({"record": value, "sha256": digest(value)}) + b"\n"
    need(len(data) < 2000000, "oversized file")
    with path.open("xb") as handle:
        handle.write(data)


def read(path):
    content = path.read_bytes()
    envelope = json.loads(content)
    need(envelope.keys() == {"record", "sha256"} and envelope["sha256"] == digest(envelope["record"])
         and content == wire(envelope) + b"\n", "noncanonical file or failed checksum")
    return envelope["record"]


def sources(compare_live=False):
    for obj, name in ((speedups, "__init__.py"), (speedups.accelerator, "accelerator.py"),
                      (speedups._edited, "_edited.py")):
        need(Path(obj.__file__).resolve() == FROZEN / "speedups" / name, "wrong package origin")
    for obj in (controls, scenarios):
        need(Path(obj.__file__).resolve() == HERE / (obj.__name__ + ".py"), "wrong helper origin")
    if compare_live:
        for name in PACKAGE:
            need((ROOT / "speedups" / name).read_bytes() == (FROZEN / "speedups" / name).read_bytes(),
                 "frozen file differs from checkout " + name)
    return {name: sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}


def schedule(job):
    names = sorted(METHODS, key=lambda m: digest([job, m]))
    rows = [[names[(i + j) % 6] for j in (0, 1, -1, 2, -2, 3)] for i in range(6)]
    warm = sorted(names, key=lambda m: digest(["warm", job, m]))
    return [warm] + sorted(rows, key=lambda row: digest([job, row]))


def oracle(name, rows):
    if name == "invoice":
        total = 0
        for quantity, price in rows:
            total += quantity * price
        return total
    if name == "receipts":
        total = 0
        for raw in rows:
            obj = json.loads(raw.decode("ascii"))
            net = -obj["discount"]
            for quantity, price in obj["lines"]:
                net += quantity * price
            cents, remainder = divmod(net * (10000 + obj["tax_bp"]), 10000)
            total += cents + (remainder >= 5000)
        return total
    if name == "balance":
        path = tuple(accumulate(rows, initial=0))
        return path[-1], min(path)
    if name == "robot":
        directions = (1, 1j, -1, -1j)
        z, heading = 0j, 1
        for cmd in rows:
            z += heading * (1 + cmd // 4)
            heading *= directions[cmd % 4]
        return int(z.real), int(z.imag), directions.index(heading)
    if name == "monitor":
        head = tail = longest = 0
        for i, bit in enumerate(rows):
            if bit:
                tail += 1
                longest = max(longest, tail)
                head += int(i == head)
            else:
                tail = 0
        return len(rows), head, tail, longest
    if name == "manifest":
        buf = bytearray()
        for row in rows:
            buf.extend(row)
            buf.append(10)
        return bytes(buf)
    if name == "peak":
        peak = -1
        for item in rows:
            if item > peak:
                peak = item
        return peak
    raise KeyError(name)


def exact(actual, expected):
    need(actual == expected and all(type(a) is type(e) and
         (type(a) is not tuple or all(type(x) is int for x in a))
         for a, e in zip(actual, expected, strict=True)), "incorrect ordered results or types")


def instrument(function, meter, kind):
    def counted(*args):
        meter[kind] += 1
        return function(*args)
    return counted


def execute(name, method, payload, meter=None):
    task = scenarios.TASKS[name]
    if method == "Full":
        yield from map(controls.FULL[name], payload)
        return
    if method == "Specialist":
        initial, frames = payload
        editor = controls.SPECIAL[name](initial)
        yield editor.answer
        for frame in frames:
            yield editor.update(frame)
        return

    project, merge = task.project, task.merge
    if meter is not None:
        meter.update(projected=0, merges=0)
        project = instrument(project, meter, "projected")
        merge = instrument(merge, meter, "merges")
    if method == "MemoFull":
        memo = lru_cache(maxsize=4096)(project)
        for rows in payload:
            yield controls.fold(name, rows, memo, merge, task.identity)
        if meter is not None:
            info = memo.cache_info()
            need(info.misses == meter["projected"], "memo count")
            meter.update(hits=info.hits, entries=info.currsize)
    elif method == "Blocks":
        initial, frames = payload
        blocks = controls.Blocks(initial, project, merge, task.identity)
        yield blocks.answer
        for frame in frames:
            yield blocks.update(frame)
    else:
        engine = Accelerator().edits(project, merge, task.identity)
        if method == "Snapshots":
            for rows in payload:
                yield engine.apply(rows)
        elif method == "Edits":
            initial, frames = payload
            yield engine.apply(initial)
            for frame in frames:
                yield engine.edit(*frame[0]) if len(frame) == 1 else engine.batch(frame)
        else:
            raise ValueError("unknown arm")
        if meter is not None:
            stats = engine.stats
            need((stats.projected, stats.merges) == (meter["projected"], meter["merges"]),
                 "reported and observed callback counts differ")
            meter.update(hits=stats.hits, reused=stats.reused, entries=stats.entries)


def specialist_work(name, docs, frames):
    # Declared units follow the specialist loops, never a cost exchange rate.
    incoming = len(docs[0]) + sum(len(data) for f in frames for _, _, data in f)
    if name in ("invoice", "receipts"):
        return {"charges_computed": incoming}
    if name == "balance":
        return {"balance_leaves_written": incoming}
    if name == "robot":
        visits = len(docs[0])
        for old, frame, new in zip(docs[:-1], frames, docs[1:], strict=True):
            visits += len(new) - min([len(old), *(a for a, _, _ in frame)])
        return {"commands_followed": visits}
    scanned = len(docs[0]) + sum(len(rows) for frame, rows in zip(frames, docs[1:], strict=True) if frame)
    if name == "manifest":
        return {"formatted": incoming, "lines_joined": scanned}
    return {"readings_scanned" if name == "peak" else "bits_split": scanned}


def inspect(name, payloads, expected):
    docs, (initial, frames) = payloads["Full"], payloads["Edits"]
    size = sum(map(len, docs))
    work = {method: {} for method in METHODS}
    for method in METHODS:
        held = list(execute(name, method, payloads[method], work[method]))
        exact(held, expected)
    work["Full"] = {"full_items": size}
    work["Specialist"] = specialist_work(name, docs, frames)
    for method in ("Snapshots", "Edits", "MemoFull"):
        counts = work[method]
        need(counts["projected"] + counts["hits"] + counts.get("reused", 0) == size,
             "projection accounting")
    inserted = sum(len(data) for frame in frames for _, _, data in frame)
    need(work["Blocks"]["projected"] == len(initial) + inserted, "block accounting")
    return work


def passes(name, order, payloads, expected, measure):
    ns = {method: [] for method in METHODS}
    for row in order if measure else order[:1]:
        for method in row:
            payload = payloads[method]
            if measure:
                gc.collect(0)
                start = tick()
            stream = execute(name, method, payload)
            held = [next(stream)]
            if measure:
                first = tick()
            held.extend(stream)
            del stream
            if measure:
                stop = tick()
                ns[method].append([stop - start, first - start])
            exact(held, expected)
            del held
    return ns


def job(name, seed, action, small=False):
    initial, frames = scenarios.stream(name, seed, small)
    docs = scenarios.snapshots(initial, frames)
    other = list(initial)
    for frame, doc in zip(frames, docs[1:], strict=True):
        for a, b, data in frame:
            other[a:b] = data
        need(tuple(other) == doc, "mismatched snapshot delivery")
    expected = [oracle(name, rows) for rows in docs]
    payloads = (dict.fromkeys(GROUPS["snapshots"], docs)
                | dict.fromkeys(GROUPS["splices"], (initial, frames)))
    key = f"{name}/{seed}"
    metadata = dict(initial=len(initial), answers=len(docs), full_items=sum(map(len, docs)),
                    inserted=sum(len(z) for f in frames for _, _, z in f),
                    removed=sum(b - a for f in frames for a, b, _ in f),
                    triples=sum(map(len, frames)), empty=sum(not d for d in docs),
                    repeats=sum(a == b for a, b in zip(docs, docs[1:])),
                    splices=fingerprint((initial, *frames)), snapshots=fingerprint(docs),
                    replies=fingerprint(expected))
    order = schedule(key)
    row = dict(input=metadata, order=order)
    if action != "freeze":
        times = passes(name, order, payloads, expected, action == "measure")
        if action == "measure":
            row["ns"] = times
    row["work"] = inspect(name, payloads, expected)
    return key, row


def conduct(action, small=False):
    need(action in ("freeze", "measure", "check"), "action")
    cases = [(n, s) for n in scenarios.TASKS for s in scenarios.SEEDS]
    return dict(job(name, seed, action, small) for name, seed in sorted(cases, key=digest))


def environment():
    need(sys.implementation.name == "cpython" and not sys.flags.ignore_environment
         and getattr(sys, "_is_gil_enabled", lambda: True)() and gc.isenabled() and __debug__,
         "need ordinary GIL CPython, environment, gc and assertions")
    return dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=os.environ.get("PYTHONHASHSEED"))


def runtime(value):
    need(type(value) is dict and value.keys() == {"python", "machine", "os", "hash_seed"}
         and all(type(v) is str and v for v in value.values()) and value["hash_seed"] == HASH_SEED
         and value["python"].split(".")[:2] in (["3", "13"], ["3", "15"])
         and len(value["python"].split(".")) == 3 and value["python"].split(".")[2].isdigit(),
         "runtime and seed")
    return value


def lock():
    fixed = read(LOCK)
    keys = sorted([(n, s) for n in scenarios.TASKS for s in scenarios.SEEDS], key=digest)
    sequence = [f"{name}/{seed}" for name, seed in keys]
    need(fixed.keys() == {"schema", "files", "sequence", "jobs"} and fixed["schema"] == SCHEMA
         and fixed["files"] == sources() and fixed["sequence"] == sequence
         and set(sequence) == fixed["jobs"].keys(), "source or stream drift")
    return fixed


def validate(data, fixed):
    need(data.keys() == {"schema", "manifest", "sequence", "runtime", "jobs"}
         and data["schema"] == SCHEMA and data["manifest"] == digest(fixed)
         and data["sequence"] == fixed["sequence"] and data["jobs"].keys() == fixed["jobs"].keys(),
         "source lock or job coverage")
    runtime(data["runtime"])
    for key, row in data["jobs"].items():
        need(row.keys() == {"input", "order", "ns", "work"} and row["ns"].keys() == set(METHODS)
             and row["order"] == schedule(key)
             and wire({k: v for k, v in row.items() if k != "ns"}) == wire(fixed["jobs"][key]),
             "inputs, outputs, schedule or work " + key)
        for pairs in row["ns"].values():
            need(type(pairs) is list and len(pairs) == 7 and all(type(p) is list and len(p) == 2
                 and type(p[0]) is type(p[1]) is int and 0 < p[1] <= p[0] for p in pairs),
                 "duration pairs " + key)
    return data


def verify(data):
    return validate(data, lock())


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    for op in ("freeze", "check", "measure"):
        actions.add_argument("--" + op, action="store_true")
    for op in ("verify", "replay"):
        actions.add_argument("--" + op, nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.measure != bool(args.out):
        parser.error("--measure needs --out NEW.json")
    if args.freeze:
        need(not LOCK.exists(), "already frozen")
        files = sources(compare_live=True)
        jobs = conduct("freeze")
        need(files == sources(compare_live=True), "sources changed")
        fixed = dict(schema=SCHEMA, files=files, sequence=list(jobs), jobs=jobs)
        save(LOCK, fixed)
        print("frozen", digest(fixed))
        return
    fixed = lock()
    for path in args.verify or args.replay or ():
        record = validate(read(path), fixed)
        print("verified", digest(record))
    if args.verify:
        return
    if args.measure:
        need(not args.out.exists() and not args.out.is_symlink(), "choose an unused output")
        env = runtime(environment())
        jobs = conduct("measure")
        data = dict(schema=SCHEMA, manifest=digest(fixed), runtime=env, sequence=list(jobs), jobs=jobs)
        need(fixed == lock(), "source changed during measurement")
        save(args.out, validate(data, fixed))
        print("recorded", digest(data))
    else:
        jobs = conduct("check")
        need(list(jobs) == fixed["sequence"] and wire(jobs) == wire(fixed["jobs"])
             and fixed == lock(), "replay mismatch")
        print("checked", len(jobs), "paired streams")


if __name__ == "__main__":
    main()
