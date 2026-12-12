"""Test four bindings per external library, rejecting any change of wire format."""
from __future__ import annotations

import argparse
import gc
import json
import os
import platform
from operator import itemgetter
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "next"))
import select_rows as study
from select_rows import old, t

LIBRARIES = {"orjson": "3.13.0", "ujson": "5.13.0"}
WRAPPERS = ("Zip", "Same", "Rows", "Changes")
METHODS = ("Special", "Whole", "Original", "Picked", *WRAPPERS)
GROUPS = ("development", "test")


def serializer(name):
    if name == "orjson":
        import orjson
        t.need(orjson.__version__ == LIBRARIES[name], "orjson version")
        encode, newline = orjson.dumps, orjson.OPT_APPEND_NEWLINE
        return lambda rows: encode(rows, option=newline)
    import ujson
    t.need(ujson.__version__ == LIBRARIES[name], "ujson version")
    encode = ujson.dumps
    return lambda rows: (encode(rows, ensure_ascii=True, escape_forward_slashes=False)
                         + "\n").encode("ascii")


def wrapper(method, names, encode):
    order = sorted(range(len(names)), key=names.__getitem__)
    ordered = [names[i] for i in order]
    pick = None if all(i == j for i, j in enumerate(order)) else itemgetter(*order)
    if method == "Zip":
        if pick is None:
            return lambda values: encode(list(zip(ordered, values)))
        return lambda values: encode(list(zip(ordered, pick(values))))
    previous = reply = None
    if method == "Same":
        def same(values):
            nonlocal previous, reply
            if previous != values:
                reply = encode(list(zip(ordered, pick(values) if pick else values)))
                previous = values
            return reply
        return same
    pairs = [[name, None] for name in ordered]
    if method == "Rows":
        def update(values):
            for row, value in zip(pairs, pick(values) if pick else values):
                row[1] = value
            return encode(pairs)
        return update
    t.need(method == "Changes", "method")

    def change(values):
        nonlocal previous, reply
        if values != previous:
            if previous is None:
                for row, index in zip(pairs, order):
                    row[1] = values[index]
            else:
                for row, index in zip(pairs, order):
                    if values[index] != previous[index]:
                        row[1] = values[index]
            reply = encode(pairs)
            previous = values
        return reply
    return change


def mismatch(names, frames, encode, expected):
    send = wrapper("Zip", names, encode)
    for i, (frame, correct) in enumerate(zip(frames, expected, strict=True)):
        try:
            wire = send(frame)
        except (ValueError, TypeError, OverflowError) as error:
            return dict(frame=i, issue=type(error).__name__)
        if wire != correct:
            return dict(frame=i, issue="different-bytes")
    return None


def binder(names, special, makers, choice, encode):
    regular = study.binder(names, special, makers, choice)

    def bind(method):
        if method in WRAPPERS:
            return wrapper(method, names, encode)
        return regular(method)
    return bind


def schedule(key):
    mapping = dict(zip(old.SCALAR, METHODS, strict=True))
    return [[mapping[m] for m in order] for order in old.orders("test", key)]


def pins():
    return {"script": t.digest(Path(__file__).read_bytes()),
            "plan": t.digest((HERE / "PLAN.md").read_bytes()),
            "methods": t.digest((study.HERE / "sources.json").read_bytes()),
            "groups": {g: t.fingerprint(study.evidence(g)) for g in GROUPS}}


def packets():
    for group in GROUPS:
        for key, names, frames, special, expected in study.cases(group):
            info = old.scalar_spec(names, frames, expected)
            yield group + "/" + key, names, frames, expected, special, info


