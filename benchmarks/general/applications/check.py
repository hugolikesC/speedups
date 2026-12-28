"""Self-test the CLI and comparator with temporary applications and synthetic clocks."""

from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app_trials as a
import driver as d
import tables


RANK = '''
def cases(seed):
    m = tuple((i + seed) % 9 for i in range(256))
    batches = ((), ((0, 9), (1, 9)), ((0, -1),), (), ((9, 9), (1, 0)))
    return {"Example standings": (m, 9, batches)}

class special:
    def __init__(self, initial, k):
        self.s, self.k = list(initial), k

    def apply(self, batch):
        for i, x in batch:
            self.s[i] = x
        return tuple(sorted(range(len(self.s)), key=lambda j: (-self.s[j], j))[:self.k])
'''

SNAP = r'''
def cases(seed):
    x = b"\x00ab\r\n" * 8000 + str(seed).encode("ascii")
    return {"Record boundaries": (b"", x, x, x + b"\r", b"\n" + x)}

def scan(b):
    return len(b), b.startswith(b"\n"), b.endswith(b"\r"), b.count(b"\r\n"), None

def merge(a, b):
    if not a[0]: return b
    if not b[0]: return a
    return a[0] + b[0], a[1], b[2], a[3] + b[3] + (a[2] and b[1]), None

class special:
    def apply(self, data):
        return scan(data)
'''

API_RANK = RANK + '''
events = []
def _validate_initial(initial, k):
    if type(initial) is not tuple or type(k) is not int: raise ValueError
    events.append("setup")

def _validate_updates(initial, batch):
    if type(initial) is not tuple or type(batch) is not tuple or not batch: raise ValueError
    events.append("change")

class TopK(special):
    def __init__(self, initial, k):
        _validate_initial(initial, k)
        super().__init__(initial, k)
        self.initial = initial
    def apply(self, batch):
        if batch: _validate_updates(self.initial, batch)
        return super().apply(batch)
'''

API_SNAP = '''
class SnapshotReducer:
    def __init__(self, scan, merge):
        self.scan = scan
        self.merge = merge
    def apply(self, data):
        if type(data) is not bytes: raise TypeError
        i = len(data) // 2
        return self.merge(self.scan(data[:i]), self.scan(data[i:]))
'''


def check(value):
    if not value:
        raise AssertionError("synthetic check failed")


def reject(call, error=ValueError):
    try:
        call()
    except error:
        return
    raise AssertionError("bad input accepted")


def schedules():
    for code in a.CODES:
        methods = a.METHODS[a.FAMILY[code]]
        for seed in a.SEEDS:
            rows = a.orders(code, seed)
            check(len(rows) == 11 and all(set(row) == set(methods) for row in rows))
            for col in zip(*rows[1:]):
                check(Counter(col) == Counter(methods * 2))
            pairs = Counter(x for row in rows[1:] for x in zip(row, row[1:]))
            check(pairs == Counter({p: 2 for p in permutations(methods, 2)}))
    check(Counter(a.FAMILY.values()) == {"RANK": 50, "SNAP": 49})

    # Preserve the association between each duration and its method after
    # permuting the execution order. Full and first favor different methods.
    for code in ("A", "B"):
        family = a.FAMILY[code]
        names = a.METHODS[family]
        order = a.orders(code, 1)
        cells = []
        for j, row in enumerate(order[1:], 1):
            cells.append([[200 - names.index(m) * 20 + j, 10 * names.index(m) + j]
                          for m in row])
        job = dict(order=order, ns=cells)
        full = tables._measurements(family, job, 0)
        first = tables._measurements(family, job, 1)
        check((full["General"], full["All"], full[names[-1]]) == (331, 291, 251))
        check((first["General"], first["All"], first[names[-1]]) == (11, 11, 91))


def contracts():
    table = (0,) * 256
    batches = ((),) * 4
    for bad in ((table, True, batches), (table, 0, batches), (table, 257, batches),
                (table, 5, batches[:-1]), (table, 7, (((1, 2), (1, 3)),) + batches),
                (table, 7, (((0, 10**12 + 1),),) + batches),
                (table, 8, (((False, 4),),) + batches), (table, 4, ([],) + batches)):
        reject(lambda: a._rank(bad))
    for bad in (2**256, [1], ("é",), (1.5,), b"z" * 8192):
        reject(lambda: a.stamp(bad))
    reject(lambda: a.compare("RANK", [(False,)], [(0,)]))
    reject(lambda: a.compare("SNAP", [(False,)], [a.stamp((0,))]))
    value = None
    for _ in range(8):
        value = (value,)
    a.stamp(value)
    reject(lambda: a.stamp((value,)))
    for docs in ((bytes(30000),) * 3, (b"x",) * 5, (bytes(131073),) * 4,
                 (bytes(130000),) * 13):
        reject(lambda: a._snap(docs, None))
    aliases = b"x" * 3073
    x, y = a.fresh("SNAP", (aliases, aliases))
    check(x is y and x is not aliases)


