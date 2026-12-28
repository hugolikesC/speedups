"""Temporary synthetic enrollment and fake clocks only. Never opens actual submissions."""
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native
import protocol as p
import tables
import trial

SOURCE = '''
from random import Random
def cases(seed):
    rng = Random(seed)
    table = (bytes([0, 1, 2, 3]), bytes([1, 2, 3, 3]), bytes(4))
    mapping = bytes(i % 3 for i in range(256))
    jobs = tuple((i % 4, rng.randbytes(4096).translate(mapping)) for i in range(8))
    return {"Fixture | one": (table, jobs)}

def special(label, table, histories):
    out = []
    for s, path in histories:
        for e in path:
            s = table[e][s]
        out.append(s)
    return tuple(out)
'''


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError, FileExistsError):
        return
    raise AssertionError("unexpected acceptance")


def clocks():
    events = []

    class Token:
        def __del__(self):
            events.append("release")

    class API:
        def validate(self, *args):
            events.append("validate")
            return Token()

        def direct(self, arg):
            events.append("call")
            return (0,)

    def stamp():
        events.append("timer")
        return len(events)

    with patch.object(trial, "perf_counter_ns", stamp):
        for mode in p.MODES:
            events.clear()
            trial.invoke(API(), None, "Direct", mode, "mock", (bytes(1),), ((0, b""),), True)
            required = (["timer", "validate", "call", "release", "timer"] if mode == "checked"
                        else ["validate", "timer", "call", "timer", "release"])
            p.need(events == required, "validation clock boundary")


def audit(c, root):
    held = root / "held"
    for code, source in (("A", SOURCE), ("B", SOURCE.replace("return tuple(out)", "return (True,)*len(out)")),
                         ("C", SOURCE.replace("4096", "2")), ("D", "raise RuntimeError()"),
                         ("E", SOURCE.replace("out = []", "assert histories\n    out = []"))):
        directory = held / code
        directory.mkdir(parents=True)
        (directory / "workload.py").write_text(source, encoding="ascii")
    errors = root / "reasons.json"
    errors.write_bytes(p.wire({"D": "outside protocol"}))

    def invoke(*args):
        with patch.object(sys, "argv", ["trial.py", "--held-directory", str(held), *map(str, args)]):
            trial.main()

    invoke("--freeze", "--failures", errors)
    reject(invoke, "--freeze")
    invoke("--check")
    frozen, accepted = trial.enrollments()
    slots = accepted["slots"]
    p.need(len(slots) == 99 and slots["A"]["status"] == "eligible"
           and all(slots[x]["status"] == "rejected" for x in "BCDE")
           and slots["D"]["sha256"] and slots["CU"]["status"] == "missing", "register")
    enrolled = held / "A" / "workload.py"
    enrolled.write_text(SOURCE + "\n", encoding="ascii")
    reject(p.unchanged, held, frozen)
    enrolled.write_text(SOURCE, encoding="ascii")

    files = []
    for version in ("313", "315"):
        env = dict(os="Synthetic", machine="Mock", python="3." + version[1:] + ".0",
                   hash_seed=trial.HASH_SEED)
        file = root / f"py{version}.json"
        stamps = count(0)
        with patch.object(trial, "runtime", return_value=env), patch.object(
                trial, "perf_counter_ns", lambda: next(stamps)):
            invoke("--measure", "--out", file)
        p.need(next(stamps) == 2*2*7*6*2, "timestamp count")
        files.append(file)
    invoke("--verify", *files)
    invoke("--replay", *files)
    data = p.read(files[0])
    for case in data["cases"].values():
        for mode in p.MODES:
            block = case[mode]
            warm, *orders = block["order"]
            p.need(warm == list(p.METHODS) and len(orders) == 6, "warmup")
            p.need(all(Counter(x) == Counter(p.METHODS) for x in zip(*orders, strict=True)), "positions")
            pairs = Counter(pair for row in orders for pair in zip(row, row[1:]))
            p.need(pairs == Counter(permutations(p.METHODS, 2)), "neighbors")
            p.need(all(values == [1]*6 for values in block["ns"].values()), "timing samples")
    for issue in ("order", "clock", "work", "input", "register"):
        bad = deepcopy(data)
        row = next(iter(bad["cases"].values()))
        if issue == "order":
            row["checked"]["order"][1].reverse()
        elif issue == "clock":
            row["provided"]["ns"]["Hand"][5] = True
        elif issue == "work":
            row["work"]["Converge"]["forward"] += 1
        elif issue == "input":
            row["info"]["output"] = "f"*64
        else:
            bad["study"]["register"]["A"]["status"] = "missing"
        reject(trial.verify, bad, c, held, frozen, accepted)
    text = StringIO()
    with redirect_stdout(text):
        tables.render(tables.paired(c, held, frozen, accepted))
    p.need("1/99" in text.getvalue() and "1.0000" in text.getvalue()
           and "Fixture &#124; one" in text.getvalue(), "tables")
    return p.fingerprint(data)


if __name__ == "__main__":
    clocks()
    with TemporaryDirectory() as directory, native.compiled() as library:
        folder = Path(directory)
        with patch.object(trial, "HERE", folder), patch.object(tables, "HERE", folder), \
             patch.object(native, "compiled", lambda: nullcontext(library)), \
             patch.object(trial, "perf_counter_ns", side_effect=AssertionError("real clock")), \
             redirect_stdout(StringIO()):
            digest = audit(library, folder)
    print("Synthetic protocol, evidence and paired reporting passed", digest)
