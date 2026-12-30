"""Run the three preplanned follow-ups on two familiar sorting applications."""

from collections import Counter
from fractions import Fraction
import gc
from hashlib import sha256
from itertools import permutations, product
import json
import os
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns
from types import BuiltinFunctionType


HERE = Path(__file__).resolve().parent
VERSIONS = ("313", "315")
METHODS = ("Pairs", "Buckets", "Native")
LAMPS = ("L408", "L409", "L412", "L8", "L64")
RAILS = ("Equal", "Split")
JOBS = LAMPS + RAILS
SOURCE = "../ties/cases/confirmation/"
CTRL = "../ties/controls.py"
ORDER = "../../../speedups/order.py"
ENGINE = "../../../speedups/rankbuckets.c"
OLD = "../ties/confirmation.json"
N = 4096


def read(file):
    return json.loads((HERE / file).read_bytes())


def save(file, obj):
    with (HERE / file).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, allow_nan=False)
        f.write("\n")


def checksum(file):
    return sha256((HERE / file).read_bytes()).hexdigest()


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def locks():
    files = ["boundary.py", "PLAN.md", CTRL, ORDER, ENGINE, OLD]
    files += [SOURCE + name + ".py" for name in ("BZ", "BT")]
    files += ["../ties/updates/" + tag + ".json" for tag in ("CW", "CX", "CZ")]
    files += [f"../native-ties/modules{v}.json" for v in VERSIONS]
    return {name: checksum(name) for name in files}


def binary(v):
    info = read(f"../native-ties/modules{v}.json")
    assert info["sources"]["buckets/rankbuckets.c"] == checksum(ENGINE)
    return dict(python=info["python"], extension=info["modules"]["Chains"])


def methods(live):
    controls = runpy.run_path(str(HERE / CTRL))
    fns = dict(Pairs=controls["pairs"], Buckets=controls["buckets"])
    if live:
        from importlib.metadata import version
        from speedups import _rankbuckets, order
        assert platform.python_implementation() == "CPython"
        assert version("speedups-lab") == "0.22.0"
        assert checksum(order.__file__) == checksum(ORDER)
        assert type(_rankbuckets.rank) is BuiltinFunctionType
        assert _rankbuckets.rank.__self__ is _rankbuckets
        assert binary(current()) == dict(python=platform.python_version(),
                                         extension=checksum(_rankbuckets.__file__))
        fns["Native"] = order.rank_bundled
    return fns


def current():
    v = "%d%d" % sys.version_info[:2]
    if v not in VERSIONS:
        raise SystemExit("Use one of the two registered builds")
    return v


def schedule():
    # Each condition visits every block and each method visits every slot in it.
    design = list(product(range(6), range(7)))
    Random(280713).shuffle(design)
    orders = list(permutations(METHODS))
    result = []
    for m, offset in design:
        jobs = JOBS if m % 2 == 0 else JOBS[::-1]
        result.append([[job, tag] for job in jobs[offset:] + jobs[:offset] for tag in orders[m]])
    for slot in zip(*result):
        assert Counter(map(tuple, slot)) == dict.fromkeys(product(JOBS, METHODS), 2)
    return result


def lamp_key(steps):
    def key(row):
        original = row[1]
        value = original
        for _ in range(steps):
            value = 800 - value
        assert value == original
        return original
    return key


def original(name, seed):
    app = runpy.run_path(str(HERE / (SOURCE + name + ".py")))
    rows = app["make"](N, seed)
    old, = (x for x in read(OLD)["jobs"] if x["letter"] == name and x["n"] == N)
    assert old["seed"] == seed and old["limit"] == 409
    assert old["input_digest"] == digest(repr(rows))
    return rows, app["primary"], app["secondary"], old


def inputs():
    lamps, colour, arm, bz = original("BZ", 604578)
    rails, length, label, bt = original("BT", 604572)
    short = rails[0][0] - 1
    changed = tuple((short, *r[1:]) if r[2] <= 256 else r for r in rails)
    assert sorted(r[2] for r in rails) == list(range(1, N+1))
    assert all(a[1:] == b[1:] and a[0] - b[0] == (a[2] <= 256) for a, b in zip(rails, changed))
    assert Counter(length(r) for r in changed) == {short: 256, short+1: N-256}
    jobs = {f"L{k}": (lamps, colour, arm, k) for k in (408, 409, 412)}
    jobs.update(L8=(lamps, colour, lamp_key(8), 409), L64=(lamps, colour, lamp_key(64), 409),
                Equal=(rails, length, label, 409), Split=(changed, length, label, 409))
    return jobs, {"L409": bz, "Equal": bt}