def create(directory):
    d.ROOT = directory
    d.HERE = directory / "benchmarks" / "general" / "applications"
    d.HERE.mkdir(parents=True)
    held = directory / "standins"
    for name in ("PLAN.md", "driver.py", "app_trials.py", "tables.py"):
        shutil.copyfile(HERE / name, d.HERE / name)
    modules = dict(ranking=API_RANK, revisions=API_SNAP,
                   ap=RANK + "\ndef make(spec): return special(*spec)\n",
                   v=API_SNAP + "\nmake = SnapshotReducer\n")
    for key, src in modules.items():
        path = directory / d.BINDINGS[key]
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(src, encoding="utf-8")
    fixtures = {
        "A": RANK, "B": SNAP,
        "C": RANK.replace("(1, 9)", "(0, 9)"),
        "D": SNAP + "\ndef merge(a, b): return a\n",
        "E": RANK.replace("return tuple(sorted", "return tuple(reversed(tuple(sorted")
                 .replace("[:self.k])", "[:self.k])))"),
        "F": SNAP.replace("str(seed)", "str(1)"),
        "G": RANK + """
old = special
n = 0
def special(initial, k):
    global n
    n += 1
    if n == 2: raise IndexError("private details")
    return old(initial, k)
""",
    }
    for code, src in fixtures.items():
        path = d.app_path(held, code)
        path.parent.mkdir(parents=True)
        path.write_text(src, encoding="utf-8")
    return held


def boundaries():
    events = []
    observations = []

    class Engine:
        def __init__(self, initial, k):
            events.append("construct")

        def apply(self, arg):
            events.append("answer")
            return (0,)

        def __del__(self):
            events.append("release")

    def tick():
        observations.append(tuple(events))
        return len(observations)

    ranking = SimpleNamespace(_validate_initial=lambda scores, k: events.append("setup"),
                              _validate_updates=lambda init, b: events.append("batch"))
    replies, clocks = a.execute(SimpleNamespace(ranking=ranking), SimpleNamespace(special=Engine),
                                "RANK", "Special", ((0,) * 256, 1, (((0, 1),), ())), tick)
    check(replies == [(0,), (0,)] and clocks == [2, 1])
    check(observations[:2] == [(), ("setup", "construct", "batch", "answer")])
    if sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)():
        check(observations[2] == observations[1] + ("answer", "release"))


def command(held, *args):
    out = StringIO()
    argv = ["driver.py", "--held-directory", str(held), *map(str, args)]
    with patch.object(sys, "argv", argv), redirect_stdout(out), redirect_stderr(out):
        d.main()
    return out.getvalue()


def study(held):
    for code in ("A", "B"):
        check(code + " ok" in command(held, "--check", code))
    reject(lambda: command(held, "--check", "C"), SystemExit)
    command(held, "--freeze")
    freeze = d.locked(held)
    mods = d.libraries(freeze)
    check(d.run_slot(mods, held, "A", a.VISIBLE)["status"] == "ok")
    check(Counter(mods.ranking.events) == {"setup": 10, "change": 30})
    paths = []
    for version in ("3.13.0", "3.15.0"):
        env = dict(python=version, machine="synthetic", os="test", hash_seed=d.HASH_SEED)
        path = d.HERE / (version + ".json")
        paths.append(path)
        with patch.object(d, "runtime", lambda: env), patch.object(
                d, "perf_counter_ns", count(1, 13).__next__):
            command(held, "--measure", "--out", path)
        command(held, "--verify", path)
        command(held, "--replay", path)
        data = d.read(path)
        body = d.unseal(data)
        slots = body["entries"]
        check(Counter(v["status"] for v in slots.values()) ==
              {"ok": 2, "missing": 92, "failed": 5})
        check(slots["E"]["stage"] == "answer" and slots["G"]["turn"] == 1)
        check(b"private details" not in d.wire(data))
        for code in "AB":
            for job in slots[code]["jobs"].values():
                check(all(x == [26, 13] for row in job["ns"] for x in row))
    report = command(held, "--report", *paths)
    check("Example standings" in report and "Record boundaries" in report
          and "Missing at freeze" in report and "IndexError" in report)
    for issue in ("order", "clock", "hash", "source", "missing", "replay"):
        bad = deepcopy(body)
        job = bad["entries"]["A"]["jobs"][str(a.SEEDS[0])]
        if issue == "order":
            job["order"][1] = job["order"][2]
        elif issue == "clock":
            job["ns"][0][0][0] = True
        elif issue == "source":
            bad["freeze"] = "abc"
        elif issue == "missing":
            del bad["entries"]["B"]
        elif issue == "hash":
            job["input"] = "bad"
        else:
            job["output"] = "a" * 64
        reject(lambda: d.verify(d.seal(bad), freeze, replay=held))
    # A pessimistic output-size check with all 99 slots and 19-digit cells.
    filled = deepcopy(body)
    for code in a.CODES:
        example = "A" if a.FAMILY[code] == "RANK" else "B"
        rep = deepcopy(slots[example])
        rep["label"] = "x" * 60
        for seed in a.SEEDS:
            job = rep["jobs"][str(seed)]
            job["order"] = a.orders(code, seed)
            job["ns"] = [[[2**63 - 1] * 2 for _ in range(5)] for _ in range(10)]
        filled["entries"][code] = rep
    size = len(d.wire(d.seal(filled))) + 1
    check(size < a.LIMIT)
    print("Synthetic 99-slot recording check", size, "bytes")
    path = d.app_path(held, "A")
    path.write_text("# changed", encoding="utf-8")
    reject(lambda: d.locked(held))


def main():
    schedules()
    contracts()
    boundaries()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        study(create(Path(tmp)))
    print("Synthetic application checks passed")


if __name__ == "__main__":
    main()
