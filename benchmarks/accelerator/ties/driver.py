"""Run and verify the two-stage experiment defined in PLAN.md."""
import argparse
from collections import Counter
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qualify import CONTROLS, methods, validate_receipt

VERSIONS = ("313", "315")
STAGES = ("development", "confirmation")
SIZES = (4096, 64)


def name(i):
    return (chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26)


def applications(stage):
    assert stage in STAGES
    return {name(i): i for i in range(99)
            if ((i % 11 - 4 * (i // 11)) % 11 in (0, 4, 8)) == (stage == "development")}


def path_for(stage, letter):
    assert letter in applications(stage)
    return HERE / "cases" / stage / (letter + ".py")


def read(file):
    return json.loads((HERE / file).read_bytes())


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return sha256(encode(obj).encode()).hexdigest()


def file_hash(file):
    return sha256((HERE / file).read_bytes()).hexdigest()


def write(path, obj):
    with (HERE / path).open("x", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=True, allow_nan=False, indent=1) + "\n")


def app(stage, letter):
    d = runpy.run_path(str(path_for(stage, letter)))
    assert all(type(d[s]) is str and d[s].strip() for s in ("TITLE", "DESCRIPTION"))
    return d


def case_data(stage, letter, size, d):
    seed = 604501 + applications(stage)[letter]
    rows = d["make"](size, seed)
    assert type(rows) is tuple and len(rows) == size
    assert all(type(x) is tuple for x in rows)
    assert repr(rows) == repr(d["make"](size, seed)), letter
    primary, secondary = d["primary"], d["secondary"]
    k = d["limit"](size)
    assert k is None or (type(k) is int and k >= 0)
    keys = tuple((primary(row), secondary(row)) for row in rows)
    for field in zip(*keys):
        assert type(field[0]) in (int, str, bytes)
        assert all(type(v) is type(field[0]) for v in field)
    order = sorted(range(size), key=lambda i: (keys[i][0], keys[i][1], i))[:k]
    freq = Counter(p for p, _ in keys)
    touched = {keys[i][0] for i in order}
    required = sum(freq[p] for p in touched if freq[p] > 1)
    expected = tuple(rows[i] for i in order)
    fields = dict(seed=seed, n=size, limit=k, returned=len(order), distinct=len(freq),
                  largest=max(freq.values()), tied=required, input_digest=digest(repr(rows)),
                  keys_digest=digest(repr(keys)), positions_digest=digest(order))
    return (rows, primary, secondary, k), expected, fields


def answer(got, expected, where):
    if (type(got) is not tuple or len(got) != len(expected)
            or any(a is not b for a, b in zip(got, expected))):
        raise AssertionError(f"{where} changed the selected input objects or their order")


def work(fn, args, expected, tag):
    rows, p, s, k = args
    budget = Counter(map(id, rows))
    used = [Counter(), Counter()]

    def track(func, which):
        def call(row):
            used[which][id(row)] += 1
            return func(row)
        return call

    got = fn(rows, track(p, 0), track(s, 1), k)
    answer(got, expected, tag)
    assert all(all(v <= budget[i] for i, v in counter.items()) for counter in used), tag
    return [sum(counter.values()) for counter in used]


def shifts(stage, names, letter, size):
    """A deterministic order, shared by the two builds and locked before timing."""
    symbols = list(names)
    rng = random.Random(99871 + size + 173 * applications(stage)[letter])
    if stage == "development":
        for _ in range(4):
            rng.shuffle(symbols)
            yield symbols.copy()
    else:
        assert len(symbols) == 6
        for _ in range(2):
            rng.shuffle(symbols)
            for i in range(6):
                yield symbols[i:] + symbols[:i]


def locks(stage, entries):
    files = ["PLAN.md", "driver.py", "controls.py", "qualify.py", "oracle.py", "eligible.json"]
    if stage == "confirmation":
        files += ["development.json", "development313.json", "development315.json", "choice.json"]
    files += [f"entries/{label}/candidate.py" for label in entries]
    files += [f"cases/{stage}/{letter}.py" for letter in applications(stage)]
    return {key: file_hash(key) for key in files}


def tags(stage):
    eligible = validate_receipt()
    if stage == "development":
        return eligible
    selection = read("choice.json")
    assert selection["selected"] in eligible
    return [selection["selected"]]


def freeze(stage):
    codes = tags(stage)
    fns = methods(codes)
    files = locks(stage, codes)
    docs = {}
    jobs = []
    names = list(fns)
    for letter in applications(stage):
        d = app(stage, letter)
        docs[letter] = [d["TITLE"], d["DESCRIPTION"]]
        for size in SIZES:
            args, expected, fields = case_data(stage, letter, size, d)
            count = {tag: work(fn, args, expected, (tag, letter, size)) for tag, fn in fns.items()}
            for ref in ("Buckets", "Runs"):
                assert count[ref][1] == fields["tied"], (letter, size, ref)
            assert digest(repr(args[0])) == fields["input_digest"]
            jobs.append(dict(letter=letter, **fields, calls=count,
                             rounds=list(shifts(stage, names, letter, size))))
    assert len(set(title for title, desc in docs.values())) == len(docs)
    assert files == locks(stage, codes)
    return dict(stage=stage, sources=files, methods=names, cases=docs, jobs=jobs)


def trial(stage):
    version = "%d%d" % sys.version_info[:2]
    if version not in VERSIONS or platform.python_implementation() != "CPython":
        raise SystemExit("Use CPython 3.13 or 3.15 for the recorded trial")
    destination = HERE / f"{stage}{version}.json"
    if destination.exists():
        raise SystemExit(f"Refusing to overwrite {destination.name}")
    plan = read(stage + ".json")
    fns = methods(tags(stage))
    assert list(fns) == plan["methods"]
    assert plan["sources"] == locks(stage, tags(stage))
    assert gc.isenabled()
    recording = dict(stage=stage, manifest=file_hash(stage + ".json"),
                     python=platform.python_version(), cpu=platform.machine(),
                     os=platform.system(), release=platform.release(), nice=os.nice(0), data=[])
    for job in plan["jobs"]:
        letter, size = job["letter"], job["n"]
        d = app(stage, letter)
        args, expected, derived = case_data(stage, letter, size, d)
        assert all(job[k] == v for k, v in derived.items()), letter
        records = []
        for order in job["rounds"]:
            row = []
            for tag in order:
                fn = fns[tag]
                start = perf_counter_ns()
                got = fn(*args)
                elapsed = perf_counter_ns() - start
                answer(got, expected, (letter, size, tag))
                del got
                assert elapsed > 0 and gc.isenabled()
                row.append(elapsed)
            records.append(row)
        assert digest(repr(args[0])) == derived["input_digest"]
        recording["data"].append([letter, size, records])
    assert plan["sources"] == locks(stage, tags(stage))
    verify_data(stage, version, plan, recording)
    write(destination, recording)


def verify_data(stage, version, plan, recording):
    assert sorted(recording) == sorted("stage manifest python cpu os release nice data".split())
    assert recording["stage"] == plan["stage"] == stage
    assert recording["manifest"] == file_hash(stage + ".json")
    assert "".join(recording["python"].split(".")[:2]) == version
    assert recording["cpu"] == "arm64" and recording["os"] == "Darwin"
    assert type(recording["nice"]) is int
    assert type(recording["data"]) is list and len(recording["data"]) == len(plan["jobs"])
    times = {}
    for job, (letter, size, rows) in zip(plan["jobs"], recording["data"]):
        assert (letter, size) == (job["letter"], job["n"])
        assert (letter, size) not in times
        order = job["rounds"]
        assert order == list(shifts(stage, plan["methods"], letter, size))
        assert len(rows) == len(order)
        elapsed = {tag: [] for tag in plan["methods"]}
        for ids, observations in zip(order, rows):
            assert sorted(ids) == sorted(plan["methods"]) and len(ids) == len(observations)
            for name, ns in zip(ids, observations):
                assert type(ns) is int and ns > 0
                elapsed[name].append(ns)
        if stage == "confirmation":
            for pos in zip(*order):
                assert Counter(pos) == {tag: 2 for tag in plan["methods"]}
        times[letter, size] = elapsed
    return times


def verify_stage(stage, *, rebuild=False):
    plan = read(stage + ".json")
    if rebuild:
        assert plan == freeze(stage), f"{stage} workload lock differs"
    else:
        assert plan["sources"] == locks(stage, tags(stage))
        assert plan["methods"] == list(CONTROLS) + tags(stage)
    return {v: verify_data(stage, v, plan, read(stage + v + ".json")) for v in VERSIONS}


def choose(data):
    """Minimize the product of four totals. Denominators are common to all entries."""
    eligible = tags("development")
    totals = {}
    for tag in list(CONTROLS) + eligible:
        # Store twice each total so medians of even-sized samples remain integral.
        totals[tag] = [sum(int(2 * median(t[tag])) for (letter, n), t in data[v].items()
                           if n == size) for v in VERSIONS for size in SIZES]

    def product(tag):
        a, b, c, d = totals[tag]
        return a*b*c*d, tag

    order = sorted(eligible, key=product)
    sources = {f: file_hash(f) for f in
               ("development.json", "development313.json", "development315.json")}
    return dict(sources=sources, selected=order[0], order=order, twice_ns=totals,
                columns=[f"{v}/{size}" for v in VERSIONS for size in SIZES])


def verify():
    assert choose(verify_stage("development", rebuild=True)) == read("choice.json")
    return verify_stage("confirmation", rebuild=True)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "trial", "choose", "verify"))
    p.add_argument("stage", nargs="?", choices=STAGES)
    args = p.parse_args()
    if bool(args.stage) != (args.action in ("freeze", "trial")):
        p.error("Only freeze and trial require a stage")
    if args.action == "freeze":
        if args.stage == "confirmation":
            assert choose(verify_stage("development")) == read("choice.json")
        plan = freeze(args.stage)
        write(args.stage + ".json", plan)
        print("Locked", len(plan["jobs"]), "jobs and", len(plan["methods"]), "methods")
    elif args.action == "trial":
        trial(args.stage)
        print("Verified every timed tuple and saved", args.stage, platform.python_version())
    elif args.action == "choose":
        result = choose(verify_stage("development", rebuild=True))
        write("choice.json", result)
        print("Selected", result["selected"], "on development only")
    else:
        data = verify()
        print("Verified both stages and", sum(len(x) for x in data.values()), "confirmation blocks")


if __name__ == "__main__":
    main()
