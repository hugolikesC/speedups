"""Compare compiled one-path and incremental finite-state scans."""
from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edit_trials as e
from edit_trials import t

METHODS = ("Direct", "Lift", *e.DESIGNS, "Control")
SEEDS = dict(development=(532711, 214607), test=(398479, 652943))
validator = t.module(HERE, "F/validate.py")
analysis = t.module(HERE, "C/analysis.py")
editor = t.module(HERE, "../splices/H/engine.py").make


def encode(value):
    t.need(type(value) is tuple and len(value) == 2 and all(type(n) is int for n in value),
           "plain state and score")
    return ascii(value).encode("ascii")


def sources():
    names = ["PLAN.md", "trial.py", "development.py", "../sequence_trials.py", "../edit_trials.py",
             "C/analysis.py", "F/validate.py", "G/audit.py", "../splices/H/engine.py",
             "../splices/choice.json", "scanner/scanner.py", "scanner/scanner.c", "scanner/build.py"]
    result = e.pins(HERE, names + [k+"/engine.py" for k in e.DESIGNS])
    fixed = t.read(HERE/"../splices/choice.json")
    t.need(fixed["method"] == "H" and result["../splices/H/engine.py"] == fixed["sha256"],
           "first editor choice")
    return result


def fresh(root):
    return e.pins(root, [k+"/workload.py" for k in e.GROUPS])


def fixed(stage):
    locked = t.read(HERE / "sources.json")
    t.need(sources() == locked["methods"], "method source changed")
    if stage == "development":
        return None
    pick = choice(t.read(HERE/"development-313.json"))
    t.need(t.wire(pick) == t.wire(t.read(HERE/"choice.json")), "fixed scanner")
    t.need(fresh(HERE) == locked["applications"], "application sources changed")
    return pick


def compile_native(root):
    start = perf_counter_ns()
    library = t.module(HERE, "scanner/build.py").build(root)
    built = perf_counter_ns()
    compile_table = t.module(HERE, "scanner/scanner.py").load(library)
    end = perf_counter_ns()
    return compile_table, dict(build_ns=built-start, load_ns=end-built,
                               binary=t.digest(library.read_bytes()))


class Direct:
    def __init__(self, initial, scan, merge, step, states):
        self.data = initial
        self.step = step
        self.reply = step(initial, 0)

    def value(self):
        return self.reply

    def replace(self, start, stop, data):
        old = self.data
        self.data = b"".join((old[:start], data, old[stop:]))
        self.reply = self.step(self.data, 0)
        return self.reply


class Mutable(Direct):
    def __init__(self, initial, *args):
        super().__init__(initial, *args)
        self.data = bytearray(initial)

    def replace(self, start, stop, data):
        self.data[start:stop] = data
        self.reply = self.step(bytes(self.data), 0)
        return self.reply


class Lift:
    def __init__(self, initial, scan, merge, step, states):
        self.parts = editor(initial, scan, merge)

    def value(self):
        return self.parts.value()[0]

    def replace(self, start, stop, data):
        return self.parts.replace(start, stop, data)[0]


def general():
    return dict(Direct=Direct, Lift=Lift, **{k: t.module(HERE, k+"/engine.py").make
                                           for k in e.DESIGNS})


def compiled(make, compile_table, data, transitions, costs):
    return make(data, *compile_table(transitions, costs), len(transitions))


def streams(stage):
    if stage == "development":
        for seed in SEEDS[stage]:
            for name, sample in t.module(HERE, "development.py").cases(seed).items():
                yield f"{name}/{seed}", sample, None
    else:
        for letter in e.GROUPS:
            app = t.module(HERE, letter+"/workload.py")
            for seed in SEEDS[stage]:
                ((name, sample),) = app.cases(seed).items()
                t.need(re.fullmatch("[a-z]+(?:-[a-z]+){1,2}", name), "application name")
                yield f"{letter}/{name}/{seed}", sample, app.special


def case_data(stage, compile_table=None, clock=False):
    for key, sample, expert in streams(stage):
        data, transitions, costs, edits = sample
        expected = validator.validate(sample)
        entry = dict(detail=analysis.describe(sample), input=e.inputs(data, edits),
                     table=t.fingerprint((transitions, costs)), output=e.answers(expected, encode))
        if compile_table is not None:
            makers = general()
            if expert is None:
                makers["Control"] = Mutable
            wrapped = {name: partial(compiled, make, compile_table, data, transitions, costs)
                       for name, make in makers.items()}
            if expert is not None:
                wrapped["Control"] = partial(expert, data, transitions, costs)
            t.need(tuple(wrapped) == METHODS, "method order")
            clocks = e.exercise(key, wrapped, edits, expected, encode, clock)
            if clock:
                entry.update(clocks)
            scanner = compile_table(transitions, costs)
            entry["work"] = {k: analysis.account(make, sample, *scanner)
                             for k, make in makers.items()}
            work = entry["work"]["Direct"]
            t.need(work["stepped_bytes"] == entry["detail"]["whole_rescan_bytes"] and
                   work["step_calls"] == len(edits)+1 and
                   entry["input"] == e.inputs(data, edits), "direct coverage")
        yield key, entry


