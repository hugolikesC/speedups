"""Select on familiar streams and test transfer to wider, separately authored programs."""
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
sys.path.insert(0, str(HERE))
import native
from native import t, prior
from trial import earlier, study

CANDIDATES = ("Masked", *native.CHALLENGERS)
METHODS = ("NativeDirect", *CANDIDATES, "Trusted", "Control")
STAGES = {"development": 50, "test": 22, "project": 1}
SEEDS = (592217, 862117)
FAMILIES = "IJKLMNOPQRS"


def pins():
    paths = ["PLAN.md", "native.py", "wide.py", "C/analysis.py", "F/validate.py", "G/audit.py",
             "../py313.json", "../py315.json", "../../../sequence_trials.py"]
    paths += [v + "/queries.c" for v in native.SOURCES.values()]
    return dict(local={p: t.digest((HERE / p).read_bytes()) for p in paths},
                previous=t.fingerprint(prior.pins()))


def evidence(stage):
    data = pins()
    t.need(data == t.read(HERE / "sources.json"), "frozen methods")
    if stage in ("test", "project"):
        paths = [m + "/workload.py" for m in FAMILIES] if stage == "test" else ["H/project.py"]
        data["workloads"] = {p: t.digest((HERE / p).read_bytes()) for p in paths}
    return data


def orders(key):
    mapping = dict(zip((*study.DIRECT, *t.CANDIDATES), METHODS, strict=True))
    return [[mapping[k] for k in row] for row in t.orderings(study, key)]


def inputs(stage):
    if stage == "development":
        for group in prior.GROUPS:
            control = {"previous": "Checked", "project": "Edited", "new": "Special"}[group]
            for k, sample, meta, expected, methods in earlier.samples(group):
                yield group + "/" + k, sample, methods[control], expected, meta
    else:
        project = stage == "project"
        for letter in ("H" if project else FAMILIES):
            mod = t.module(HERE, letter + ("/project.py" if project else "/workload.py"))
            for seed in ((1,) if project else SEEDS):
                cases = mod.cases(seed)
                t.need(type(cases) is dict and len(cases) == 1, letter)
                name, = cases
                t.need(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), letter)
                sample = cases[name]
                key = f"{letter}/{name}/{seed}"
                before = study.signature(sample)
                expected = t.module(HERE, "F/validate.py").validate(sample)
                initial, count, _, frames = sample
                info = dict(inputs=len(initial), questions=count, frames=len(frames),
                            requests=sum(len(r) for edits, r in frames),
                            writes=sum(len(edits) for edits, r in frames),
                            input_sha256=before, output_sha256=t.digest(ascii(expected).encode("ascii")))
                yield key, sample, mod.special, expected, info


def samples(stage, engines=None):
    trusted = earlier.factories()["Trusted"]
    old = t.read(HERE.parent / "py313.json")["groups"] if stage == "development" else None
    for key, sample, control, expected, info in inputs(stage):
        initial, count, compute, frames = sample
        makers = {"Trusted": trusted, "Control": control}
        baseline = None
        if old is not None:
            group, early_key = key.split("/", 1)
            previous = old[group][early_key]["info"]
            t.need(all(info[k] == previous[k] for k in info if k != "calls"), key)
            baseline = {m: previous["calls"][m] for m in ("NativeDirect", "Masked", "Trusted")}
            info.pop("calls")
        else:
            baseline = {"Trusted": study.count_calls(trusted, sample, expected)}
            info["work"] = t.module(HERE, "C/analysis.py").describe(sample)
            baseline["Masked"] = info["work"]["modulo_calls"]
            baseline["NativeDirect"] = study.count_calls(earlier.factories()["Retained"], sample, expected)
        engine = control(initial, count, compute)
        result = [engine.apply(edits, requests) for edits, requests in frames]
        study.compare(result, expected, (key, "control"))
        del result, engine
        if engines is not None:
            makers.update(engines)
            measured = {m: study.count_calls(engines[m], sample, expected)
                        for m in native.SOURCES}
            t.need(all(measured[m] == baseline[m] for m in ("NativeDirect", "Masked")), key)
            baseline.update(measured)
        info["calls"] = baseline
        t.need(study.signature(sample) == info["input_sha256"], ("mutation", key))
        yield key, sample, info, expected, makers


def times(data):
    return {key: {m: median(r["ns"][m] for r in case["rounds"][1:]) for m in METHODS}
            for key, case in data["cases"].items()}


