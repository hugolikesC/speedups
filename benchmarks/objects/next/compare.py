"""Choose a UTF-8 writer on the previously published streams and check transfer."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from writers import SOURCES, METHODS, BASE, first, methods, t

GROUPS = {"development": 37, "documents": 4, "scale": 24, "sealed": 10}
SEEDS = (632473, 174937)
EXTRA = {"documents": "documents/documents.py", "scale": "scale/scale.py",
         "sealed": "sealed/workloads.py"}


def pins():
    paths = ["compare.py", "PLAN.md", "RESUMPTION.md", "writers.py", "../edges/check.py"]
    paths += ["../" + v + "/" + name for v in SOURCES.values() for name in ("objects.c", "check.py")]
    paths += ["../" + g + ".json" for g in first.SIZE]
    return dict(files={f: t.digest((HERE / f).read_bytes()) for f in paths},
                previous=t.fingerprint(first.evidence("test")))


def evidence(group):
    src = pins()
    t.need(src == t.read(HERE / "sources.json"), "source manifest")
    if group in EXTRA:
        name = EXTRA[group]
        src["workload"] = {name: t.digest((HERE / name).read_bytes())}
    return src


def orders(key):
    labels = dict(zip(first.METHODS, METHODS, strict=True))
    return [[labels[name] for name in row] for row in first.orders(key)]


def checked(rows):
    t.need(type(rows) is list and len(rows) >= 2, "record list")
    expected = []
    for row in rows:
        t.need(type(row) is dict, "flat object")
        for k, v in row.items():
            t.need(type(k) is str and (v is None or type(v) in (str, bool) or
                                      type(v) is int and -(1 << 63) <= v < (1 << 63)), "scalar")
        expected.append(json.dumps(row, ensure_ascii=False, allow_nan=False,
                                   separators=(",", ":")).encode("utf-8"))
    return expected


def samples(group):
    if group == "development":
        for g in first.SIZE:
            old = t.read(BASE / (g + ".json"))
            t.need(old["sources"] == first.evidence(g) and old["group"] == g, "previous evidence")
            for key, rows, expected, meta in first.samples(g):
                t.need(meta == old["cases"][key]["info"], "previous stream changed")
                yield g + "/" + key, rows, expected, meta
        return
    creator = t.module(HERE, EXTRA[group])
    for seed in SEEDS if group == "sealed" else (None,):
        cases = creator.cases(seed) if seed is not None else creator.cases()
        t.need(type(cases) is dict and len(cases) == (5 if seed else GROUPS[group]), "generator")
        for name, rows in sorted(cases.items()):
            t.need(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name), name)
            key = name + (f"/{seed}" if seed else "")
            before = first.signature(rows)
            expected = checked(rows)
            stats = dict(frames=len(rows), wire_bytes=sum(map(len, expected)),
                         fields=sum(map(len, rows)), max_wire_bytes=max(map(len, expected)))
            if seed:
                t.need(100 <= len(rows) <= 512 and 50000 <= stats["wire_bytes"] <= 1048576, key)
            t.need(first.signature(rows) == before, "mutated in preparation")
            info = dict(stats=stats, input_sha256=before,
                        output_sha256=t.digest(b"".join(expected)))
            yield key, rows, expected, info


def costs(data, column=1):
    return {k: {m: median(r["ns"][m][column] for r in item["rounds"][1:])
                for m in METHODS if m not in item["excluded"]} for k, item in data["cases"].items()}


def choose(data):
    t.need(data["group"] == "development", "development required")
    rows = costs(data)
    ns = {name: sum(row[name] for row in rows.values()) for name in SOURCES}
    selected = min(ns, key=lambda m: (ns[m], m != "A", m))
    return dict(selected=selected, totals_ns=ns, development_sha256=data["sha256"],
                source_sha256=t.digest((BASE / SOURCES[selected] / "objects.c").read_bytes()))


def selection(group):
    if group == "development":
        return None
    data = t.read(HERE / "development.json")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"})
           and data["sources"] == evidence("development"), "development evidence")
    selected = choose(data)
    t.need(selected == t.read(HERE / "choice.json"), "frozen decision")
    return selected


def measure(group, root):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    choice = selection(group)
    bind, builds = methods(root)
    data = dict(group=group, versions=first.EXTERNAL, sources=evidence(group), choice=choice,
                seeds=list(SEEDS) if group == "sealed" else [], hash_seed=t.HASH_SEED,
                python=platform.python_version(), implementation=platform.python_implementation(),
                system=platform.system(), machine=platform.machine(), builds=builds, cases={})
    for key, rows, expected, meta in samples(group):
        print(group, key, file=sys.stderr, flush=True)
        skip = first.excluded(bind, rows, expected)
        gc.collect()
        rounds = []
        for order in orders(key):
            ns = {}
            for label in order:
                if label in skip:
                    continue
                gc.collect(0)
                ns[label], replies = first.timed(rows, bind, label)
                first.check(replies, expected, rows, meta, key, label)
                del replies
            rounds.append(dict(order=order, ns=ns, checked=meta["output_sha256"]))
        data["cases"][key] = dict(info=meta, excluded=skip, rounds=rounds)
    data["sha256"] = t.fingerprint(data)
    return verify(data, bind)


def verify(data, bind=None):
    group = data["group"]
    t.need(group in GROUPS and data["sha256"] == t.fingerprint(
        {k: v for k, v in data.items() if k != "sha256"}), "record digest")
    t.need(data["sources"] == evidence(group) and data["choice"] == selection(group), "decision")
    t.need(data["implementation"] == "CPython" and data["python"].startswith("3.13.") and
           data["hash_seed"] == t.HASH_SEED and data["versions"] == first.EXTERNAL and
           data["seeds"] == (list(SEEDS) if group == "sealed" else []), "protocol")
    t.need(data["builds"].keys() == SOURCES.keys(), "builds")
    for item in data["builds"].values():
        t.need(re.fullmatch("[0-9a-f]{64}", item["binary_sha256"]) and all(
            type(item[k]) is int and item[k] > 0 for k in ("build_ns", "load_ns")), "extension")
    seen = set()
    for key, rows, expected, meta in samples(group):
        t.need(key not in seen, "duplicate stream")
        seen.add(key)
        rec = data["cases"][key]
        t.need(t.wire(rec["info"]) == t.wire(meta), (key, "input or output"))
        skip = rec["excluded"]
        t.need(type(skip) is dict and set(skip) <= set(first.EXTERNAL), "incompatible methods")
        for detail in skip.values():
            t.need(type(detail["frame"]) is int and 0 <= detail["frame"] < len(rows) and
                   detail["issue"] in {"different-bytes", "TypeError", "ValueError",
                                       "OverflowError", "UnicodeEncodeError", "JSONEncodeError"}, key)
        for order, r in zip(orders(key), rec["rounds"], strict=True):
            t.need(r["order"] == order and r["checked"] == meta["output_sha256"] and
                   set(r["ns"]) == set(METHODS) - set(skip), (key, "order"))
            for start, total in r["ns"].values():
                t.need(type(start) is type(total) is int and 0 < start < total, (key, "times"))
        if bind:
            t.need(skip == first.excluded(bind, rows, expected), key)
            for label in METHODS:
                if label not in skip:
                    first.check(list(map(bind(label), rows)), expected, rows, meta, key, label)
    t.need(seen == set(data["cases"]) and len(seen) == GROUPS[group], "group size")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--measure", choices=GROUPS)
    mode.add_argument("--choose", type=Path)
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    mode.add_argument("--check", choices=GROUPS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (args.freeze or args.measure or args.choose) and (not args.out or args.out.exists()):
        parser.error("choose a new --out file")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.freeze:
            t.save(args.out, pins())
        elif args.choose:
            t.save(args.out, choose(verify(t.read(args.choose))))
        elif args.measure:
            t.save(args.out, measure(args.measure, root))
        elif args.check:
            selection(args.check)
            bind = methods(root)[0]
            count = 0
            for key, rows, expected, info in samples(args.check):
                skip = first.excluded(bind, rows, expected)
                for label in METHODS:
                    if label not in skip:
                        first.check(list(map(bind(label), rows)), expected, rows, info, key, label)
                count += 1
            t.need(count == GROUPS[args.check], "size")
            print("Checked", count, "streams")
        else:
            bind = methods(root)[0] if args.replay else None
            for path in args.replay or args.verify:
                verify(t.read(path), bind)
                print("Replayed" if bind else "Verified", path.name)


if __name__ == "__main__":
    main()