def answer(actual, expected, context):
    if (type(actual) is not tuple or len(actual) != len(expected)
            or any(x is not y for x, y in zip(actual, expected))):
        raise AssertionError(f"{context} returned different objects or order")


def check(name, args, fns):
    rows, p, s, k = args
    # Independent field formulas and original positions define the answer.
    def reference(row):
        if name in LAMPS:
            return row[0], row[1]
        return row[0], " ".join(row[1].casefold().split())

    keys = tuple(map(reference, rows))
    assert keys == tuple((p(r), s(r)) for r in rows)
    indices = sorted(range(N), key=lambda i: (*keys[i], i))[:k]
    expected = tuple(rows[i] for i in indices)
    active = {keys[i][0] for i in indices}
    freq = Counter(a for a, b in keys)
    all_ids = Counter(map(id, rows))
    needed = Counter(id(r) for r, (a, b) in zip(rows, keys) if a in active and freq[a] > 1)
    assert len(all_ids) == N
    if name in LAMPS:
        assert set(freq.values()) == {4} and len(needed) == (408 if k == 408 else 412)
        if k == 412:
            assert [r[1] for r in expected[408:]] == [320, 320, 480, 480]
            assert indices[408] < indices[409]
    else:
        assert len(needed) == N
        if name == "Split":
            assert sum(r[2] <= 256 for r in expected) == 256

    def observed(callback, log):
        def call(row):
            log[id(row)] += 1
            return callback(row)
        return call

    for tag, fn in fns.items():
        left, right = Counter(), Counter()
        got = fn(rows, observed(p, left), observed(s, right), k)
        answer(got, expected, (name, tag))
        assert left == all_ids and right == (all_ids if tag == "Pairs" else needed)
    fields = dict(limit=k, input_digest=digest(repr(rows)), keys_digest=digest(repr(keys)),
                  positions_digest=digest(indices), selective=len(needed))
    return fields, expected


def prepare(inputs_and_locks, fns):
    jobs, old = inputs_and_locks
    tests, answers = {}, {}
    for name, args in jobs.items():
        tests[name], answers[name] = check(name, args, fns)
        if name in old:
            assert all(tests[name][k] == old[name][k] for k in
                       ("input_digest", "keys_digest", "positions_digest", "limit"))
    for name in LAMPS:
        answer(answers[name], answers["L412"][:len(answers[name])], name)
    return dict(sources=locks(), jobs=tests, rounds=schedule()), answers


def trial():
    v = current()
    out = f"py{v}.json"
    if (HERE / out).exists():
        raise SystemExit(f"Refusing to overwrite {out}")
    fns = methods(True)
    data = inputs()
    plan, answers = prepare(data, fns)
    assert read("jobs.json") == plan and gc.isenabled()
    root = checksum("jobs.json")
    results = []
    for pairs in plan["rounds"]:
        values = []
        for name, tag in pairs:
            args, fn = data[0][name], fns[tag]
            start = perf_counter_ns()
            got = fn(*args)
            elapsed = perf_counter_ns() - start
            answer(got, answers[name], (name, tag))
            del got
            assert elapsed > 0 and gc.isenabled()
            values.append(elapsed)
        results.append(values)
    assert prepare(data, fns)[0] == plan and checksum("jobs.json") == root
    assert methods(True)["Native"] is fns["Native"]
    record = dict(manifest=root, **binary(v), system=platform.system(), cpu=platform.machine(),
                  nice=os.nice(0) if hasattr(os, "nice") else None, samples=results)
    save(out, dict(record, digest=digest(record)))
    print("Checked and saved", sum(map(len, results)), "rankings in", out)


def decode(plan, v):
    raw = read(f"py{v}.json")
    stamp = raw.pop("digest")
    assert digest(raw) == stamp and raw["manifest"] == checksum("jobs.json")
    assert all(raw[key] == value for key, value in binary(v).items())
    assert len(raw["samples"]) == len(plan["rounds"]) == 42
    by_job = {job: [] for job in JOBS}
    for ids, samples in zip(plan["rounds"], raw["samples"]):
        assert len(samples) == len(ids) == 21 and all(type(t) is int and t > 0 for t in samples)
        lookup = dict(zip(map(tuple, ids), samples))
        for name in JOBS:
            by_job[name].append(tuple(lookup[name, tag] for tag in METHODS))
    return by_job


def ratio(rows, which):
    return [Fraction(r[which], r[2]) for r in rows]


