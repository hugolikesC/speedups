"""Select one checked C writer on familiar inputs and compare it on fresh streams."""
from __future__ import annotations

import argparse
import gc
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
PREV = HERE.parent
sys.path.insert(0, str(PREV))
import compare as old
from compare import t
from speedups.fastrows import load

SOURCES = {"Original": "../native", "ASCII": "ascii", "Digits": "digits",
           "Quote": "A", "Order": "B", "Cache": "E", "Combined": "combined"}
WITHDRAWN = ()
DEVELOPMENT = ("Special", *SOURCES)
CONFIRM = ("Special", "Whole", "Unchanged", "Checked", "Trusted", "Template", "Original", "Picked")
SEEDS = (849127, 510677)


def labels(stage):
    t.need(stage in ("development", "test"), "unknown stage")
    return DEVELOPMENT if stage == "development" else CONFIRM


def pins():
    files = ["select_rows.py", "PLAN.md", "../sources.json", "../test-313.json",
             "../../../../speedups/fastrows.py", "../native/check.py"]
    files += [d + "/rows.c" for d in SOURCES.values()]
    files += [name + "/check.py" for name in ("A", "B", "E", "G", "combined", "digits")]
    prior = old.sources("test")
    return {**{"../" + name: digest for name, digest in prior.items()},
            **{name: t.digest((HERE / name).read_bytes()) for name in files}}


def evidence(stage):
    known = pins()
    t.need(known == t.read(HERE / "sources.json"), "frozen writer sources")
    if stage == "test":
        for letter in old.FAMILIES:
            key = letter + "/stream.py"
            known[key] = t.digest((HERE / key).read_bytes())
    return known


def schedules(stage, key):
    renamed = dict(zip(old.SCALAR, labels(stage), strict=True))
    return [[renamed[p] for p in row] for row in old.orders("test", key)]


def compile_one(root, label):
    folder = root / label
    folder.mkdir(parents=True)
    original = "Original" if label in WITHDRAWN else label
    (folder / "rows.c").write_bytes((HERE / SOURCES[original] / "rows.c").read_bytes())
    script = folder / "build.py"
    script.write_bytes((PREV / "native/build.py").read_bytes())
    spec = util.spec_from_file_location("build_" + label, script)
    builder = util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder.build(folder / "lib")


def factories(root, choice):
    names = list(SOURCES) if choice is None else ["Original", choice["selected"]]
    result, observations = {}, {}
    types = set()
    for name in dict.fromkeys(names):
        start = perf_counter_ns()
        binary = compile_one(root, name)
        ready = perf_counter_ns()
        make = load(binary)
        end = perf_counter_ns()
        writer = make(("a",))
        t.need(type(writer) not in types and writer.encode((1,)) == b'[["a",1]]\n',
               ("extension identity or result", name))
        types.add(type(writer))
        result[name] = make
        observations[name] = dict(build_ns=ready-start, load_ns=end-ready,
                                  binary_sha256=t.digest(binary.read_bytes()))
    return result, observations


def audit(root):
    for name in SOURCES:
        print(name, flush=True)
        binary = compile_one(root, name)
        for script, option in (("native/check.py", "--load"), ("audit/check.py", "--module-file")):
            subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "dev", PREV / script,
                            option, binary], check=True)
        python = [sys.executable, "-I", "-B", "-S", "-bb", "-X", "dev"]
        subprocess.run([*python, HERE / "G/check.py", binary], check=True)
        directory = SOURCES[name]
        extra = HERE / directory / "check.py"
        if directory in ("A", "E", "combined"):
            subprocess.run([*python, extra, binary], check=True)
        elif directory == "B":
            command = ("import sys,runpy;sys.path.insert(0,sys.argv[1]);"
                       "runpy.run_path(sys.argv[2],run_name='__main__')")
            subprocess.run([*python, "-c", command, binary.parent, extra], check=True)
        elif directory == "digits":
            subprocess.run([*python, extra], check=True)


