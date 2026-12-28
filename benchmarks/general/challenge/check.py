"""Small synthetic checks only. No proposal, rival, application or elapsed clock needed."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import count, permutations
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver as d
import summary


SOURCE = '''
def label():
    return ("first demo", "second demo", "third demo", "stress demo")

def cases(seed):
    group = (b"sample bytes", "sample text", seed, None, False)
    return {name: (i, group, group)
            for i, name in enumerate(("first", "second", "third", "adverse"))}

def direct(payload):
    return (False, payload, payload[0] * 17)

strong = optimized = direct
'''

RIVALS = {
    "A": "def competitor(payload): return (False, payload, payload[0] * 17)",
    "B": "def competitor(payload): return (0, payload, payload[0] * 17)",
    "C": "def competitor(payload):\n"
         "    if payload[0] == 3: raise LookupError('data kept out of record')\n"
         "    return (False, payload, payload[0] * 17)",
    "D": "def wrong_name(payload): return payload",
    "E": "def competitor(payload): return [False, payload, payload[0] * 17]",
    "G": "last = None\n"
         "def competitor(payload):\n"
         "    global last\n"
         "    if last == payload:\n"
         "        last = None\n"
         "        return None\n"
         "    last = payload\n"
         "    return (False, payload, payload[0] * 17)",
}


def need(condition):
    if not condition:
        raise ValueError("self-test failed")


def rejects(action):
    try:
        action()
    except ValueError:
        return
    raise ValueError("malformed evidence accepted")


def test_plan():
    for code in d.screen.LETTERS:
        for key in d.keys(code):
            rows = d.schedule(key)
            need(len(rows) == 8)
            for start in (0, 4):
                block = rows[start:start + 4]
                need(all(set(col) == set(d.METHODS) for col in zip(*block)))
                pairs = Counter(pair for row in block for pair in zip(row, row[1:]))
                need(pairs == Counter(permutations(d.METHODS, 2)))
    payload = (b"repeat", 4)
    value = (payload, payload)
    fresh = d.screen.fresh(value, {})
    need(value == fresh and fresh[0] is fresh[1] and fresh[0] is not payload)
    rejects(lambda: d.screen.stamp((1.0,)))
    rejects(lambda: d.screen.stamp((1 << 256,)))


def install(root):
    d.GENERAL = root
    d.HERE = root / "challenge"
    d.HERE.mkdir()
    for name in ("driver.py", "summary.py", "PLAN.md"):
        shutil.copyfile(HERE / name, d.HERE / name)
    for code, src in RIVALS.items():
        a, b = d.directories(code)
        a.mkdir(parents=True)
        b.mkdir()
        (a / "trial.py").write_text(SOURCE, encoding="utf-8")
        (b / "competitor.py").write_text(src + "\n", encoding="utf-8")
    missing = d.directories("F")[0]
    missing.mkdir(parents=True)
    (missing / "trial.py").write_text(SOURCE, encoding="utf-8")
    d.t.save(d.HERE / "freeze.json", d.manifest())
    return d.locked()


def exercise(root):
    freeze = install(root)
    need(sum(d.available(freeze, c) for c in d.screen.LETTERS) == len(RIVALS))
    need(not d.issues(d.run("A", d.screen.VISIBLE)))
    meta = dict(os="Synthetic", machine="Fixture", python="3.13.0", hash_seed=d.t.HASH_SEED)
    fake = count(1, 11).__next__
    controls = {}
    for label, count_ in (("A", 0), ("B", 8), ("C", 2), ("D", 1), ("E", 8), ("G", 8)):
        packed = d.record(label, freeze, meta, fake)
        item = d.verify(packed, freeze, replay=True)
        need(len(d.issues(item["result"])) == count_)
        need(b"data kept out" not in d.t.wire(item))
        controls[label] = item
    need(all(issue["turn"] == 1 for issue in d.issues(controls["G"]["result"]).values()))
    good = controls["A"]
    key = d.keys("A")[0]
    need(all(n == 11 for row in good["result"]["cases"][key]["ns"] for n in row.values()))

    # Corrupt independent fields, recompute the outer checksum and reject each.
    for problem in ("time", "missing", "order", "digest", "digestReplay"):
        candidate = deepcopy(good)
        cases = candidate["result"]["cases"]
        row = cases[key]
        if problem == "time":
            row["ns"][0]["strong"] = True
        elif problem == "missing":
            del cases[key]
        elif problem == "order":
            row["order"][1] = row["order"][0]
        elif problem == "digest":
            row["output"] = "invalid"
        else:
            row["output"] = "a" * 64
        rejects(lambda: d.verify(d.e.seal(candidate), freeze, replay=True))
    broken = deepcopy(controls["B"])
    broken["result"]["cases"][d.keys("B")[0]]["ns"] = []
    rejects(lambda: d.verify(d.e.seal(broken), freeze))
    bad_seal = d.e.seal(good)
    bad_seal["sha256"] = "0" * 64
    rejects(lambda: d.verify(bad_seal, freeze))

    # Exact inclusive boundaries, and a faster independent rival.
    for key, row in good["result"]["cases"].items():
        for sample in row["ns"]:
            sample.update(direct=50000, strong=60000, rival=70000,
                          optimized=100000 if "/adverse/" in key else 25000)
    other = deepcopy(good)
    other["runtime"]["python"] = "3.15.0"
    items = [good, other, controls["C"], controls["D"]]
    report = summary.render(d, freeze, items)
    need("All three references (1)" in report and "LookupError" in report and "Missing rival" in report)
    rejects(lambda: summary.render(d, freeze, [good, good]))
    for row in other["result"]["cases"].values():
        for sample in row["ns"]:
            sample["rival"] = 49999
    report = summary.render(d, freeze, items)
    need("All three references (0)" in report and "Lost qualification (1)" in report)
    other["result"]["cases"][d.keys("A")[0]]["output"] = "b" * 64
    need("differ between interpreters" in summary.render(d, freeze, items))
    (d.directories("A")[1] / "competitor.py").write_text("# changed\n", encoding="utf-8")
    rejects(d.locked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--general", type=Path, default=HERE.parent)
    args = parser.parse_args()
    d.bind(args.general.resolve())
    test_plan()
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        exercise(Path(folder))
    print("Synthetic challenge checks passed")


if __name__ == "__main__":
    main()