def choose(development):
    t.need(development["stage"] == "development" and development["python"].startswith("3.13."),
           "development version")
    rows = times(development)
    totals = {m: sum(r[m] for r in rows.values()) for m in CANDIDATES if m not in native.WITHDRAWN}
    selected = min(totals, key=lambda k: (totals[k], k != "Masked", k))
    return dict(selected=selected, totals_ns=totals, withdrawn=native.WITHDRAWN,
                development_sha256=development["sha256"],
                query_sha256=t.digest((HERE / native.SOURCES[selected] / "queries.c").read_bytes()))


def decision(stage):
    if stage == "development":
        return None
    data = t.read(HERE / "development-313.json")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"})
           and data["sources"] == evidence("development"), "development digest")
    answer = choose(data)
    t.need(answer == t.read(HERE / "choice.json"), "selection")
    return answer


def verify(data, engines=None):
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    stage = data["stage"]
    t.need(stage in STAGES and data["sources"] == evidence(stage) and data["choice"] == decision(stage),
           "sources or decision")
    t.need(data["implementation"] == "CPython" and data["hash_seed"] == t.HASH_SEED and
           data["withdrawn"] == native.WITHDRAWN and set(data["builds"]) ==
           set(native.SOURCES) - native.WITHDRAWN.keys(), "runtime or builds")
    for b in data["builds"].values():
        t.need(len(bytes.fromhex(b["binary_sha256"])) == 32 and all(
            type(b[k]) is int and b[k] > 0 for k in ("build_ns", "load_ns")), "build evidence")
    seen = set()
    for key, sample, info, expected, _ in samples(stage, engines):
        t.need(key not in seen, key)
        seen.add(key)
        item = data["cases"][key]
        calls = item["info"]["calls"]
        t.need(set(calls) == set(METHODS) - {"Control"} and
               all(type(v) is int and v >= 0 for v in calls.values()), "counts")
        if engines is None:
            info["calls"].update({m: calls[m] for m in native.CHALLENGERS})
        t.need(info == item["info"], (key, "inputs or answers"))
        for order, r in zip(orders(key), item["rounds"], strict=True):
            t.need(r["order"] == order and r["checked"] == info["output_sha256"] and
                   set(r["ns"]) == set(METHODS), (key, "schedule"))
            t.need(all(type(n) is int and n > 0 for n in r["ns"].values()), "clocks")
    t.need(seen == set(data["cases"]) and len(seen) == STAGES[stage], "sample count")
    return data


def measure(root, stage):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    choice = decision(stage)
    engines, builds = native.factories(root)
    data = dict(stage=stage, sources=evidence(stage), choice=choice, hash_seed=t.HASH_SEED,
                implementation=platform.python_implementation(), python=platform.python_version(),
                machine=platform.machine(), system=platform.system(), builds=builds,
                withdrawn=native.WITHDRAWN, cases={})
    for key, sample, info, answers, makers in samples(stage, engines):
        print(stage, key, file=sys.stderr, flush=True)
        gc.collect()
        passes = []
        for order in orders(key):
            ns = {}
            for m in order:
                gc.collect(0)
                ns[m], result = study.timed(makers[m], sample)
                study.compare(result, answers, (key, m))
                t.need(study.signature(sample) == info["input_sha256"], "input mutation")
                del result
            passes.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        data["cases"][key] = dict(info=info, rounds=passes)
    data["sha256"] = t.fingerprint(data)
    return verify(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--measure", choices=STAGES)
    mode.add_argument("--choose", type=Path)
    mode.add_argument("--verify", type=Path, nargs="+")
    mode.add_argument("--replay", type=Path, nargs="+")
    mode.add_argument("--check", choices=STAGES)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (args.freeze or args.measure or args.choose) and (not args.out or args.out.exists()):
        parser.error("choose a new output path")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.freeze:
            t.save(args.out, pins())
        elif args.measure:
            t.save(args.out, measure(root, args.measure))
        elif args.choose:
            t.save(args.out, choose(verify(t.read(args.choose))))
        elif args.check:
            decision(args.check)
            makers, _ = native.factories(root)
            count = 0
            for k, _, info, _, _ in samples(args.check, makers):
                print(k, info["calls"], flush=True)
                count += 1
            t.need(count == STAGES[args.check], "sample count")
        else:
            engines = native.factories(root)[0] if args.replay else None
            for path in args.replay or args.verify:
                verify(t.read(path), engines)
                print("Replayed" if engines else "Verified", path.name)


if __name__ == "__main__":
    main()