def cases(stage):
    if stage == "development":
        yield from old.scalar_cases("test")
        return
    validate = t.module(PREV, "H/audit.py").validate
    for family in old.FAMILIES:
        generate = t.module(HERE, family + "/stream.py").cases
        for seed in SEEDS:
            items = generate(seed)
            t.need(type(items) is dict and len(items) == 2, family)
            for key, sample in sorted(items.items()):
                t.need(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", key), key)
                yield f"{family}/{key}/{seed}", *sample, validate(sample)


def binder(names, special, makers, choice):
    template = t.module(PREV, "template/candidate.py").make

    def make(label):
        if label == "Special":
            return special(names).encode
        if label == "Picked":
            return makers[choice["selected"]](names).encode
        if label in SOURCES:
            return makers[label](names).encode
        return old.scalar_binder(names, special, template, None)(label)
    return make


def inputs(stage, makers, choice):
    previous = t.read(PREV / "test-313.json")["cases"] if stage == "development" else None
    for key, names, frames, special, expected in cases(stage):
        info = old.scalar_spec(names, frames, expected)
        if previous is not None:
            t.need(info == previous[key]["info"], (key, "development data changed"))
        yield (key, frames, expected, info, binder(names, special, makers, choice),
               lambda n=names, f=frames: old.signature(n, f))


def costs(record, column=1):
    return {key: {name: median(r["ns"][name][column] for r in case["rounds"][1:])
                  for name in labels(record["stage"])} for key, case in record["cases"].items()}


def choose(record):
    t.need(record["stage"] == "development" and record["implementation"] == "CPython" and
           record["python"].startswith("3.13."), "development version")
    rows = costs(record).values()
    sums = {m: sum(r[m] for r in rows) for m in SOURCES if m not in WITHDRAWN}
    best = min(sums, key=lambda m: (sums[m], m != "Original", m))
    return dict(selected=best, development_sha256=record["sha256"], sums_ns=sums,
                source_sha256=record["sources"][SOURCES[best] + "/rows.c"])


def selection(stage):
    if stage == "development":
        return None
    record = t.read(HERE / "development.json")
    header(record)
    chosen = t.read(HERE / "choice.json")
    t.need(choose(record) == chosen, "published choice")
    return chosen


def header(data):
    stage = data["stage"]
    labels(stage)
    t.need(t.fingerprint({k: v for k, v in data.items() if k != "sha256"}) == data["sha256"],
           "record digest")
    t.need(data["sources"] == evidence(stage) and data["hash_seed"] == t.HASH_SEED, "digests")
    for key in ("implementation", "python", "machine", "system"):
        t.need(type(data[key]) is str and data[key], key)
    t.need(data["seeds"] == list(old.SEEDS if stage == "development" else SEEDS), "seeds")
    t.need(len(data["cases"]) == 44, "case count")
    if stage == "development":
        t.need(data["choice"] is None, "choice on development")
        expected = set(SOURCES)
    else:
        t.need(data["choice"] == selection(stage), "selection changed")
        expected = {"Original", data["choice"]["selected"]}
    t.need(set(data["builds"]) == expected, "extension inventory")
    for build in data["builds"].values():
        t.need(re.fullmatch("[a-f0-9]{64}", build["binary_sha256"]), "extension digest")
        for k in ("build_ns", "load_ns"):
            t.need(type(build[k]) is int and build[k] > 0, k)


def verify(data, makers=None):
    header(data)
    stage = data["stage"]
    methods = labels(stage)
    seen = set()
    for k, frames, expected, info, bind, signature in inputs(stage, makers, data["choice"]):
        rec = data["cases"][k]
        t.need(k not in seen and info == rec["info"], (k, "case identity"))
        seen.add(k)
        for order, r in zip(schedules(stage, k), rec["rounds"], strict=True):
            t.need(r["order"] == order and r["checked"] == info["output_sha256"]
                   and set(r["ns"]) == set(methods), (k, "schedule"))
            for first, full in r["ns"].values():
                t.need(type(first) is type(full) is int and 0 < first < full, (k, "clocks"))
        if makers is not None:
            for m in methods:
                old.check(list(map(bind(m), frames)), expected, signature, info, k, m)
    t.need(seen == set(data["cases"]), "case names")
    return data


def collect(root, stage):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    sources = evidence(stage)
    choice = selection(stage)
    makers, builds = factories(root, choice)
    record = dict(stage=stage, choice=choice, builds=builds, sources=sources,
                  seeds=list(old.SEEDS if stage == "development" else SEEDS), hash_seed=t.HASH_SEED,
                  implementation=platform.python_implementation(), python=platform.python_version(),
                  machine=platform.machine(), system=platform.system(), cases={})
    for k, frames, expected, info, bind, signature in inputs(stage, makers, choice):
        print(stage, k, flush=True, file=sys.stderr)
        gc.collect()
        rounds = []
        for order in schedules(stage, k):
            ns = {}
            for name in order:
                gc.collect(0)
                ns[name], outputs = old.timed(frames, bind, name)
                old.check(outputs, expected, signature, info, k, name)
                del outputs
            rounds.append(dict(order=order, checked=info["output_sha256"], ns=ns))
        record["cases"][k] = dict(info=info, rounds=rounds)
    record["sha256"] = t.fingerprint(record)
    return verify(record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--audit", action="store_true")
    mode.add_argument("--measure", choices=("development", "test"))
    mode.add_argument("--choose", type=Path)
    mode.add_argument("--verify", type=Path, nargs="+")
    mode.add_argument("--replay", type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.verify:
        for name in args.verify:
            verify(t.read(name))
            print("Verified", name.name)
    elif (args.measure or args.choose) and (not args.out or args.out.exists()):
        parser.error("use a new --out path")
    elif args.choose:
        t.save(args.out, choose(verify(t.read(args.choose))))
    else:
        with TemporaryDirectory(prefix="rows-") as folder:
            root = Path(folder)
            if args.audit:
                audit(root)
            elif args.replay:
                # Build at a distinct path per recording so all binaries can coexist.
                for index, path in enumerate(args.replay):
                    record = t.read(path)
                    header(record)
                    makers, _ = factories(root / str(index), record["choice"])
                    verify(record, makers)
                    print("Replayed", path.name)
            else:
                t.save(args.out, collect(root, args.measure))


if __name__ == "__main__":
    main()
