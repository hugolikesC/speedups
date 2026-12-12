"""Repeat the fixed-row comparison on the familiar applications and project views."""
from __future__ import annotations

import argparse
import gc
import os
from pathlib import Path
import platform
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import select_rows as selection
from select_rows import old, t

SCHEMA = "fastrows-transfer-v1"
NATIVES = ("Original", "Combined")
APPS = ("Fast", "Whole", "Checked", "Graph", *NATIVES, "GraphOriginal", "GraphCombined")
VIEWS = ("Whole", "Unchanged", "Checked", "Trusted", "Template", "Quick", *NATIVES)
GROUPS = {"apps": APPS, "views": VIEWS}
COUNTS = {"apps": 22, "views": 8}


def methods(group):
    t.need(group in GROUPS, "unknown group")
    return GROUPS[group]


def sources(group):
    methods(group)
    t.need(old.HERE == selection.HERE.parent and old.app.HERE == old.PIPE
           and old.matched.HERE == old.PIPE / "matched", "wrong protocol modules")
    pins = {"../../" + k: h for k, h in old.sources(group).items()}
    archived = t.read(selection.HERE / "sources.json")
    for key in ("select_rows.py", "combined/rows.c", "../sources.json",
                "../native/rows.c", "../../../../speedups/fastrows.py"):
        digest = t.digest((selection.HERE / key).read_bytes())
        t.need(digest == archived[key], ("archive changed", key))
        pins["../" + key] = digest
    shipped = t.digest((old.ROOT / "speedups/rows.c").read_bytes())
    t.need(shipped == archived["combined/rows.c"], "package and Combined differ")
    pins["../../../../../speedups/rows.c"] = shipped
    pins["../sources.json"] = t.digest((selection.HERE / "sources.json").read_bytes())
    for key in ("driver.py", "PLAN.md"):
        pins[key] = t.digest((HERE / key).read_bytes())
    return pins


def orders(group, key):
    rename = dict(zip(old.methods(group), methods(group), strict=True))
    order = [[rename[p] for p in row] for row in old.orders(group, key)]
    t.need(len(order) == 9 and order[0] == list(methods(group)), (key, "warmup and rounds"))
    return order


def routes(group, make, factories):
    """Resolve labels outside the interval. Both binders close over the same inputs."""
    if factories is None:
        return None
    first, second = (make(factories[k]) for k in NATIVES)
    table = {m: (first, m) for m in methods(group)}
    table.update(Original=(first, "Native"), Combined=(second, "Native"))
    if group == "apps":
        table.update(GraphOriginal=(first, "GraphNative"), GraphCombined=(second, "GraphNative"))
    return table


def samples(group, factories=None):
    methods(group)
    template = t.module(old.HERE, "template/candidate.py").make
    if group == "apps":
        for key, case, create, info, expected, _ in old.matched.samples():
            def make(extension):
                return old.application_binder(case, create, template, extension)
            table = routes(group, make, factories)
            yield (key, case[-1], expected, info, table, lambda c=case: old.app.signature(c))
    else:
        for key, names, frames, special, expected in old.scalar_cases("views"):
            def make(extension):
                return old.scalar_binder(names, special, template, extension)
            info = old.scalar_spec(names, frames, expected)
            table = routes(group, make, factories)
            yield (key, frames, expected, info, table,
                   lambda n=names, f=frames: old.signature(n, f))


def medians(group, rounds):
    return {m: [median(row["ns"][m][j] for row in rounds[1:]) for j in (0, 1)]
            for m in methods(group)}


def costs(record, column=1):
    """Per-case medians in nanoseconds. Column zero is time to the first reply."""
    t.need(column in (0, 1), "column")
    return {key: {m: item["medians_ns"][m][column] for m in methods(record["group"])}
            for key, item in record["cases"].items()}