def choice(data):
    record = e.unseal(data)
    t.need(record["stage"] == "development" and record["runtime"]["python"].startswith("3.13.")
           and record["sources"] == t.read(HERE/"sources.json") and record["choice"] is None and
           len(record["cases"]) == 12, "3.13 decision source")
    label, products = e.winner(record["cases"])
    return dict(method=label, development=data["sha256"], products=products,
                sha256=sources()[f"{label}/engine.py"])


def verify(data, compile_table=None):
    record = e.unseal(data)
    stage = record["stage"]
    t.need(set(record) == {"stage", "choice", "runtime", "native", "cases", "sources"} and
           stage in SEEDS, "header")
    t.need(t.wire(record["choice"]) == t.wire(fixed(stage)), "selection")
    t.need(record["sources"] == t.read(HERE/"sources.json"), "pins")
    e.check_platform(record["runtime"])
    native = record["native"]
    t.need(set(native) == {"binary", "build_ns", "load_ns"} and
           re.fullmatch("[0-9a-f]{64}", native["binary"]) and
           all(type(native[k]) is int and native[k] > 0 for k in ("load_ns", "build_ns")),
           "build fields")
    seen = set()
    for key, generated in case_data(stage, compile_table):
        t.need(key not in seen, key)
        seen.add(key)
        actual = record["cases"][key]
        t.need(set(actual) == {"detail", "input", "output", "table", "work", "order", "ns"},
               "case fields")
        t.need(all(t.wire(actual[k]) == t.wire(v) for k, v in generated.items()),
               key + " input, output or work")
        e.check_times(key, actual, METHODS)
        work = actual["work"]
        t.need(set(work) == set(METHODS if stage == "development" else METHODS[:-1]) and
               work["Direct"]["stepped_bytes"] == actual["detail"]["whole_rescan_bytes"] and
               all(type(v) is int and v >= 0 for w in work.values() for v in w.values()),
               "work counts")
    t.need(seen == record["cases"].keys() and len(seen) == (22 if stage == "test" else 12),
           "all streams")
    return record


def run(args, compile_table, native):
    if args.check:
        if args.check == "test":
            fixed("test")
        for key, case in case_data(args.check, compile_table):
            print(key, case["output"][:16], flush=True)
    elif args.measure:
        stage = args.measure
        record = dict(stage=stage, runtime=e.platform_info(), native=native,
                      choice=fixed(stage), sources=t.read(HERE/"sources.json"), cases={})
        for key, case in case_data(stage, compile_table, True):
            t.need(key not in record["cases"], "duplicate stream")
            record["cases"][key] = case
            print(key, *(f"{k}={e.twice_median(case,k)/2e6:.2f}" for k in METHODS), flush=True)
        result = e.seal(record)
        verify(result)
        t.save(args.out, result)
    elif args.choose:
        data = t.read(args.choose)
        verify(data, compile_table)
        result = choice(data)
        t.save(args.out, result)
        print("Selected", result["method"])
    else:
        for path in args.verify or args.replay:
            record = verify(t.read(path), compile_table)
            print(path.name, len(record["cases"]), "streams checked", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "audit"):
        mode.add_argument("--"+flag, action="store_true")
    for flag in ("check", "measure"):
        mode.add_argument("--"+flag, choices=SEEDS)
    mode.add_argument("--choose", type=Path)
    for flag in ("verify", "replay"):
        mode.add_argument("--"+flag, type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    args = parser.parse_args()
    if not __debug__ or bool(args.measure or args.choose) != bool(args.out):
        parser.error("enable checks and supply --out only for measurement or selection")
    if args.out and args.out.exists():
        parser.error("choose an unused output path")
    if args.freeze:
        t.save(HERE/"sources.json", dict(methods=sources(), applications=fresh(args.held_directory)))
    elif args.audit:
        exercise = t.module(HERE, "G/audit.py").exercise
        for name, make in dict(**general(), Mutable=Mutable).items():
            print(name, exercise(make), flush=True)
    elif args.verify:
        run(args, None, None)
    else:
        with TemporaryDirectory() as folder:
            run(args, *compile_native(Path(folder)))


if __name__ == "__main__":
    main()
