"""One generic interval engine against three controls on fixed online streams."""

import argparse
from functools import partial
import gc
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bulk_trials as bulk
from bulk_trials import e, t

SCHEMA = "interval-transfer-v1"
METHODS = ("Direct", "Basic", "Chosen", "Generic")
VERSIONS = ("3.13", "3.15")
FILES = ("PLAN.md", "compare.py", "tables.py", "check.py", "interval.py", "adapters.py",
         "../bulk_trials.py", "../edit_trials.py", "../sequence_trials.py", "../test_bulk.py")
INFO = ("detail", "requests", "input", "output")


def studies():
    return [bulk.Study(name, HERE.parent) for name in bulk.GROUPS]


def frozen():
    pins = t.read(HERE / "sources.json")
    t.need(pins == e.pins(HERE, FILES), "changed comparison sources")
    return pins


def generic(study):
    return partial(t.module(HERE, "adapters.py").make, study.name)


def factories(study, pick):
    controls = t.module(study.folder, study.controls + "/controls.py")
    methods = dict(Direct=controls.Whole, Basic=controls.Basic)
    if pick:
        methods["Chosen"] = t.module(study.folder, pick["method"] + "/engine.py").make
    methods["Generic"] = generic(study)
    return methods


def orders(key):
    # Williams square. Each ordered pair of adjacent methods occurs once per block.
    rows = [list(METHODS)]
    for block in range(2):
        def rank(j):
            return t.digest(f"{key}/{block}/{j}".encode("ascii"))
        for j in sorted(range(4), key=rank):
            rows.append([METHODS[(j + d) % 4] for d in (0, 1, 3, 2)])
    return rows


def exercise(key, methods, sample, stamps, timed):
    spec, requests = sample
    if not timed:
        for name, make in methods.items():
            engine = make(spec)
            held = []
            for r, want in zip(requests, stamps, strict=True):
                held.append(engine.apply(r))
                t.need(bulk.stamp(held[-1]) == want, (key, name, "immediate", len(held)))
            del engine
            e.compare(held, stamps, bulk.stamp, (key, name, "retained"))
            del held
        return {}
    t.need(tuple(methods) == METHODS, "method inventory")
    schedule = orders(key)
    ns, warmup = {k: [] for k in METHODS}, {}
    gc.collect()
    for index, row in enumerate(schedule):
        for name in row:
            pair, held = bulk.timed(methods[name], spec, requests)
            e.compare(held, stamps, bulk.stamp, (key, name, "retained"))
            del held
            if index:
                ns[name].append(pair)
            else:
                warmup[name] = pair
    return dict(order=schedule, ns=ns, warmup_ns=warmup)


def check_times(key, row):
    t.need(row["order"] == orders(key), key + " order")
    raw, warm = row["ns"], row["warmup_ns"]
    t.need(type(raw) is dict and type(warm) is dict and set(raw) == set(warm) == set(METHODS),
           key + " methods")
    for method, series in raw.items():
        t.need(type(series) is list and len(series) == 8, key + " count")
        for pair in [warm[method], *series]:
            t.need(type(pair) is list and len(pair) == 2 and all(type(n) is int for n in pair)
                   and 0 < pair[1] <= pair[0], (key, method, "clock"))


def suffix(stage, version):
    t.need(stage in bulk.SEEDS and version in VERSIONS, "use CPython 3.13 or 3.15")
    return stage + "-" + version.replace(".", "") + ".json"


def prior(study, stage, version):
    """Verify the earlier evidence and the exact 3.13 choice before any timing."""
    file = study.folder / suffix(stage, version)
    data = t.read(file)
    old = e.unseal(data)
    t.need(old["stage"] == stage and old["runtime"]["python"].startswith(version + "."),
           file.name + " wrong split or runtime")
    bulk.verify(study, data)
    if stage == "test":
        pick = old["choice"]  # bulk.verify recomputes this from development-313.json.
    elif version == "3.13":
        pick = bulk.choice(study, data)
        bulk.exact(t.read(study.folder / "choice.json"), pick, "changed selection")
    else:
        pick = bulk.locked(study)
    link = dict(choice=pick, prior_sha256=data["sha256"], sources_sha256=t.fingerprint(old["sources"]),
                sequence=old["sequence"])
    return old, link


def matches(row, old, key):
    bulk.exact({k: row[k] for k in INFO}, {k: old[k] for k in INFO}, key + " prior evidence")