def gap(rows):
    return [native - buckets for pairs, buckets, native in rows]


def report():
    plan, _ = prepare(inputs(), methods(False))
    assert plan == read("jobs.json")
    lines = [
        "# Where the second key matters", "",
        "Each build ran 42 rounds per job on the same 4,096 rows for each application. "
        "The [plan](PLAN.md) describes the seven jobs and the predeclared order. "
        "Times are median milliseconds for one ranking with code and data ready in memory. "
        "Divide control time by Native time in each round and take the median of the 42 ratios. "
        "Values above one favor Native.", "",
        "The five lamp requests vary the number of places or the work to get an arm length. "
        "L8 and L64 request 409 lamps with eight and 64 extra arithmetic steps per check. "
        "Both rail jobs request 409 rows. Split shortens 256 rails by one millimetre.", "",
        "All methods called the first key 4,096 times per job. Pairs also called the second key "
        "4,096 times. The Keys column counts second calls for each of Buckets and Native. "
        "The last two columns show wins, ties and losses for Native.", "",
    ]
    for v in VERSIONS:
        data = decode(plan, v)
        lines += [
            "## CPython " + binary(v)["python"], "",
            "| Job | Limit | Keys | Pairs ms | Buckets ms | Native ms | Pairs ÷ Native | "
            "Buckets ÷ Native | vs Pairs | vs Buckets |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
        ]
        for name, values in data.items():
            job = plan["jobs"][name]
            cells = [name, str(job["limit"]), str(job["selective"])]
            cells.extend(f"{median(col)/1e6:.6f}" for col in zip(*values))
            ratios = [ratio(values, c) for c in (0, 1)]
            cells.extend(f"{float(median(x)):.5f}×" for x in ratios)
            for x in ratios:
                cells.append(f"{sum(a>1 for a in x)} / {x.count(1)} / {sum(a<1 for a in x)}")
            lines.append("| " + " | ".join(cells) + " |")
        lines += [
            "",
            "Changes in paired speedup relative to L409, in ratio points. "
            "For each round subtract the L409 ratio from the changed ratio, then take the median.",
            "",
        ]
        for name in ("L8", "L64"):
            changes = []
            for c in (0, 1):
                pairs = zip(ratio(data["L409"], c), ratio(data[name], c))
                changes.append(float(median(b-a for a, b in pairs)))
            lines.append(f"- {name} against Pairs {changes[0]:+.5f} and Buckets {changes[1]:+.5f}.")
        one, two = (gap(data[tag]) for tag in RAILS)
        diff = median(b-a for a, b in zip(one, two))
        lines += [
            "",
            f"The median within-round Native time minus Buckets time was "
            f"{median(one)/1000:+.3f} µs for Equal and {median(two)/1000:+.3f} µs for Split. "
            f"The paired change in that gap, Split minus Equal, was {diff/1000:+.3f} µs. "
            "A positive gap means Native took longer.", "",
            f"[Raw observations](py{v}.json)  `{checksum(f'py{v}.json')}`", "",
        ]
    lines += [
        "## Limits", "",
        "This comparison uses two known synthetic applications on one Mac. "
        "The extra arithmetic is artificial. The second key and output stay the same on L409, L8 and L64. "
        "Changing cut lengths can also change which rows qualify. These trials include "
        "within-call setup and tuple construction. Loading, generating inputs and checking answers "
        "were separate. The interpreter and hardware could warm up. These records cannot establish "
        "the cost of a fresh process or attribute a gap to one implementation detail.", "",
        f"[Job and source lock](jobs.json)  `{checksum('jobs.json')}`",
    ]
    return "\n".join(lines) + "\n"


def main():
    if not __debug__:
        raise SystemExit("Use standard Python with assertions enabled")
    if len(sys.argv) != 2 or sys.argv[1] not in ("freeze", "check", "trial", "tables", "verify"):
        raise SystemExit("Usage: python boundary.py freeze|check|trial|tables|verify")
    action = sys.argv[1]
    if action == "freeze":
        plan, _ = prepare(inputs(), methods(False))
        save("jobs.json", plan)
        print("Locked seven jobs and 42 rounds", checksum("jobs.json"))
    elif action == "check":
        assert prepare(inputs(), methods(True))[0] == read("jobs.json")
        print("Checked all three methods on", platform.python_version())
    elif action == "trial":
        trial()
    elif action == "tables":
        sys.stdout.buffer.write(report().encode())
    else:
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified all 1,764 recorded times and table bytes")


if __name__ == "__main__":
    main()
