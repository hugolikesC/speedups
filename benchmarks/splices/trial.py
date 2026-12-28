"""Reproduce the ordered splice trial, including its selection rule."""
from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edit_trials as e
from edit_trials import t

METHODS = ("Whole", "Blocks", *e.DESIGNS, "Control")
STAGES = ("development", "test", "project")
SEEDS = dict(development=(526391, 917831), test=(842261, 397753))
controls = t.module(HERE, "controls.py")
analysis = t.module(HERE, "C/analysis.py")
validator = t.module(HERE, "F/validate.py")
encode = validator.summary_bytes


def sources():
    common = ["../sequence_trials.py", "../edit_trials.py", "trial.py", "PLAN.md",
              "audit.py", "check.py", "development.py", "controls.py",
              "C/analysis.py", "F/validate.py", "G/audit.py"]
    return e.pins(HERE, common + [f"{k}/engine.py" for k in e.DESIGNS])


def extras(stage):
    if stage == "test":
        return e.pins(HERE, [f"{k}/workload.py" for k in e.GROUPS])
    if stage == "project":
        return e.pins(HERE, ["project/project.py", "project/history.jsonl", "project/extract.py"])
    return {}


def general():
    return {k: t.module(HERE, k + "/engine.py").make for k in e.DESIGNS}


def audit():
    exercise = t.module(HERE, "G/audit.py").exercise
    for name, make in dict(Whole=controls.Whole, Blocks=controls.Blocks,
                           Mutable=controls.Mutable, **general()).items():
        print(name, exercise(make), flush=True)


def streams(stage):
    if stage == "project":
        project = t.module(HERE, "project/project.py")
        for name, sample in sorted(project.cases().items()):
            yield name, sample, partial(project.special, name)
    elif stage == "test":
        for letter in e.GROUPS:
            workload = t.module(HERE, letter + "/workload.py")
            for seed in SEEDS[stage]:
                ((name, sample),) = workload.cases(seed).items()
                t.need(re.fullmatch("[a-z]+(?:-[a-z]+){1,2}", name), "application name")
                yield f"{letter}/{name}/{seed}", sample, workload.special
    else:
        for seed in SEEDS[stage]:
            for name, sample in t.module(HERE, "development.py").cases(seed).items():
                yield f"{name}/{seed}", sample, controls.Mutable


def project_reference(sample):
    data, scan, merge, edits = sample
    expected = [scan(data)]
    for start, stop, chunk in edits:
        t.need(0 <= start <= stop <= len(data), "revision range")
        left, right = data[:start], data[stop:]
        data = left + chunk + right
        value = scan(data)
        a, b, c = scan(left), scan(chunk), scan(right)
        t.need(encode(merge(merge(a, b), c)) == encode(value) == encode(merge(a, merge(b, c))),
               "real revision split")
        expected.append(value)
    return expected


def cases(stage, action):
    """Validation runs before clocks. Additional work accounting runs separately."""
    count = 0
    for key, sample, special in streams(stage):
        initial, scan, merge, edits = sample
        info = analysis.describe(sample)
        expected = (project_reference(sample) if stage == "project" else validator.validate(sample))
        entry = dict(detail=info, input=e.inputs(initial, edits), output=e.answers(expected, encode))
        if action != "verify":
            makers = dict(Whole=controls.Whole, Blocks=controls.Blocks, **general(), Control=special)
            factories = {k: partial(make, initial, scan, merge) for k, make in makers.items()}
            t.need(tuple(factories) == METHODS, "factory order")
            clocks = e.exercise(key, factories, edits, expected, encode, action == "measure")
            if clocks:
                entry.update(clocks)
            entry["work"] = {k: analysis.account(make, sample) for k, make in makers.items()}
            t.need(entry["work"]["Whole"]["scanned_bytes"] == info["whole_rescan_bytes"],
                   "whole scan work")
            t.need(entry["input"] == e.inputs(initial, edits), "changed edits")
        count += 1
        yield key, entry
    t.need(count > 0 and (stage == "project" or count == (12 if stage == "development" else 22)),
           "stream count")


