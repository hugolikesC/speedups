"""Transfer a fixed choice of checked writer to ordinary UTF-8 dictionary streams."""
from __future__ import annotations

import argparse
import gc
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sequence_trials as t

EXTERNAL = {"orjson": "3.13.0", "ujson": "5.13.0"}
CONTROLS = ("json", *EXTERNAL)
NATIVE, PYTHON = ("A", "B", "E"), ("D", "H")
CANDIDATES = tuple(sorted((*NATIVE, *PYTHON)))
METHODS = (*CONTROLS, *CANDIDATES)
SEEDS = {"development": (240179, 831577), "test": (417839, 933073), "project": (0,)}
SIZE = {"development": 12, "test": 22, "project": 3}
FAMILIES = "IJKLMNOPQRS"


def orders(key):
    study = SimpleNamespace(DIRECT=CONTROLS[:2], BLOCKS=1)
    names = dict(zip((*study.DIRECT, *t.CANDIDATES), METHODS, strict=True))
    return [[names[m] for m in row] for row in t.orderings(study, key)]


def pins():
    paths = ["trial.py", "PLAN.md", "development.py", "build.py", "../sequence_trials.py",
             "C/analysis.py", "F/validate.py", "G/audit.py", "project/project.py"]
    paths += [m + "/objects.c" for m in NATIVE] + [m + "/objects.py" for m in PYTHON]
    return {p: t.digest((HERE / p).read_bytes()) for p in paths}


def evidence(group):
    frozen = pins()
    t.need(frozen == t.read(HERE / "sources.json"), "study methods")
    if group == "test":
        for m in FAMILIES:
            path = m + "/records.py"
            frozen[path] = t.digest((HERE / path).read_bytes())
    return frozen


def candidates(root):
    factories, builds, types = {}, {}, set()
    build = t.module(HERE, "build.py").build
    for method in NATIVE:
        start = perf_counter_ns()
        binary = build(method, root / method)
        ready = perf_counter_ns()
        spec = util.spec_from_file_location(method + "._fastobjects", binary)
        ext = util.module_from_spec(spec)
        spec.loader.exec_module(ext)
        end = perf_counter_ns()
        writer = ext.make()
        t.need(type(writer) not in types and writer.encode({"a": True}) == b'{"a":true}', method)
        types.add(type(writer))
        factories[method] = ext.make
        builds[method] = dict(binary_sha256=t.digest(binary.read_bytes()),
                              build_ns=ready-start, load_ns=end-ready)
    for method in PYTHON:
        factories[method] = t.module(HERE, method + "/objects.py").make
    return factories, builds


def audit(root):
    factories, _ = candidates(root)
    exercise = t.module(HERE, "G/audit.py").exercise
    reference = None
    for label in CANDIDATES:
        totals = exercise(factories[label])
        t.need(type(totals) is dict and totals and all(type(v) is int for v in totals.values()), label)
        if reference is None:
            reference = totals
        t.need(totals == reference, "different check counts")
        print(label, totals)


def methods(root):
    import orjson
    import ujson
    for lib in (orjson, ujson):
        t.need(lib.__version__ == EXTERNAL[lib.__name__], lib.__name__)
    writers, builds = candidates(root)
    standard = json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                                check_circular=False, separators=(",", ":")).encode
    ultra = ujson.dumps

    def standard_bytes(record):
        return standard(record).encode("utf-8")

    def ultra_bytes(record):
        return ultra(record, ensure_ascii=False, escape_forward_slashes=False).encode("utf-8")

    direct = {"json": standard_bytes, "orjson": orjson.dumps, "ujson": ultra_bytes}

    def bind(label):
        if label in direct:
            return direct[label]
        return writers[label]().encode
    return bind, builds


def signature(records):
    # ASCII repr for these exact built-ins encodes insertion order and distinguishes 1 from True.
    return t.digest(ascii(records).encode("ascii"))


