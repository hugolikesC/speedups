"""Synthetic rows, modules and fixed tick counters only. No study records or timings."""
from collections import Counter
from copy import deepcopy
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables
import trial as t
from trial import e, need


def rejects(fn, *args):
    try:
        fn(*args)
    except (ValueError, TypeError, KeyError):
        return
    raise AssertionError("expected rejection")


def orders():
    for size in (5, 6):
        warm, *rows = e.schedule("X/job/1", size)
        need(warm == "012345"[:size] and len(rows) == len(set(rows)) == 2*size, "orders")
        need(all("".join(sorted(r)) == warm for r in rows), "permutations")
        need(all(Counter(col) == Counter(warm*2) for col in zip(*rows)), "position")
        adjacent = Counter((i, j) for r in rows for i, j in zip(r, r[1:]))
        for a in warm:
            for b in warm:
                if a != b:
                    need(adjacent[a, b] == 2 and sum(row.index(a) < row.index(b)
                                                     for row in rows) == size, "order balance")
    for n in (9, 11):
        need(tuple(c for i in range(n) for c in t.batch(f"{i+1}/{n}")) == t.CODES, "partition")
    for bad in ("0/9", "1/10", "10/9", "12/11"):
        rejects(t.batch, bad)


def literals():
    class Subclass(int):
        pass

    for invalid in (1.5, 1 << 256, -(1 << 256), ("é",), [], {}, Subclass(2), b"x" * 1_048_576):
        rejects(e.stamp, invalid)
    x = None
    for _ in range(12):
        x = (x,)
    e.stamp(x)
    rejects(e.stamp, (x,))
    a = (b"shared array" * 3, "text", -(2**256-1), None, True)
    left, right = e.fresh((a, a), {})
    need(left is right and left is not a and e.stamp(left) == e.stamp(a), "alias")
    need(e.stamp((True,)) != e.stamp((1,)), "type")


def record_budget():
    # Deliberately overcount with maximum-width times plus errors for every method.
    stages = {}
    for stage, names in e.METHODS.items():
        n = len(names)
        row = dict(input="a"*64, input_bytes=1_048_576, output="b"*64, output_bytes=1_048_576,
                   order=e.schedule(stage, n), errors=dict.fromkeys(names, "x"*100),
                   ns=dict.fromkeys(names, [2**63-1]*(2*n+1)))
        stages[stage] = dict(labels=['"' * 80]*4, warnings=["y"*256], problems=["z"*256],
                             jobs={f"CU/{stage}/{name}/{seed}": row for name in e.KINDS[stage]
                                   for seed in (999998, 999999)})
    need(len(t.wire(dict.fromkeys(t.batch("9/9"), stages))) + 10_000 < t.LIMIT, "record budget")


def fake_rows(stage):
    result = {}
    for tag in tables.BUILDS:
        rows = {}
        for s in (19, 41):
            for kind in e.KINDS[stage]:
                ns = {}
                for name in e.METHODS[stage]:
                    x = 25_000 if name == "improved" else 50_000
                    ns[name] = [777] + [x] * (2*len(e.METHODS[stage]))
                key = f"A/{stage}/{kind}/{s}"
                rows[key] = dict(errors={}, ns=ns)
        result[tag] = dict(jobs=rows)
    return result


def gates():
    scores = {}
    for stage in e.STAGES:
        rows = fake_rows(stage)

        def score():
            return tables.score("A", stage, (19, 41), rows)

        s = score()
        need(s.major and s.robust and s.strict and s.weakest[0] == 4, "threshold")
        scores[stage] = dict.fromkeys(("Z", "AA", "B"), s)
        changed = rows["3.15"]["jobs"]
        adverse = changed[f"A/{stage}/adverse/41"]
        adverse["ns"]["improved"] = [1] + [100_000] * (2*len(e.METHODS[stage]))
        need(score().major and not score().strict, "inclusive adverse")
        extreme = "special" if stage == "transfer" else "competitor"
        adverse["ns"][extreme] = [49_999] * len(adverse["ns"][extreme])
        need(score().flags == ("", "A") and not score().robust, "new strongest control")
        rows = fake_rows(stage)
        ordinary = rows["3.13"]["jobs"][f"A/{stage}/{e.KINDS[stage][0]}/19"]
        ordinary["ns"]["improved"] = [25_001] * len(ordinary["ns"]["improved"])
        need(score().flags == ("G", "") and score().robust, "geometric mean")
        ordinary["ns"]["improved"] = [50_000] * len(ordinary["ns"]["improved"])
        need(score().flags == ("GW", ""), "ordinary tie")
        for item in rows["3.13"]["jobs"].values():
            item["ns"]["direct"] = [49_999] * len(item["ns"]["direct"])
        need(score().flags == ("GWD", ""), "duration")
        rows = fake_rows(stage)
        big = 10**15
        for item in rows["3.13"]["jobs"].values():
            for m in e.METHODS[stage]:
                item["ns"][m] = [big if m == "improved" else big*2] * len(item["ns"][m])
        job = rows["3.13"]["jobs"][f"A/{stage}/{e.KINDS[stage][0]}/19"]
        job["ns"]["optimized"] = [2*big-1] * len(job["ns"]["optimized"])
        need(score().flags == ("G", ""), "gap smaller than displayed precision")
        scores[stage]["A"] = score()
    need(tables.ranks(scores) == ["B", "Z", "AA", "A"], "exact ordering")


