"""Register and replay the compiled two-key sort comparison."""
import argparse
from collections import Counter
import gc
from hashlib import sha256
from importlib import machinery, util
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import sys
import sysconfig
from time import perf_counter_ns
from types import BuiltinFunctionType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compile_rank import MODULES
sys.path.insert(0, str(HERE.parent / "ties"))
import driver as portable
from oracle import qualify

SIZES, VERSIONS = portable.SIZES, portable.VERSIONS
PORTABLE = [*portable.CONTROLS, "DC"]
ALL = PORTABLE + list(MODULES)
VERSION = "%d%d" % sys.version_info[:2]


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def save(name, data):
    with (HERE / name).open("x", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=True, allow_nan=False) + "\n")


def load_modules(folder, register=False):
    recorded = {} if register else read(f"modules{VERSION}.json")
    if not register:
        assert platform.python_version() == recorded["python"]
    native = {}
    digests = {}
    for label, which in MODULES.items():
        name = "_rank" + which
        p = folder.resolve() / (name + sysconfig.get_config_var("EXT_SUFFIX"))
        assert p.is_file() and not p.is_symlink() and name not in sys.modules
        digests[label] = checksum(p)
        if not register:
            assert digests[label] == recorded["modules"][label]
        spec = util.spec_from_file_location(name, p)
        assert isinstance(spec.loader, machinery.ExtensionFileLoader)
        module = util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert Path(module.__file__).resolve() == p
        assert type(module.rank) is BuiltinFunctionType and module.rank.__self__ is module
        assert digests[label] == checksum(p)
        native[label] = module.rank
    return native, digests


def register(folder):
    assert VERSION in VERSIONS
    native, digests = load_modules(folder, True)
    tests = {tag: qualify(fn, strict=True) for tag, fn in native.items()}
    assert tests["Chains"] == tests["Radix"]
    assert tests["Chains"]["secondary_calls"] == tests["Chains"]["tied_rows"]
    save(f"modules{VERSION}.json", dict(python=platform.python_version(),
         modules=digests, tests=tests, sources=core()))
    print("Both passed", tests["Chains"])


def core():
    files = ["PLAN.md", "compile_rank.py", "experiment.py", "runs/rankruns.c",
             "buckets/rankbuckets.c"]
    return {s: checksum(HERE / s) for s in files}


def sources(stage):
    files = core()
    for version in VERSIONS:
        fn = f"modules{version}.json"
        data = read(fn)
        assert data["sources"] == core()
        assert set(data["modules"]) == set(MODULES)
        assert data["tests"]["Radix"] == data["tests"]["Chains"]
        files[fn] = checksum(HERE / fn)
    for name in ("choice.json", stage + ".json", "reserved.json"):
        files["../ties/" + name] = portable.file_hash(name)
    if stage == "confirmation":
        for name in ("choice.json", "development.json", "development313.json", "development315.json"):
            files[name] = checksum(HERE / name)
    return files


def shifts(stage, letter, n):
    seq = ALL.copy()
    rng = random.Random(83719 + n + 97 * portable.applications(stage)[letter])
    rounds = []
    for _ in range(1 if stage == "development" else 2):
        rng.shuffle(seq)
        for i in range(len(seq)):
            rounds.append(seq[i:] + seq[:i])
    return rounds


def freeze(stage):
    assert portable.read("choice.json")["selected"] == "DC"
    plan = portable.read(stage + ".json")
    assert plan["sources"] == portable.locks(stage, portable.tags(stage))
    if stage == "confirmation":
        assert portable.read("reserved.json") == {
            code: checksum(portable.path_for(stage, code)) for code in portable.applications(stage)}
    jobs = []
    for j in plan["jobs"]:
        k = [0, 0] if j["limit"] == 0 else [j["n"], j["tied"]]
        jobs.append(dict(letter=j["letter"], n=j["n"], required=k,
                         rounds=shifts(stage, j["letter"], j["n"])))
    return dict(stage=stage, sources=sources(stage), methods=ALL, jobs=jobs)