def streams(group):
    locations = {"development": ("development.py",), "project": ("project/project.py",),
                 "test": tuple(m + "/records.py" for m in FAMILIES)}
    for path in locations[group]:
        generate = t.module(HERE, path).cases
        for seed in SEEDS[group]:
            data = generate(seed)
            n = {"development": 6, "test": 1, "project": 3}[group]
            t.need(type(data) is dict and len(data) == n, path)
            for label, records in sorted(data.items()):
                t.need(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", label), label)
                prefix = path[0] + "/" if group == "test" else ""
                key = prefix + label + ("/" + str(seed) if group != "project" else "")
                yield key, records


def samples(group):
    validator = t.module(HERE, "F/validate.py")
    describe = t.module(HERE, "C/analysis.py").describe
    for key, records in streams(group):
        before = signature(records)
        if group == "project":
            typed = None
            expected = [json.dumps(x, ensure_ascii=False, allow_nan=False,
                                   separators=(",", ":")).encode("utf-8") for x in records]
        else:
            expected, typed = validator.validate(records), validator.digest(records)
        summary = describe(records)
        # Object sharing can differ between interpreter builds. Report only value properties.
        stats = {k: v for k, v in summary.items() if not k.endswith("_refs")}
        t.need(stats["frames"] == len(records) and stats["wire_bytes"] == sum(map(len, expected))
               and stats["fields"] == sum(map(len, records)) and stats["history_complete"] == 1, key)
        t.need(before == signature(records), "preparation mutation")
        info = dict(input_sha256=before, typed_sha256=typed, stats=stats,
                    output_sha256=t.digest(b"".join(expected)))
        yield key, records, expected, info


def excluded(bind, records, expected):
    failures = {}
    for method in EXTERNAL:
        send = bind(method)
        for i, (record, reply) in enumerate(zip(records, expected, strict=True)):
            try:
                got = send(record)
            except (ValueError, OverflowError, TypeError) as error:
                failures[method] = dict(frame=i, issue=type(error).__name__)
                break
            if type(got) is not bytes or got != reply:
                failures[method] = dict(frame=i, issue="different-bytes")
                break
    return failures


def timed(records, bind, label):
    inputs = iter(records)
    start = perf_counter_ns()
    send = bind(label)
    first = send(next(inputs))
    ready = perf_counter_ns()
    replies = [first]
    replies.extend(map(send, inputs))
    del send
    return [ready-start, perf_counter_ns()-start], replies


def check(replies, expected, records, info, key, label):
    t.need(len(replies) == len(expected), (key, label, "reply count"))
    for frame, (value, ref) in enumerate(zip(replies, expected)):
        t.need(type(value) is bytes and value == ref, (key, label, frame))
    t.need(signature(records) == info["input_sha256"], (key, label, "mutation"))


def costs(data, column=1):
    rows = {}
    for key, case in data["cases"].items():
        ns = {m: median(r["ns"][m][column] for r in case["rounds"][1:])
              for m in METHODS if m not in case["excluded"]}
        ns["Best"] = min(ns[m] for m in CONTROLS if m in ns)
        rows[key] = ns
    return rows


def choose(dev):
    t.need(dev["group"] == "development", "development record")
    rows = costs(dev)
    totals = {m: sum(row[m] for row in rows.values()) for m in CANDIDATES}
    winner = min(CANDIDATES, key=lambda m: (totals[m], m))
    return dict(selected=winner, totals_ns=totals, development_sha256=dev["sha256"],
                sources_sha256=t.fingerprint(dev["sources"]))


def selection(group):
    if group == "development":
        return None
    decision = choose(verify(t.read(HERE / "development.json")))
    t.need(decision == t.read(HERE / "choice.json"), "frozen selection")
    return decision


def collect(root, group):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    choice = selection(group)
    bind, builds = methods(root)
    record = dict(group=group, choice=choice, versions=EXTERNAL, seeds=list(SEEDS[group]),
                  builds=builds, sources=evidence(group), hash_seed=t.HASH_SEED,
                  python=platform.python_version(), implementation=platform.python_implementation(),
                  system=platform.system(), machine=platform.machine(), cases={})
    for key, records, expected, info in samples(group):
        print(group, key, file=sys.stderr, flush=True)
        skip = excluded(bind, records, expected)
        passes = []
        gc.collect()
        for order in orders(key):
            ns = {}
            for name in order:
                if name in skip:
                    continue
                gc.collect(0)
                ns[name], replies = timed(records, bind, name)
                check(replies, expected, records, info, key, name)
                del replies
            passes.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        record["cases"][key] = dict(info=info, excluded=skip, rounds=passes)
    record["sha256"] = t.fingerprint(record)
    return verify(record, bind)


def verify(data, bind=None):
    t.need(t.fingerprint({k: v for k, v in data.items() if k != "sha256"}) == data["sha256"],
           "record digest")
    group = data["group"]
    t.need(group in SEEDS and data["seeds"] == list(SEEDS[group]), "seed list")
    t.need(data["sources"] == evidence(group) and data["hash_seed"] == t.HASH_SEED, "sources")
    t.need(data["choice"] == selection(group) and data["versions"] == EXTERNAL, "selection")
    t.need(data["implementation"] == "CPython" and data["python"].startswith("3.13."), "runtime")
    t.need(set(data["builds"]) == set(NATIVE), "builds")
    for entry in data["builds"].values():
        t.need(len(bytes.fromhex(entry["binary_sha256"])) == 32 and
               all(type(entry[k]) is int and entry[k] > 0 for k in ("build_ns", "load_ns")), "binary")
    seen = set()
    for key, records, expected, info in samples(group):
        t.need(key not in seen, "non-unique key")
        seen.add(key)
        rec = data["cases"][key]
        t.need(rec["info"] == info, (key, "input or output"))
        skip = rec["excluded"]
        if bind is not None:
            t.need(skip == excluded(bind, records, expected), (key, "compatibility"))
        t.need(set(skip) <= set(EXTERNAL), "exclusions")
        for item in skip.values():
            t.need(type(item["frame"]) is int and 0 <= item["frame"] < len(records)
                   and item["issue"] in {"different-bytes", "UnicodeEncodeError", "TypeError",
                                         "JSONEncodeError", "ValueError", "OverflowError"}, key)
        for row, order in zip(rec["rounds"], orders(key), strict=True):
            t.need(order == row["order"] and row["checked"] == info["output_sha256"]
                   and set(row["ns"]) == set(METHODS) - set(skip), "order or digest")
            for first, whole in row["ns"].values():
                t.need(type(first) is type(whole) is int and 0 < first < whole, "timers")
        if bind is not None:
            for label in METHODS:
                if label not in skip:
                    replies = list(map(bind(label), records))
                    check(replies, expected, records, info, key, label)
    t.need(seen == set(data["cases"]) and len(seen) == SIZE[group], "group size")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--audit", action="store_true")
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--measure", choices=SEEDS)
    action.add_argument("--choose", type=Path)
    action.add_argument("--verify", type=Path, nargs="+")
    action.add_argument("--replay", type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (args.measure or args.choose or args.freeze) and (not args.out or args.out.exists()):
        parser.error("use a new --out file")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.freeze:
            t.save(args.out, pins())
        elif args.audit:
            audit(root)
        elif args.choose:
            t.save(args.out, choose(verify(t.read(args.choose))))
        elif args.measure:
            t.save(args.out, collect(root, args.measure))
        else:
            bind = methods(root)[0] if args.replay else None
            for path in args.replay or args.verify:
                verify(t.read(path), bind)
                print("Replayed" if bind else "Verified", path.name)


if __name__ == "__main__":
    main()
