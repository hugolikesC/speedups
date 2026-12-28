"""Synthetic audit of controls, measurement, failures and reporting. No study inputs or clocks."""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
from random import Random
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls as c
import driver as d
import oracle as o
import records as r
import study as s
import tables as t


def check(x):
    if not x:
        raise AssertionError("synthetic audit")


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, TypeError, KeyError, SystemExit):
        return
    raise AssertionError("bad value accepted")


class Mock:
    def __init__(self, *, capacity, strategy, verify):
        if (capacity, strategy, verify) != (4096, "auto", False):
            raise ValueError("unexpected configuration")

    def map(self, score):
        self.fn, self.data = score, None
        return self

    def watch(self, score, data):
        if type(data) is not dict:
            raise TypeError("fields")
        self.fn, self.data = score, data
        return self

    def then(self, post):
        self.post = post
        self.k = None
        return self

    def top(self, k):
        self.k = k
        return self

    def apply(self, items, *args):
        if self.data is None:
            if args:
                raise TypeError("unexpected updates")
            values = tuple(self.post(self.fn(x)) for x in items)
        else:
            if len(args) != 1 or type(args[0]) is not dict:
                raise TypeError("updates")
            self.data.update(args[0])
            values = tuple(self.post(self.fn(x, self.data.__getitem__)) for x in items)
        work = dict(inputs=len(items), evaluations=len(items), downstream=len(items), strategy="direct")
        self.stats = SimpleNamespace(**work) if self.k else work
        if self.k:
            return tuple(sorted(range(len(items)), key=values.__getitem__, reverse=True)[:self.k])
        return values