def run(stage, folder, timed):
    assert VERSION in VERSIONS
    native, digests = load_modules(folder)
    methods = {**portable.methods(["DC"]), **native}
    plan = read(stage + ".json")
    assert plan == freeze(stage) and list(methods) == ALL
    if not timed:
        for name, fn in native.items():
            assert qualify(fn, strict=True) == read(f"modules{VERSION}.json")["tests"][name]
    recording = dict(manifest=checksum(HERE / (stage + ".json")),
                     python=platform.python_version(), cpu=platform.machine(), os=platform.system(),
                     release=platform.release(), nice=os.nice(0), modules=digests, data=[])
    dest = f"{stage}{VERSION}.json"
    if timed and (HERE / dest).exists():
        raise SystemExit(f"Refusing to replace {dest}")
    assert gc.isenabled()
    inputs = portable.read(stage + ".json")
    assert len(inputs["jobs"]) == len(plan["jobs"])
    for j, original in zip(plan["jobs"], inputs["jobs"]):
        label, n = j["letter"], j["n"]
        d = portable.app(stage, label)
        args, expected, fields = portable.case_data(stage, label, n, d)
        assert all(original[k] == v for k, v in fields.items())
        if not timed:
            for name, fn in methods.items():
                target = j["required"] if name in native else original["calls"][name]
                assert portable.work(fn, args, expected, (name, label, n)) == target
            continue
        samples = []
        for order in j["rounds"]:
            row = []
            for name in order:
                fn = methods[name]
                started = perf_counter_ns()
                got = fn(*args)
                ns = perf_counter_ns() - started
                portable.answer(got, expected, (label, n, name))
                del got
                assert ns > 0 and gc.isenabled()
                row.append(ns)
            samples.append(row)
        assert portable.digest(repr(args[0])) == fields["input_digest"]
        recording["data"].append([label, n, samples])
    if timed:
        assert plan == freeze(stage)
        verify_data(stage, VERSION, recording, plan)
        save(dest, recording)
    print("Verified", stage, VERSION, len(plan["jobs"]), "jobs", "timed" if timed else "untimed")


def verify_data(stage, version, raw, plan):
    assert set(raw) == set("manifest python cpu os release nice modules data".split())
    assert raw["manifest"] == checksum(HERE / (stage + ".json"))
    assert raw["cpu"] == "arm64" and raw["os"] == "Darwin" and type(raw["nice"]) is int
    meta = read(f"modules{version}.json")
    assert raw["python"] == meta["python"] and raw["modules"] == meta["modules"]
    assert "".join(raw["python"].split(".")[:2]) == version
    assert type(raw["data"]) is list and len(raw["data"]) == len(plan["jobs"])
    results = {}
    for (label, n, rows), job in zip(raw["data"], plan["jobs"]):
        assert (label, n) == (job["letter"], job["n"]) and (label, n) not in results
        rounds = job["rounds"]
        assert len(rows) == len(rounds) and rounds == shifts(stage, label, n)
        times = {name: [] for name in ALL}
        for ids, ns in zip(rounds, rows):
            assert set(ids) == set(ALL) and len(ids) == len(ns) == len(ALL)
            for name, duration in zip(ids, ns):
                assert type(duration) is int and duration > 0
                times[name].append(duration)
        for column in zip(*rounds):
            assert Counter(column) == {name: len(rounds) // len(ALL) for name in ALL}
        results[label, n] = times
    return results


def verified(stage):
    plan = read(stage + ".json")
    assert plan == freeze(stage)
    return {v: verify_data(stage, v, read(f"{stage}{v}.json"), plan) for v in VERSIONS}


def choice():
    data = verified("development")
    totals = {}
    for tag in ALL:
        totals[tag] = [sum(int(2 * median(times[tag])) for (letter, n), times in data[v].items()
                           if n == size) for v in VERSIONS for size in SIZES]

    def product(tag):
        a, b, c, d = totals[tag]
        return a*b*c*d, tag

    files = {name: checksum(HERE / name) for name in
             ("development.json", "development313.json", "development315.json")}
    return dict(selected=min(MODULES, key=product), sources=files, twice_ns=totals,
                columns=[f"{v}/{size}" for v in VERSIONS for size in SIZES])


def verify():
    assert choice() == read("choice.json")
    return verified("confirmation")


def main():
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("register", "freeze", "check", "trial", "choose", "verify"))
    p.add_argument("stage", nargs="?", choices=portable.STAGES)
    p.add_argument("--modules", type=Path)
    options = p.parse_args()
    a, s, path = options.action, options.stage, options.modules
    if bool(s) != (a in ("freeze", "check", "trial")):
        p.error("Only freeze, check and trial take a stage")
    if bool(path) != (a in ("register", "check", "trial")):
        p.error("Only register, check and trial require --modules")
    if a == "register":
        register(path)
    elif a == "freeze":
        if s == "confirmation":
            assert choice() == read("choice.json")
        save(s + ".json", freeze(s))
    elif a in ("trial", "check"):
        run(s, path, a == "trial")
    elif a == "choose":
        result = choice()
        save("choice.json", result)
        print("Selected", result["selected"])
    else:
        portable.verify()
        print("Verified both choices and", sum(map(len, verify().values())), "native blocks")


if __name__ == "__main__":
    main()
