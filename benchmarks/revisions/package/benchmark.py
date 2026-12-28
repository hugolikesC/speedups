"""Paired measurements of a package-level byte snapshot reducer."""
from __future__ import annotations

import argparse
from collections import Counter
import gc
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import trial as previous
from trial import e, t
sys.path.insert(0, str(HERE))

# Keep imports by filename separate from the installed package on the host.
subject = t.module(HERE.parents[2] / "speedups", "revisions.py")
validator = t.module(HERE.parent, "Z/validate.py")
METHODS = ("Whole", "Positional", "V", "SnapshotReducer")
FRESH = ("wholesale", "moving", "ordered", "probes")
SEEDS = (174635, 851753)
GROUPS = ("development", "test", "fresh")
SCHEMA = "complete-snapshots-package-1"


def sources():
    return dict(previous=previous.sources(), test=previous.extras("test"),
                current=e.pins(HERE, ("../../../speedups/revisions.py", "PLAN.md",
                                      "benchmark.py", "tables.py", "check.py")))


def pins(held):
    return dict(schema=SCHEMA, methods=list(METHODS), programs=sources(),
                fresh={k: t.digest((held / k / "workload.py").read_bytes()) for k in FRESH},
                seeds=list(SEEDS))


def frozen(held):
    result = e.unseal(t.read(HERE / "sources.json"))
    t.need(result == pins(held), "the study sources or manifest have changed")
    return result


def makers():
    factory = previous.general()
    return (dict((k, factory[k]) for k in METHODS[:-1])
            | {"SnapshotReducer": subject.SnapshotReducer})


def orders(key):
    rng = random.Random(int(t.digest(key.encode("ascii")), 16))
    result = []
    for _ in range(2):
        labels = list(METHODS)
        rng.shuffle(labels)
        rows = [[labels[(i + shift) % 4] for i in (0, 1, 3, 2)] for shift in range(4)]
        rng.shuffle(rows)
        result.extend(rows)
    return result


def applications(held):
    for group in GROUPS[:2]:
        for name, sample, control in previous.streams(group):
            yield f"{group}/{name}", sample, control, None
    for code in FRESH:
        mod = t.module(held / code, "workload.py")
        label = None
        for seed in SEEDS:
            item = mod.cases(seed)
            t.need(type(item) is dict and len(item) == 1, code)
            name, sample = next(iter(item.items()))
            t.need(type(name) is str and name.isascii() and "/" not in name and
                   bool(name) and (label is None or name == label), code)
            label = name
            yield f"fresh/{code}/{name}/{seed}", sample, None, mod.reference


def measured_work(method, make, sample, expected):
    scan, merge, docs = sample
    current = [0, 0, 0]
    work = []

    def counted(data):
        current[0] += len(data)
        current[1] += 1
        return scan(data)

    def combined(left, right):
        current[2] += 1
        return merge(left, right)

    engine = make(counted, combined)
    t.need(not any(current), (method, "constructor callbacks"))
    answers = []
    for doc in docs:
        current[:] = [0, 0, 0]
        answers.append(engine.apply(doc))
        if method == METHODS[-1]:
            t.need(current[0] <= len(doc) and current[1] <= 128 and current[2] <= 127,
                   (method, "per-snapshot callback bounds", current, len(doc)))
        work.append(current.copy())
    del engine
    previous.compare(answers, expected, method)
    keys = ("scanned_bytes", "scan_calls", "merge_calls")
    total = {key: sum(v[i] for v in work) for i, key in enumerate(keys)}
    t.need(total == previous.observed(make, sample, expected, method), method)
    return dict(total=total, peak=[max(x[i] for x in work) for i in range(3)],
                no_scan=sum(not item[1] for item in work))