PROGRAM = '''
def label():
    return ("one", "two", "three", "adverse")
def cases(seed):
    return {s: (s, seed) for s in ("first", "second", "third", "adverse")}
def direct(x):
    return (x, True)
strong = optimized = direct
'''

APPLICATION = '''
def label():
    return ("everyday", "hard")
def cases(seed):
    return {"ordinary": (b"abc", seed), "adverse": (None, seed)}
def special(x):
    return (x, True)
'''

RIVAL = "def competitor(x): return (x, True)\n"
GOOD = "def improved(x): return (x, True)\n"
LATE = '''
i = 0
def improved(x):
    global i
    i += 1
    return (x, 1 if i == 3 else True)
'''


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")


def populate():
    for item in t.SOURCES:
        write(t.HERE / item, "placeholder for " + item)
    for code in t.batch("1/9"):
        roles = t.paths(code)
        write(roles["program"], PROGRAM)
        if code != "F":
            write(roles["rival"], RIVAL)
        if code != "G":
            app = APPLICATION
            if code == "B":
                app = app.replace("(x, True)", "(x, 1)")
            if code == "E":
                app = app.replace("(None, seed)", "(None, 7)")
            write(roles["application"], app)
        if code != "D":
            write(roles["redesign"], LATE if code == "C" else GOOD)


def fake_clock_run(frozen, tag):
    env = dict(python=tag+".0", os="Darwin", machine="arm64", hash_seed=t.HASH_SEED)
    data = t.record("1/9", frozen, env, count(1, 71).__next__)
    body = t.verify(data, frozen)
    t.verify(data, frozen, replay=True)
    path = t.HERE / "records" / (tag + ".json")
    write(path, t.wire(data).decode("ascii"))
    return path, body


def synthetic():
    populate()
    frozen = t.manifest()
    write(t.HERE / "sources.json", t.wire(frozen).decode("ascii"))
    seeds = frozen["record"]["seeds"]
    need(len(set(seeds["original"] + seeds["transfer"])) == 4, "distinct seeds")
    first, body = fake_clock_run(frozen, "3.13")
    second, _ = fake_clock_run(frozen, "3.15")
    files = [first, second]
    records, _ = tables.combine(frozen, files)
    scores, issues = tables.classify(records, seeds)
    need("A" in tables.ranks(scores) and "B" not in scores["transfer"] and
         "C" not in scores["original"] and "E" in scores["transfer"], "qualification")
    need(any(row[0] == "E" and "warning" in row[-1] for row in issues), "duplicate seed notice")
    need(all(name in str(issues) for name in ("missing-redesign", "missing-rival",
                                              "missing-application", "mismatch-")), "diagnostics")
    result = tables.report(files)
    need(b"[A](A/)" in result and b"[CU](CU/)" in result and b"missing" in result, "all slots")
    rejects(tables.combine, frozen, [first, first])
    key = f"C/original/first/{seeds['original'][0]}"
    failed = body["programs"]["C"]["original"]["jobs"][key]
    need(len(failed["ns"]["improved"]) == 2 and failed["errors"]["improved"].endswith("@2"),
         "late failure retained")
    for field in ("input", "output", "order", "ns", "errors"):
        changed = deepcopy(body)
        item = changed["programs"]["C"]["original"]["jobs"][key]
        if field in ("input", "output"):
            item[field] = "0"*64
        elif field == "order":
            item[field][1] = item[field][2]
        elif field == "errors":
            item[field]["improved"] = "call-ValueError@2"
        else:
            item[field]["improved"][0] = True
        rejects(t.verify, t.seal(changed), frozen)
    # The two methods can be paired on each build and still disagree across builds.
    changed = deepcopy(records)
    next(iter(changed["A", "3.15"]["transfer"]["jobs"].values()))["input"] = "c"*64
    new, _ = tables.classify(changed, seeds)
    need("A" not in new["transfer"], "build identity")
    write(t.paths("A")["redesign"], GOOD + "# changed\n")
    rejects(t.locked)


def main():
    orders()
    literals()
    record_budget()
    gates()
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as temp:
        with patch.object(t, "HERE", Path(temp) / "improvements"):
            synthetic()
    print("Synthetic comparison, ordering, failure, replay and ranking checks passed.")


if __name__ == "__main__":
    main()