def choice(data):
    record = e.unseal(data)
    t.need(record["stage"] == "development" and record["runtime"]["python"].startswith("3.13."),
           "use 3.13 development")
    label, products = e.winner(record["cases"])
    return dict(method=label, sha256=record["sources"][f"{label}/engine.py"],
                development=data["sha256"], products=products)


def fixed(stage):
    t.need(t.read(HERE / "sources.json") == sources(), "source changed")
    if stage == "development":
        return None
    data = t.read(HERE / "development-313.json")
    pick = choice(data)
    t.need(e.unseal(data)["sources"] == sources() and
           t.wire(pick) == t.wire(t.read(HERE / "choice.json")), "changed selection")
    return pick


def verify(data, replay=False):
    record = e.unseal(data)
    stage = record["stage"]
    t.need(stage in STAGES and set(record) == {"stage", "runtime", "choice", "sources", "cases"},
           "record fields")
    t.need(t.wire(record["choice"]) == t.wire(fixed(stage)), "selection")
    t.need(record["sources"] == {**sources(), **extras(stage)}, "source identities")
    e.check_platform(record["runtime"])
    seen = set()
    for key, expected in cases(stage, "replay" if replay else "verify"):
        t.need(key not in seen, "duplicate stream")
        seen.add(key)
        actual = record["cases"][key]
        t.need(set(actual) == {"detail", "input", "output", "work", "order", "ns"}, key)
        t.need(all(t.wire(actual[k]) == t.wire(v) for k, v in expected.items()), key + " replay")
        e.check_times(key, actual, METHODS)
        work = actual["work"]
        t.need(set(work) == set(METHODS) and all(type(n) is int and n >= 0
               for counts in work.values() for n in counts.values()), key + " work fields")
        t.need(work["Whole"]["scanned_bytes"] == actual["detail"]["whole_rescan_bytes"] and
               all(w["replies"] == actual["detail"]["edits"]+1 for w in work.values()),
               key + " replies")
    t.need(seen == record["cases"].keys(), "record case keys")
    return record


def measure(stage):
    runtime = e.platform_info()
    pick = fixed(stage)
    names = {**sources(), **extras(stage)}
    results = {}
    for key, case in cases(stage, "measure"):
        t.need(key not in results, key)
        results[key] = case
        print(key, *(f"{k}={e.twice_median(case, k)/2e6:.3f}" for k in METHODS), flush=True)
    t.need(names == {**sources(), **extras(stage)}, "source changed during run")
    return e.seal(dict(stage=stage, runtime=runtime, choice=pick, sources=names, cases=results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "audit"):
        action.add_argument("--"+flag, action="store_true")
    for flag in ("check", "measure"):
        action.add_argument("--"+flag, choices=STAGES)
    action.add_argument("--choose", type=Path)
    for flag in ("verify", "replay"):
        action.add_argument("--"+flag, type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or bool(args.measure or args.choose) != bool(args.out):
        parser.error("enable checks and use --out only for --measure and --choose")
    if args.out and args.out.exists():
        parser.error("choose a new output path")
    if args.audit:
        audit()
    elif args.freeze:
        t.save(HERE / "sources.json", sources())
    elif args.check:
        if args.check != "development":
            fixed(args.check)
        for key, result in cases(args.check, "check"):
            print(key, result["detail"]["edits"], result["output"][:12], flush=True)
    elif args.choose:
        data = t.read(args.choose)
        verify(data, True)
        pick = choice(data)
        t.save(args.out, pick)
        print("Selected", pick["method"])
    elif args.measure:
        result = measure(args.measure)
        verify(result)
        t.save(args.out, result)
    else:
        for path in args.verify or args.replay:
            record = verify(t.read(path), bool(args.replay))
            print(path.name, len(record["cases"]), "streams checked", flush=True)


if __name__ == "__main__":
    main()