def collect(group, root):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "run with PYTHONHASHSEED=280173")
    pins = sources(group)
    factories, builds = selection.factories(root, {"selected": "Combined"})
    data = dict(schema=SCHEMA, group=group, labels=list(methods(group)), builds=builds,
                hash_seed=t.HASH_SEED, sources=pins, python=platform.python_version(),
                implementation=platform.python_implementation(), machine=platform.machine(),
                system=platform.system(), cases={})
    for key, frames, expected, info, table, signature in samples(group, factories):
        print(group, key, file=sys.stderr, flush=True)
        gc.collect()
        rounds = []
        for order in orders(group, key):
            ns = {}
            for name in order:
                bind, method = table[name]
                gc.collect(0)
                ns[name], replies = old.timed(frames, bind, method)
                old.check(replies, expected, signature, info, key, name)
                del replies
            rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        data["cases"][key] = dict(info=info, rounds=rounds, medians_ns=medians(group, rounds))
    data["sha256"] = t.fingerprint(data)
    return verify(data)


def header(data):
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    group = data["group"]
    t.need(data["schema"] == SCHEMA and data["labels"] == list(methods(group))
           and data["hash_seed"] == t.HASH_SEED and data["sources"] == sources(group),
           "method, protocol or source changed")
    t.need(data["implementation"] == "CPython" and len(data["cases"]) == COUNTS[group],
           "interpreter or sample count")
    for name in ("python", "machine", "system"):
        t.need(type(data[name]) is str and data[name], name)
    t.need(set(data["builds"]) == set(NATIVES), "extension inventory")
    for binary in data["builds"].values():
        t.need(re.fullmatch("[a-f0-9]{64}", binary["binary_sha256"]), "binary hash")
        for field in ("build_ns", "load_ns"):
            t.need(type(binary[field]) is int and binary[field] > 0, field)
    t.need(len({b["binary_sha256"] for b in data["builds"].values()}) == 2, "identical binaries")


def cases_check(group, record=None, factories=None):
    seen = set()
    for key, frames, expected, info, table, signature in samples(group, factories):
        t.need(key not in seen and signature() == info["input_sha256"]
               and info["frames"] == len(frames) == len(expected)
               and info["bytes"] == sum(map(len, expected))
               and info["output_sha256"] == t.digest(b"".join(expected)), (key, "reference"))
        seen.add(key)
        schedule = orders(group, key)
        if record is not None:
            item = record["cases"][key]
            t.need(t.wire(item["info"]) == t.wire(info), (key, "case details"))
            for row, order in zip(item["rounds"], schedule, strict=True):
                t.need(row["order"] == order and set(row["ns"]) == set(order)
                       and row["checked"] == info["output_sha256"], (key, "schedule or answers"))
                for first, full in row["ns"].values():
                    t.need(type(first) is type(full) is int and 0 < first < full, (key, "clocks"))
            t.need(t.wire(item["medians_ns"]) == t.wire(medians(group, item["rounds"])),
                   (key, "medians"))
        if factories is not None:
            for name in methods(group):
                bind, method = table[name]
                replies = list(map(bind(method), frames))
                old.check(replies, expected, signature, info, key, name)
                del replies
    t.need(len(seen) == COUNTS[group], "case count")
    if record is not None:
        t.need(set(record["cases"]) == seen, "case names")


def verify(data, factories=None):
    header(data)
    cases_check(data["group"], data, factories)
    return data


def untimed(root):
    """Use the same builders and loader without collecting new observations."""
    factories = {}
    for name in NATIVES:
        path = selection.compile_one(root, name)
        make = selection.load(path)
        t.need(Path(make.__self__.__file__).resolve() == path.resolve(), "wrong native module")
        factories[name] = make
    t.need(factories["Original"].__self__ is not factories["Combined"].__self__,
           "expected separate native modules")
    return factories


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", choices=tuple(GROUPS))
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    mode.add_argument("--check", action="store_true", help="untimed native checks on both groups")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.measure:
        if not args.out or args.out.exists():
            parser.error("choose a new --out file")
    elif args.out:
        parser.error("only --measure writes a file")
    if args.verify:
        for path in args.verify:
            verify(t.read(path))
            print("Verified", path.name)
        return
    with TemporaryDirectory(prefix="rows-transfer-") as tmp:
        root = Path(tmp)
        if args.measure:
            t.save(args.out, collect(args.measure, root))
        elif args.check:
            factories = untimed(root)
            for group in GROUPS:
                sources(group)
                cases_check(group, factories=factories)
                print("Checked", group, COUNTS[group], "cases across eight methods", flush=True)
        else:
            factories = untimed(root)
            for path in args.replay:
                verify(t.read(path), factories)
                print("Replayed", path.name)


if __name__ == "__main__":
    main()