def generated(family, k):
    def score(i, read):
        if i < 0:
            return -1
        if i == 0:
            return read("a")+read("a")
        if i == 1:
            return read(("a", "b")[read("flip")])
        return i % 7 + read("b")

    def post(x):
        return -(x // 3)

    return SimpleNamespace(score=(lambda x: x % 4) if family == "PLAIN" else score,
                           post=post, k=lambda: k)


def random_cases():
    rng = Random(231)
    for family in o.FAMILIES:
        for size in (128, 256):
            k = (1 if size == 128 else size) if family == "RANK" else 0
            app = generated(family, k)
            initial = () if family == "PLAIN" else (("a", -4), ("b", 7), ("flip", 0), ("unused", 6))
            frames = []
            shared = tuple(i % 4 - 1 for i in range(size))
            updates = ((), (("flip", 1),), (("a", 29),), (("b", 7),), (("a", -4), ("flip", 0)),
                       (("unused", 99),), (("b", -10),), (("a", 8), ("b", 10), ("flip", 1)))
            for i in range(12):
                items = shared if i < 8 else tuple(rng.randint(-1, 18) for _ in range(size+i))
                frames.append((updates[i % len(updates)] if initial else (), items))
            payload = initial, tuple(frames)
            clone = o.fresh(payload)
            check(clone == payload and clone is not payload and clone[1][0][1] is clone[1][1][1])
            expected, info = o.answer(app, family, payload, k)
            work = {}
            for name, fn in (("Direct", c.direct), ("Frame", c.frame), ("Across", c.across)):
                o.compare(fn(app, family, clone), expected)
            for method in s.COUNTED:
                got, work[method] = c.counters(Mock, app, family, clone, method)
                o.compare(got, expected)
            s.work_ok(work, info)
            check(work["Across"]["evaluations"] < work["Frame"]["evaluations"])
            if family == "RANK":
                check(expected[0][0] == 1)
                if k == size:
                    check(expected[0][:4] == (1, 5, 9, 13))
    values = ((), (((), (0,)*128),)*8)
    check(o.answer(generated("PLAIN", 0), "PLAIN", values, 0)[0] == ((0,)*128,)*8)


def contract():
    low, high = 1-2**63, 2**63-1
    initial = (("a", low),)
    frames = (((("a", high),), (0,)*128),)*8
    o.validate((initial, frames), "WATCH", 0)
    o.validate((tuple((str(i), high) for i in range(128)),
                (((), (low, high)*1000),)*12), "RANK", 256)
    for bad in (("a", True), ("x", 1), ("a", 2**63), ("a", -2**63)):
        reject(o.validate, (initial, (((bad,), (0,)*128),)*8), "RANK", 1)
    for bad in (initial*2, (("", 2),), (("Ω", 1),), (("x"*33, 1),), (("a", low-1),)):
        reject(o.validate, (bad, frames), "WATCH", 0)
    for bad in (frames[:7], frames*7, ((initial*2, (0,)*128),)*8, (((), (0,)*127),)*8,
                (((), (0,)*2049),)*8, (((), (0,)*2001),)*12, (((), (False,)*128),)*8):
        reject(o.validate, (initial, bad), "WATCH", 0)
    for k in (True, 0, 257, 129):
        reject(o.validate, (initial, frames), "RANK", k)
    reject(o.compare, ((True,),), ((1,),))
    reject(o.compare, ([0],), ((0,),))
    for fn in (lambda x, read: False, lambda x, read: read("bad"), lambda x, read: 2**63):
        reject(o.answer, SimpleNamespace(score=fn, post=int), "WATCH", (initial, frames), 0)
    previous = []

    def stale(x, read):
        if previous:
            return previous[-1]("a")
        previous.append(read)
        return x
    reject(o.answer, SimpleNamespace(score=stale, post=int), "WATCH", (initial, frames), 0)


def schedule():
    check(Counter(o.FAMILY.values()) == Counter(dict.fromkeys(o.FAMILIES, 33)))
    for n in (1, 3, 9, 11, 33):
        check(tuple(v for i in range(n) for v in r.code_range(f"{i+1}/{n}")) == o.CODES)
    for bad in ("0/9", "10/9", "1/4", "1"):
        reject(r.code_range, bad)
    for code in o.CODES:
        for seed in s.SEEDS:
            for kind in o.KINDS:
                warm, *rounds = s.schedule(code, seed, kind)
                check(Counter(warm) == Counter(c.METHODS))
                check(len(rounds) == 10 and all(Counter(row) == Counter(warm) for row in rounds))
                for column in zip(*rounds):
                    check(Counter(column) == Counter(warm*2))
                neighbors = Counter(pair for row in rounds for pair in zip(row, row[1:]))
                check(neighbors == Counter({pair: 2 for pair in permutations(c.METHODS, 2)}))
    order = s.schedule("A", 1, "ordinary")
    job = dict(order=order, ns=[[i+100*c.METHODS.index(name) for name in row]
                               for i, row in enumerate(order[1:], 1)])
    check(t.medians(job) == {name: 11+200*i for i, name in enumerate(c.METHODS)})
    costs = {}
    for tag in t.BUILDS:
        for seed in s.SEEDS:
            for kind in o.KINDS:
                row = dict.fromkeys(c.METHODS, 100)
                row["Integrated"] = 50 if kind == "ordinary" else 200
                costs["A", tag, seed, kind] = row
    check(t.decisions("A", costs, "Best")["large"])
    row["Special"] -= 1
    check(not t.decisions("A", costs, "Best")["robust"])
    check(t.decisions("A", costs, "General")["large"])
    costs["A", tag, seed, "ordinary"]["Across"] -= 1
    check(not t.decisions("A", costs, "General")["large"])


PLUGIN = '''
def label():
    return FAMILY + " example"


def k():
    return 5


def cases(seed):
    def stream(j):
        start = () if FAMILY == "PLAIN" else (("a", 7),)
        frames = []
        for i in range(8):
            updates = (("a", i),) if start else ()
            items = (seed + j,) + tuple(v % (5 if j else 2) for v in range(127))
            frames.append((updates, items))
        return start, tuple(frames)
    return {"ordinary": stream(0), "adverse": stream(1)}


if FAMILY == "PLAIN":
    def score(x):
        return x % 11
else:
    def score(x, read):
        return x % 11 + read("a")


def post(y):
    return y // 2


def special(payload):
    state = dict(payload[0])
    results = []
    for changes, items in payload[1]:
        state.update(changes)
        values = tuple((x % 11 + state.get("a", 0)) // 2 for x in items)
        if FAMILY == "RANK":
            values = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:5])
        results.append(values)
    return tuple(results)
'''

LATE = '''
solve = special
last = None
count = 0
def special(payload):
    global last, count
    count = count+1 if last == payload else 1
    last = payload
    if count == 3:
        raise IndexError("hidden exception text")
    return solve(payload)
'''


def make(root):
    held = root/"fixtures"
    dest = root/"benchmarks/accelerator"
    dest.mkdir(parents=True)
    for file in s.SOURCES:
        shutil.copyfile(s.HERE/file, dest/file)
    for name in s.PRODUCTION:
        full = root/name
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("# stand-in\n", encoding="ascii")
    (root/"speedups/accelerator.py").write_text(
        "from _accelerator_test_stub import Mock as Accelerator\n", encoding="ascii")
    scripts = dict(A=PLUGIN, B=PLUGIN, C=PLUGIN, D=PLUGIN.replace("seed + j", "1 + j"),
                   E=PLUGIN.replace('read("a")', 'read("other")'),
                   F=PLUGIN.replace("return 5", "return 150"),
                   G=PLUGIN + LATE, H=PLUGIN.replace("return tuple(results)", "return list(results)"),
                   I=PLUGIN.replace("return y // 2", "return True"))
    for code, script in scripts.items():
        (held/code).mkdir(parents=True)
        (held/code/"workload.py").write_text(f"FAMILY={o.FAMILY[code]!r}\n" + script,
                                              encoding="ascii")
    return held, dest


def cli(held, *args):
    out = StringIO()
    with patch.object(sys, "argv", ["driver.py", "--held-directory", str(held), *map(str, args)]), \
            redirect_stdout(out), redirect_stderr(out):
        d.main()
    return out.getvalue()


def recording(held, tag):
    env = dict(python=tag+".0", machine="arm64", os="Darwin", hash_seed=s.HASH_SEED)
    path = s.HERE/(tag+".json")
    with patch.object(d, "runtime", return_value=env), \
            patch.object(d, "perf_counter_ns", count(10, 13).__next__):
        cli(held, "--measure", "--out", path)
    cli(held, "--verify", path)
    cli(held, "--replay", path)
    data = s.read(path)
    check(Counter(row["status"] for row in data["entries"].values()) ==
          Counter({"ok": 3, "failed": 6, "missing": 90}))
    check(data["entries"]["G"]["turn"] == 2 and b"hidden exception text" not in s.wire(data))
    for job in data["entries"]["A"]["jobs"].values():
        check(all(tick == 13 for row in job["ns"] for tick in row))
    return path


def verify_bad(held, data, checked):
    key = f"{s.SEEDS[0]}/adverse"
    for change in ("order", "ns", "info", "work", "label", "excluded", "runtime", "seed"):
        bad = deepcopy(data)
        job = bad["entries"]["A"]["jobs"][key]
        if change == "order":
            job["order"][2] = job["order"][3]
        elif change == "ns":
            job["ns"][3][1] = False
        elif change == "info":
            job["info"]["reads"] += 1
        elif change == "work":
            job["work"]["Across"]["downstream"] = 0
        elif change == "label":
            bad["entries"]["A"]["label"] = "different"
        elif change == "excluded":
            bad["entries"]["Z"] = bad["entries"]["A"]
        elif change == "runtime":
            bad["runtime"]["python"] = "3.12.5"
        else:
            bad["entries"]["G"]["seed"] = 1
        reject(r.validate, bad, checked)
    drift = deepcopy(data)
    drift["entries"]["A"]["jobs"][key]["work"]["Integrated"]["evaluations"] -= 1
    reject(r.replay, drift, s.locked(held), checked, held, Mock)
    good, issues, _ = t.pair({"3.13": data, "3.15": drift})
    check(good == ["B", "C"] and "A" in issues)


def partitions(held, data, checked):
    paths, pieces = [], []
    for i in range(3):
        batch = f"{i+1}/3"
        entries = {k: data["entries"][k] for k in r.code_range(batch)}
        part = r.record(checked, data["runtime"], batch, entries)
        pieces.append(part)
        path = s.HERE/f"piece{i}.json"
        paths.append(path)
        with redirect_stdout(StringIO()):
            s.save(path, part)
    reject(r.join, pieces[:2] + [pieces[0]], checked)
    out = s.HERE/"merged.json"
    cli(held, "--join", *reversed(paths), "--out", out)
    joined = s.read(out)
    check(joined["entries"] == data["entries"] and len(joined["parts"]) == 3)
    joined["parts"]["1/3"] = "0"*64
    reject(r.validate, joined, checked)


def study(held):
    with patch.object(s, "load", side_effect=AssertionError("enrollment executed a workload")):
        cli(held, "--freeze")
    cli(held, "--check", "A")
    reject(cli, held, "--check", "D")
    cli(held, "--check")
    frozen = s.locked(held)
    checked = d.registration(frozen)
    paths = [recording(held, tag) for tag in t.BUILDS]
    data = s.read(paths[0])
    verify_bad(held, data, checked)
    partitions(held, data, checked)
    report = t.render(paths, held)
    check(b"RANK example" in report and b"IndexError" in report and b"missing" in report)
    reject(t.render, paths[::-1], held)
    shared = deepcopy(data["entries"]["A"])
    for job in shared["jobs"].values():
        job["ns"] = [[2**63-1]*5]*10
        job["work"]["Integrated"]["strategies"] = dict.fromkeys(s.STRATEGIES, 8)
    check(len(s.wire(dict.fromkeys(o.CODES, shared))) + 40000 < s.LIMIT)
    (held/"A"/"workload.py").write_text("# altered\n", encoding="ascii")
    reject(s.locked, held)


if __name__ == "__main__":
    schedule()
    contract()
    random_cases()
    with TemporaryDirectory(dir=s.HERE) as tmp, patch.dict(sys.modules):
        sys.modules["_accelerator_test_stub"] = SimpleNamespace(Mock=Mock)
        root = Path(tmp)
        held, dest = make(root)
        with patch.object(s, "HERE", dest), patch.object(s, "ROOT", root):
            check(s.implementation() is Mock)
            study(held)
    print("Synthetic applications, eager invalidation, complete answers, gate and replay checks passed.")