def measure(root):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    choice = study.selection("test")
    makers, builds = study.factories(root, choice)
    data = dict(choice=choice, versions=LIBRARIES, sources=pins(), python=platform.python_version(),
                system=platform.system(), machine=platform.machine(), implementation=platform.python_implementation(),
                hash_seed=t.HASH_SEED, builds=builds, cases={})
    for name in LIBRARIES:
        encode = serializer(name)
        results = data["cases"][name] = {}
        for k, names, frames, expected, special, info in packets():
            diff = mismatch(names, frames, encode, expected)
            rec = results[k] = dict(info=info, excluded=diff, rounds=[])
            if diff:
                continue
            print(name, k, file=sys.stderr, flush=True)
            signature = lambda: old.signature(names, frames)
            bind = binder(names, special, makers, choice, encode)
            gc.collect()
            for order in schedule(k):
                ns = {}
                for method in order:
                    gc.collect(0)
                    ns[method], answers = old.timed(frames, bind, method)
                    old.check(answers, expected, signature, info, k, method)
                    del answers
                rec["rounds"].append(dict(order=order, ns=ns, checked=info["output_sha256"]))
    data["sha256"] = t.fingerprint(data)
    verify(data)
    return data


def verify(data, replay=None):
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    t.need(data["versions"] == LIBRARIES and data["sources"] == pins()
           and data["hash_seed"] == t.HASH_SEED and set(data["cases"]) == set(LIBRARIES), "inputs")
    t.need(data["python"].startswith("3.13.") and data["implementation"] == "CPython", "runtime")
    t.need(data["choice"] == study.selection("test"), "selected writer")
    labels = {"Original", data["choice"]["selected"]}
    t.need(set(data["builds"]) == labels, "built writers")
    for entry in data["builds"].values():
        t.need(len(entry["binary_sha256"]) == 64 and all(type(entry[k]) is int and entry[k] > 0
               for k in ("build_ns", "load_ns")), "binary")
    seen = set()
    encoders = {} if replay is None else {name: serializer(name) for name in LIBRARIES}
    for k, names, frames, expected, special, info in packets():
        seen.add(k)
        for name in LIBRARIES:
            rec = data["cases"][name][k]
            t.need(info == rec["info"], (k, "case"))
            diff = rec["excluded"]
            if replay is not None:
                t.need(diff == mismatch(names, frames, encoders[name], expected), (name, k, "eligibility"))
            if diff is not None:
                t.need(not rec["rounds"] and type(diff["frame"]) is int and 0 <= diff["frame"] < len(frames)
                       and diff["issue"] in ("different-bytes", "UnicodeEncodeError", "TypeError",
                                             "ValueError", "OverflowError", "JSONEncodeError"), k)
                continue
            for order, row in zip(schedule(k), rec["rounds"], strict=True):
                t.need(order == row["order"] and set(row["ns"]) == set(METHODS)
                       and row["checked"] == info["output_sha256"], k)
                for first, whole in row["ns"].values():
                    t.need(type(first) is type(whole) is int and 0 < first < whole, k)
            if replay is not None:
                bind = binder(names, special, replay, data["choice"], encoders[name])
                for method in METHODS:
                    outputs = list(map(bind(method), frames))
                    old.check(outputs, expected, lambda: old.signature(names, frames), info, k, method)
    t.need(len(seen) == 88 and all(seen == set(items) for items in data["cases"].values()), "coverage")


def totals(items, phase, column):
    rows = {}
    for k, case in items.items():
        if not k.startswith(phase + "/") or case["excluded"] is not None:
            continue
        row = {m: median(s["ns"][m][column] for s in case["rounds"][1:]) for m in METHODS}
        row["Best"] = min(row[m] for m in WRAPPERS)
        rows[k] = row
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", type=Path, help="new output file")
    action.add_argument("--replay", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(t.read(args.verify))
        print("Verified stored inputs, references, eligibility records, orders and clocks.")
        return
    with TemporaryDirectory() as tmp:
        if args.replay:
            data = t.read(args.replay)
            makers, _ = study.factories(Path(tmp), study.selection("test"))
            verify(data, makers)
            print("Replayed every eligibility decision and timed method.")
        else:
            if args.measure.exists():
                parser.error("choose a new file")
            t.save(args.measure, measure(Path(tmp)))


if __name__ == "__main__":
    main()
