"""Smoke tests for the full study using fake native code, synthetic inputs and mock clocks."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables
import app_trials as a


def check(value):
    if not value:
        raise AssertionError("synthetic check failed")


def reject(fn, *args, error=ValueError):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("accepted invalid evidence")


def schedules():
    check(len(d.CODES["known"]) == 50 and d.CODES["known"] == a.CODES[::2])
    check(len(d.CODES["fresh"]) == 99)
    for panel, codes in d.CODES.items():
        for code in codes:
            for seed in d.SEEDS[panel]:
                warm, *rows = d.schedule(panel, code, seed)
                check(len(rows) == 8 and Counter(warm) == Counter(d.METHODS))
                for row in (*rows, *zip(*rows)):
                    check(Counter(row) == Counter(d.METHODS))
                edges = Counter(pair for row in rows for pair in zip(row, row[1:]))
                check(edges == Counter(permutations(d.METHODS, 2)))
    order = d.schedule("fresh", "B", 17)
    ns = [[[300 - 20*d.METHODS.index(m) + i, 10*d.METHODS.index(m) + i] for m in row]
          for i, row in enumerate(order[1:], 1)]
    job = dict(order=order, ns=ns)
    full, first = (tables.times(job, i) for i in (0, 1))
    check(full["Front"] == 329 and first["Front"] == 149)
    check(tables.baseline(full, "All") == "Order" and tables.baseline(first, "All") == "Sort")
    costs = {("A", tag, seed, "Full"): dict.fromkeys(d.METHODS, 1000)
             for tag in tables.VERSIONS for seed in d.SEEDS["fresh"]}
    for row in costs.values():
        row["Front"] = 500
    check(tables.decisions("fresh", "A", costs, "All")[1:] == (True, True))
    row["Special"] -= 1
    check(tables.decisions("fresh", "A", costs, "All")[1:] == (True, False))
    row["Order"] = 500
    check(tables.decisions("fresh", "A", costs, "Native")[1:] == (False, False))


def bounds():
    scores = (-a.SCORE,)*256
    batches = ((), ((255, a.SCORE),), ((0, a.SCORE),), ())
    answers, _ = a._rank((scores, 1, batches))
    check(answers == [(0,), (255,), (0,), (0,)])
    for payload in ((scores, True, batches), (scores[:-1], 1, batches),
                    (scores + (True,), 3, batches), (scores, 3, batches[:3]),
                    (scores, 3, (((5, 1), (5, 2)), *batches)), (scores, 3, (([1, 2],), *batches)),
                    (scores, 3, (((False, 1),), *batches)), (scores, 3, (((255, 10**12+1),), *batches)),
                    ((0,)*8193, 2, batches), ((0,)*3751, 1, ((),)*64)):
        reject(a._rank, payload)
    reject(a.compare, "RANK", [(False,)], [(0,)])
    # Simultaneously attain all three aggregate bounds.
    initial = (0,)*3750
    changes = tuple((i, (i % 2)*2-1) for i in range(len(initial)))
    queries = (changes,)*16 + ((),)*48
    result, info = a._rank((initial, 1250, queries))
    check(info["updates"] == 60000 and result[0] == result[-1] == tuple(range(1, 2500, 2)))
    reject(a._rank, (initial, 1251, queries))
    reject(a._rank, (initial, 1250, (*queries[:-1], ((0, 1),))))
    all_ids, _ = a._rank(((a.SCORE,)*8192, 8192, ((),)*4))
    check(all_ids == [tuple(range(8192))]*4)


def boundaries():
    for name in d.METHODS:
        events, snapshots = [], []
        control = name in ("Sort", "Heap", "AP", "Special")

        class Engine:
            def __init__(self, initial, k, *args):
                if name in d.NATIVE:
                    check(args == (d.NATIVE[name],))
                events.append("construct")

            def apply(self, batch):
                events.append("reply")
                return (0,)

            def __del__(self):
                events.append("released")

        def tick():
            snapshots.append(tuple(events))
            return len(snapshots)

        ranking = SimpleNamespace(_validate_initial=lambda s, k: events.append("initial"),
                                  _validate_updates=lambda s, b: events.append("batch"), TopK=Engine)
        mods = SimpleNamespace(make=Engine, ranking=ranking, ap=SimpleNamespace(make=lambda s: Engine(*s)))
        payload = ((0,)*256, 1, (((0, 2),), (), ((255, 1),), ()))
        answers, value = d.execute(mods, SimpleNamespace(special=Engine), name, payload, tick)
        check(snapshots[0] == () and value == [2, 1] and answers == [(0,)]*4)
        check(snapshots[1].count("initial") == int(control))
        check(snapshots[1].count("batch") == int(control))
        check(events.count("batch") == 2*int(control))
        if name not in ("Sort", "Heap"):
            check(snapshots[1][-1] == "reply" and snapshots[1].count("reply") == 1)
            check(snapshots[2].count("reply") == 4)
            if sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)():
                check(snapshots[2][-1] == "released")


APP = '''
def cases(seed):
    initial = (seed,) + (0,)*255
    edits = ((), ((0, -5), (3, 5)), ((1, 5),), ((3, 0),), ())
    return {"Counter test": (initial, 7, edits)}

class special:
    def __init__(self, initial, k):
        self.values = list(initial)
        self.k = k

    def apply(self, batch):
        for i, new in batch:
            self.values[i] = new
        return tuple(sorted(range(len(self.values)), key=lambda i: (-self.values[i], i))[:self.k])
'''

RANKING = APP + '''
def _validate_initial(scores, k):
    assert type(scores) is tuple and type(k) is int

def _validate_updates(initial, batch):
    assert type(initial) is tuple and type(batch) is tuple and batch

TopK = special
'''

FAST = APP + '''
from importlib.resources import files
from ._native_build import PLACEHOLDER

def build(folder):
    assert not list(folder.iterdir())
    assert __package__ == "speedups"
    path = folder/"synthetic"
    path.write_bytes(files(__package__).joinpath("top.c").read_bytes())
    return path

def load(binary):
    assert binary.read_bytes() == PLACEHOLDER
    return make

def make(initial, k, mode, /):
    assert mode in ("front", "order", "rebuild")
    return special(initial, k)
'''


def create(root):
    dest = root/"benchmarks/general/applications/native"
    dest.mkdir(parents=True)
    for name in d.SOURCES:
        shutil.copyfile(d.HERE/name, dest/name)
    sources = dict(ranking=RANKING, fasttop=FAST, c="mock top.c",
                   helper='PLACEHOLDER = b"mock top.c"',
                   ap=APP+"\ndef make(spec): return special(*spec)\n")
    for key, path in d.LIBRARIES.items():
        out = root/path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sources[key], encoding="ascii")
    (root/"speedups"/"__init__.py").write_bytes(b"")
    known = dest.parent/"A"
    known.mkdir()
    (known/"workload.py").write_text(APP, encoding="ascii")
    held = root/"held"
    examples = dict(
        A=APP,
        B=APP.replace("initial, 7, edits", "initial, 1, edits"),
        C=APP.replace("(3, 5)", "(0, 5)"),
        D=APP.replace("(seed,)", "(1,)"),
        E=APP + "\nspecial.apply = lambda self, batch: (True,)*7\n",
        F=APP + '''
counter = 0
original = special
def special(*args):
    global counter
    counter += 1
    if counter == 3: raise IndexError("private diagnostic")
    return original(*args)
''',
        G=APP + '''
original = cases
counter = 0
def cases(seed):
    global counter
    counter += 1
    return original(seed + counter)
''')
    for code, contents in examples.items():
        (held/code).mkdir(parents=True)
        (held/code/"workload.py").write_text(contents, encoding="ascii")
    return dest, held


def command(held, *args):
    out = StringIO()
    argv = ["driver.py", "--held-directory", str(held), *map(str, args)]
    with patch.object(sys, "argv", argv), redirect_stdout(out), redirect_stderr(out):
        d.main()
    return out.getvalue()


def recording(held, panel, version):
    env = dict(python=version, os="Darwin", machine="arm64", hash_seed=d.HASH_SEED)
    path = d.HERE/(panel+"-"+version[:4].replace(".", "")+".json")
    with patch.object(d, "runtime", lambda: env), patch.object(d, "perf_counter_ns", count(5, 13).__next__):
        command(held, "--measure", "--panel", panel, "--out", path)
    command(held, "--verify", path)
    command(held, "--replay", path)
    return path


def corruptions(held, body):
    frozen = d.locked(held)
    seed = str(d.SEEDS["fresh"][0])
    for key in ("hash", "clock", "order", "stage", "slots", "setup", "panel"):
        bad = deepcopy(body)
        item = bad["entries"]["A"]["jobs"][seed]
        if key == "clock":
            item["ns"][1][0] = [1, 2]
        elif key == "order":
            item["order"][1] = item["order"][2]
        elif key == "stage":
            bad["entries"]["F"]["stage"] = "load"
        elif key == "slots":
            del bad["entries"]["CU"]
        elif key == "hash":
            item["input"] = "abc"
        elif key == "setup":
            bad["setup"]["build_ns"] = True
        else:
            bad["panel"] = "known"
        reject(d.verify, d.seal(bad), frozen)
    wrong = deepcopy(body)
    wrong["entries"]["A"]["jobs"][seed]["output"] = "0"*64
    with d.libraries(frozen) as (mods, _):
        reject(lambda: d.verify(d.seal(wrong), frozen, mods=mods, base=held))
    eligible, issues, _ = tables.paired("fresh", {"3.13": body, "3.15": wrong})
    check(eligible == ["B"] and "A" in issues)
    filled = deepcopy(body)
    for code in d.CODES["fresh"]:
        entry = deepcopy(body["entries"]["A"])
        entry["label"] = "x"*60
        for s in d.SEEDS["fresh"]:
            job = entry["jobs"][str(s)]
            job["order"] = d.schedule("fresh", code, s)
            job["ns"] = [[[2**63 - 1]*2 for _ in d.METHODS] for _ in range(d.ROUNDS)]
        filled["entries"][code] = entry
    check(len(d.wire(d.seal(filled))) + 20_000 < 3_600_000)


def study(held):
    command(held, "--freeze")
    frozen = d.locked(held)
    with d.libraries(frozen) as (mods, _):
        initial = (-a.SCORE,)*8192
        batches = (((8191, a.SCORE),), (), ((0, a.SCORE),), ((8191, -a.SCORE),))
        payload = (initial, 8192, batches)
        expected, _ = a._rank(payload)
        for method in d.METHODS:
            answers, _ = d.execute(mods, mods.ranking, method, payload, None)
            a.compare("RANK", answers, expected)
    check("A ok" in command(held, "--check", "A"))
    reject(command, held, "--check", "C", "--panel", "fresh", error=SystemExit)
    versions = ("3.13.0", "3.15.0")
    original = Path.read_bytes

    def restricted(path):
        if held in path.parents:
            raise AssertionError("known phase touched held source")
        return original(path)

    with patch.object(Path, "read_bytes", restricted):
        known = [recording(held, "known", v) for v in versions]
        check(b"Known applications" in tables.render(known, held))
    fresh = [recording(held, "fresh", v) for v in versions]
    body = d.unseal(d.read(fresh[0]))
    check(body["setup"] == dict(build_ns=13, load_ns=13))
    check(Counter(x["status"] for x in body["entries"].values()) ==
          {"ok": 2, "failed": 5, "missing": 92})
    for job in body["entries"]["A"]["jobs"].values():
        check(all(cell == [26, 13] for row in job["ns"] for cell in row))
    check(body["entries"]["F"]["turn"] == 2 and b"private diagnostic" not in d.wire(body))
    corruptions(held, body)
    report = tables.render(known + fresh, held)
    check(b"Counter test" in report and b"IndexError" in report and b"Native" in report)
    reject(tables.render, known + fresh[:1], held)
    reject(tables.render, [*known, known[0]], held)
    reject(tables.render, fresh, held, [("known", tag) for tag in tables.VERSIONS])
    (held/"A"/"workload.py").write_text("# altered", encoding="ascii")
    reject(d.locked, held)
    d.locked(held, False)
    helper = d.ROOT/"speedups/_native_build.py"
    raw = helper.read_bytes()
    helper.write_bytes(raw + b"\n")
    reject(d.locked, held, False)
    helper.write_bytes(raw)
    (d.ROOT/"speedups/top.c").write_text("changed", encoding="ascii")
    reject(d.locked, held, False)


if __name__ == "__main__":
    schedules()
    bounds()
    boundaries()
    with TemporaryDirectory() as folder, patch.dict(sys.modules):
        root = Path(folder)
        dest, held = create(root)
        with patch.object(d, "HERE", dest), patch.object(d, "ROOT", root):
            study(held)
    print("Both panels, eight methods, bounds, mock setup, replay and reporting passed.")
