"""Evaluate stronger direct controls and the checked and trusted nested-query APIs."""
from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import re
import sys
from functools import partial
from statistics import median

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent
sys.path[:0] = [str(PRIOR), str(PRIOR.parents[1])]
import compare as study
from compare import trials as t
from speedups.nested import NestedQueries

GROUPS = ("previous", "project", "new")
FAMILIES = "IJKLMNOPQRS"
FRESH = (367183, 706213)
CONTROLS = ("Memo", "Slots", "Simple", "Retained")


def facts(group):
    t.need(group in GROUPS, "group")
    group_seeds = FRESH if group == "new" else study.SEEDS["test"]
    n = {"previous": 24, "new": 22, "project": 4}[group]
    controls = CONTROLS[1:] if group == "project" else CONTROLS
    extra = {"previous": ("A",), "new": ("Special",), "project": ("Fresh", "Edited")}[group]
    labels = [*controls, "F", "Trusted", "Checked", *extra]
    t.need(len(labels) == len(set(labels)) == 8, "eight methods")
    return n, group_seeds, controls, labels


def pins():
    t.need(t.locked(study)["selected"] == "F", "earlier choice")
    known = t.pins(study, "test")
    files = ["measure.py", "controls.py", "PLAN.md", "../sources.json", "../choice.json",
             "../test-313.json", "../test-315.json", "../project/workload.py",
             "../project/fixture.json", "../../../speedups/nested.py"]
    return {**{"../" + p: v for p, v in known.items()},
            **{p: t.digest((HERE / p).read_bytes()) for p in files}}


def evidence(group):
    base = pins()
    t.need(base == t.read(HERE / "sources.json"), "method sources")
    if group == "new":
        for letter in FAMILIES:
            path = letter + "/workload.py"
            base[path] = t.digest((HERE / path).read_bytes())
    return base


def orders(group, key):
    convert = dict(zip([*study.DIRECT, *t.CANDIDATES], facts(group)[3], strict=True))
    return [[convert[m] for m in row] for row in t.orderings(study, key)]


def factories():
    makers = t.factories(study)
    controls = t.module(HERE, "controls.py")
    return {**study.DIRECT, "Simple": controls.simple, "Retained": controls.retained,
            "F": makers["F"], "Trusted": partial(NestedQueries, trusted=True),
            "Checked": NestedQueries, "A": makers["A"]}


def streams(group):
    seeds = facts(group)[1]
    if group == "previous":
        for key, sample in t.streams(study, "test"):
            yield key, sample, {}
    elif group == "project":
        program = t.module(PRIOR, "project/workload.py")
        for seed in seeds:
            for name, sample in sorted(program.cases(seed).items()):
                yield f"project/{name}/{seed}", sample, {"Fresh": program.direct, "Edited": program.edited}
    else:
        for family in FAMILIES:
            app = t.module(HERE, family + "/workload.py")
            for seed in seeds:
                cases = app.cases(seed)
                t.need(type(cases) is dict and len(cases) == 1, family)
                name, = cases
                t.need(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name), name)
                yield f"{family}/{name}/{seed}", cases[name], {"Special": app.special}


def samples(group):
    general = factories()
    names = facts(group)[3]
    base = t.read(PRIOR / "test-313.json")["cases"] if group == "previous" else {}
    for key, sample, specialized in streams(group):
        makers = {**general, **specialized}
        initial, count, compute, frames = sample
        before = study.signature(sample)
        answers = t.module(PRIOR, "H/audit.py").validate_workload(sample)
        if group == "project":
            study.compare(t.module(PRIOR, "project/workload.py").expected(sample), answers, key)
        calls = {name: study.count_calls(makers[name], sample, answers)
                 for name in names if name not in specialized}
        t.need(calls["F"] == calls["Trusted"] == calls["Checked"], ("engine drift", key))
        t.need(calls["Slots"] == calls["Simple"], ("memo calls", key))
        t.need(calls["Retained"] <= calls["Simple"], ("retained memo", key))
        for label, factory in specialized.items():
            engine = factory(initial, count, compute)
            replies = [engine.apply(e, r) for e, r in frames]
            study.compare(replies, answers, (key, label))
            del engine, replies
        info = dict(inputs=len(initial), questions=count, frames=len(frames),
                    requests=sum(len(r) for e, r in frames), writes=sum(len(e) for e, r in frames),
                    input_sha256=before, output_sha256=t.digest(ascii(answers).encode("ascii")), calls=calls)
        t.need(study.signature(sample) == before, "input changed")
        if group == "previous":
            prior = base[key]["info"]
            t.need(all(info[x] == prior[x] for x in info if x != "calls"), "original data")
            t.need(prior["calls"]["F"] == calls["F"], "original work")
        yield key, sample, info, answers, makers


def collect(group):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    record = dict(group=group, sources=evidence(group), seeds=list(facts(group)[1]),
                  python=platform.python_version(), implementation=platform.python_implementation(),
                  system=platform.system(), machine=platform.machine(), hash_seed=t.HASH_SEED, cases={})
    for key, sample, info, answers, makers in samples(group):
        print(group, key, file=sys.stderr, flush=True)
        rounds = []
        gc.collect()
        for order in orders(group, key):
            ns = {}
            for name in order:
                gc.collect(0)
                ns[name], outputs = study.timed(makers[name], sample)
                study.compare(outputs, answers, (key, name))
                t.need(study.signature(sample) == info["input_sha256"], "mutated inputs")
                del outputs
            rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        record["cases"][key] = dict(info=info, rounds=rounds)
    record["sha256"] = t.fingerprint(record)
    return verify(record)


def verify(record):
    group = record["group"]
    count, seeds, _, methods = facts(group)
    t.need(t.fingerprint({k: v for k, v in record.items() if k != "sha256"}) == record["sha256"],
           "record digest")
    t.need(record["sources"] == evidence(group) and record["hash_seed"] == t.HASH_SEED, "sources")
    t.need(len(record["cases"]) == count and record["seeds"] == list(seeds), "study size")
    for k in ("python", "implementation", "machine", "system"):
        t.need(type(record[k]) is str and record[k], k)
    seen = set()
    for key, _, info, _, _ in samples(group):
        t.need(key not in seen, "duplicate name")
        seen.add(key)
        case = record["cases"][key]
        t.need(t.wire(case["info"]) == t.wire(info), (key, "reference or callback count"))
        for row, order in zip(case["rounds"], orders(group, key), strict=True):
            t.need(row["order"] == order and row["checked"] == info["output_sha256"]
                   and set(row["ns"]) == set(methods), (key, "schedule"))
            t.need(all(type(x) is int and x > 0 for x in row["ns"].values()), "clocks")
    t.need(seen == set(record["cases"]), "cases")
    return record


def costs(record):
    group = record["group"]
    _, _, direct, labels = facts(group)
    rows = {}
    for key, case in record["cases"].items():
        ns = {m: median(r["ns"][m] for r in case["rounds"][1:]) for m in labels}
        ns["Direct"] = min(ns[m] for m in direct)
        if group == "project":
            ns["Special"] = min(ns["Fresh"], ns["Edited"])
        rows[key] = ns
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--measure", choices=GROUPS)
    mode.add_argument("--verify", type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.verify:
        for path in args.verify:
            verify(t.read(path))
            print("Verified", path.name)
    elif not args.out or args.out.exists():
        parser.error("choose a new output path")
    else:
        t.save(args.out, collect(args.measure))


if __name__ == "__main__":
    main()