def collect(key, sample, control, reference, stage, factory):
    scan, merge, docs = sample
    before = e.answers(docs, bytes)
    expected = validator.validate(sample)
    previous.compare(previous.run(factory["Whole"], sample), expected, key)
    if reference is not None:
        previous.compare([reference(doc) for doc in docs], expected, key)
    elif control is not None:
        previous.compare(previous.run(control, sample), expected, key)
    stamp = e.answers(expected, validator.summary_bytes)

    def unchanged():
        t.need(e.answers(docs, bytes) == before, key + " changed input")
        t.need(e.answers(expected, validator.summary_bytes) == stamp, key + " changed reference")

    evidence = dict(documents=len(docs), input=before, output=stamp, total_bytes=sum(map(len, docs)),
                    first_bytes=len(docs[0]), order=orders(key), work={})
    unchanged()
    for name, make in factory.items():
        evidence["work"][name] = measured_work(name, make, sample, expected)
        unchanged()
    t.need(evidence["work"]["Whole"]["total"]["scanned_bytes"] == evidence["total_bytes"],
           "direct work count")
    retained = []
    if stage == "measure":
        gc.collect()
        evidence["ns"] = {name: [] for name in METHODS}
        for index, order in enumerate((METHODS, *evidence["order"])):
            for name in order:
                unchanged()
                elapsed, answers = previous.timed(factory[name], sample)
                previous.compare(answers, expected, (key, index, name))
                unchanged()
                if index:
                    evidence["ns"][name].append(elapsed)
                retained.append(answers)
    elif stage == "replay":
        for name in METHODS:
            unchanged()
            retained.append(previous.run(factory[name], sample))
            previous.compare(retained[-1], expected, (key, name))
            unchanged()
    for answers in retained:
        previous.compare(answers, expected, (key, "retained answer"))
    unchanged()
    return evidence


def validate_clocks(item, key):
    t.need(set(item) == set(METHODS), key + " methods")
    for samples in item.values():
        t.need(type(samples) is list and len(samples) == 8, key + " pass count")
        for pair in samples:
            t.need(type(pair) is list and len(pair) == 2 and
                   all(type(n) is int and n > 0 for n in pair) and pair[0] >= pair[1],
                   key + " timing")


def rows(held, stage):
    factories = makers()
    completed = {}
    for key, sample, control, reference in applications(held):
        t.need(key not in completed, "duplicate job")
        try:
            completed[key] = collect(key, sample, control, reference, stage, factories)
        except Exception as exc:
            print(f"Invalid case {key}, {type(exc).__name__}", file=sys.stderr)
            raise
        if stage == "measure":
            validate_clocks(completed[key]["ns"], key)
            print(key, file=sys.stderr, flush=True)
    t.need(Counter(k.split("/")[0] for k in completed) ==
           {"development": 12, "test": 22, "fresh": 8}, "group sizes")
    for code in FRESH:
        t.need(len({v["input"] for k, v in completed.items()
                    if k.startswith("fresh/" + code + "/")}) == 2, code + " inputs")
    return completed


def measure(held):
    platform = e.platform_info()
    source = frozen(held)
    data = rows(held, "measure")
    t.need(source == frozen(held), "sources changed")
    return e.seal(dict(schema=SCHEMA, runtime=platform, manifest=t.fingerprint(source), cases=data))


def verify(raw, held=HERE, replay=False):
    data = e.unseal(raw)
    e.check_platform(data["runtime"])
    t.need(set(data) == {"schema", "runtime", "manifest", "cases"} and
           data["schema"] == SCHEMA and data["manifest"] == t.fingerprint(frozen(held)), "protocol")
    evidence = rows(held, "replay" if replay else "verify")
    t.need(set(data["cases"]) == set(evidence), "input inventory")
    for key, row in data["cases"].items():
        validate_clocks(row["ns"], key)
        t.need(t.wire({k: v for k, v in row.items() if k != "ns"}) == t.wire(evidence[key]),
               key + " changed evidence")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--" + name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--" + name, type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != args.measure or (args.out and args.out.exists()):
        parser.error("enable checks, use --out with --measure only and specify a new file")
    held = args.held_directory.resolve()
    if args.freeze:
        t.save(HERE / "sources.json", e.seal(pins(held)))
    elif args.check:
        frozen(held)
        print("Checked", len(rows(held, "replay")), "complete jobs")
    elif args.measure:
        t.save(args.out, measure(held))
    else:
        for f in args.verify or args.replay:
            print(f.name, len(verify(t.read(f), held, bool(args.replay))["cases"]), "jobs")


if __name__ == "__main__":
    main()