def run(study, stage, reference=None, measure=False):
    # The pre-choice development check has no dependency on family manifests or winners.
    t.need(reference is not None or (stage == "development" and not measure), "missing controls")
    methods = factories(study, reference[1]["choice"] if reference else None)
    rows = {}
    for name, sample, _ in study.streams(stage):
        key = f"{study.name}/{name}"
        t.need(name not in rows, "duplicate stream")
        info, expected = study.prepare(sample, stage)
        if reference:
            matches(info, reference[0]["cases"][name], key)
        info.update(exercise(key, methods, sample, expected, measure))
        t.need(bulk.signature(sample) == info["input"], (key, "changed input"))
        rows[name] = info
        if measure:
            print(key, "complete", file=sys.stderr, flush=True)
    if reference:
        t.need(list(rows) == reference[1]["sequence"], study.name + " stream order")
    return rows


def check_group(study, group, reference):
    old, link = reference
    t.need(type(group) is dict and set(group) == {"reference", "cases"}, study.name)
    bulk.exact(group["reference"], link, study.name + " reference")
    rows = group["cases"]
    t.need(type(rows) is dict and set(rows) == set(old["cases"]), study.name + " streams")
    for name, row in rows.items():
        key = f"{study.name}/{name}"
        t.need(type(row) is dict and set(row) == set(INFO) | {"order", "ns", "warmup_ns"}, key)
        matches(row, old["cases"][name], key)
        check_times(key, row)


def collect(stage):
    runtime = e.platform_info()
    version = runtime["python"].rsplit(".", 1)[0]
    pins = frozen()
    refs = [(s, prior(s, stage, version)) for s in studies()]
    groups = {}
    for study, reference in refs:
        rows = run(study, stage, reference, True)
        group = dict(reference=reference[1], cases=rows)
        check_group(study, group, reference)
        groups[study.name] = group
    t.need(pins == frozen(), "comparison sources changed during measurement")
    for study, (old, link) in refs:
        t.need(study.pins(stage) == old["sources"], "family sources changed during measurement")
        previous = t.read(study.folder / suffix(stage, version))
        e.unseal(previous)
        t.need(previous["sha256"] == link["prior_sha256"], "prior record changed")
        selected_on = t.read(study.folder / "development-313.json")
        e.unseal(selected_on)
        t.need(selected_on["sha256"] == link["choice"]["development"], "selection input changed")
        bulk.exact(t.read(study.folder / "choice.json"), link["choice"], "choice changed")
    return e.seal(dict(schema=SCHEMA, stage=stage, seeds=list(bulk.SEEDS[stage]), runtime=runtime,
                       sources=pins, families=list(groups), groups=groups))


def verify(data, replay=False):
    record = e.unseal(data)
    fields = {"schema", "stage", "seeds", "runtime", "sources", "families", "groups"}
    t.need(type(record) is dict and set(record) == fields and record["schema"] == SCHEMA,
           "record fields")
    e.check_platform(record["runtime"])
    stage = record["stage"]
    version = record["runtime"]["python"].rsplit(".", 1)[0]
    t.need(stage in bulk.SEEDS and record["sources"] == frozen(), "split or pins")
    bulk.exact(record["seeds"], list(bulk.SEEDS[stage]), "seeds")
    groups = record["groups"]
    t.need(record["families"] == list(bulk.GROUPS) and type(groups) is dict
           and set(groups) == set(bulk.GROUPS), "family order")
    for study in studies():
        reference = prior(study, stage, version)
        check_group(study, groups[study.name], reference)
        if replay:
            run(study, stage, reference)
    return record


def report():
    records = []
    for stage in bulk.SEEDS:
        for version in VERSIONS:
            file = suffix(stage, version)
            data = t.read(HERE / file)
            record = verify(data)
            t.need(record["stage"] == stage and record["runtime"]["python"].startswith(version+"."),
                   file + " wrong split or runtime")
            records.append(data)
    t.module(HERE, "tables.py").render(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "audit", "report"):
        action.add_argument("--" + flag, action="store_true")
    for flag in ("check", "measure"):
        action.add_argument("--" + flag, choices=bulk.SEEDS)
    for flag in ("verify", "replay"):
        action.add_argument("--" + flag, nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != bool(args.measure):
        parser.error("enable checks and use --out only with --measure")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new file in an existing directory")
    try:
        if args.freeze:
            t.save(HERE / "sources.json", e.pins(HERE, FILES))
        elif args.audit or args.check:
            if (HERE / "sources.json").exists() or args.check == "test":
                frozen()
            for study in studies():
                if args.audit:
                    check = t.module(study.folder, study.audit + "/audit.py").exercise
                    t.need(check(generic(study)) is not False, study.name + " audit")
                    print(study.name, "audit passed")
                else:
                    ref = prior(study, "test", "3.13") if args.check == "test" else None
                    print(study.name, len(run(study, args.check, ref)), "streams passed")
        elif args.measure:
            t.save(args.out, collect(args.measure))
        elif args.report:
            report()
        else:
            for path in args.verify or args.replay:
                verify(t.read(path), bool(args.replay))
                print(path.name, "verified", flush=True)
    except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
