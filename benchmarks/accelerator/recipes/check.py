"""Exercise the entire protocol with temporary recipes, a fake engine and a counter."""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


RUNTIME = """
class Accelerator:
    def __init__(self, strategy="auto", capacity=4096, verify=False):
        self.config = strategy, capacity, verify
        self.used = False
"""

GOOD = """
from speedups.accelerator import Accelerator

def label():
    return "Synthetic recipe"

def inputs(seed):
    frames = tuple((seed, i, -(1 << 100), None, b"x", "海") for i in range(8))
    return {"local": frames, "turnover": (False, frames[::-1])}

def direct(data):
    frames = data[1] if len(data) == 2 else data
    return tuple((True, 3, None, "z", b"z", row) for row in frames)

def integrated(engine, data):
    if type(engine) is not Accelerator or engine.used:
        raise ValueError("factory")
    engine.used = True
    return direct(data)
"""


def setup(root):
    for name in d.SOURCES:
        shutil.copyfile(d.HERE/name, root/name)
    runtime = root/"frozen"/"speedups"
    runtime.mkdir(parents=True)
    (runtime/"__init__.py").write_bytes(b"")
    (runtime/"accelerator.py").write_text(RUNTIME, encoding="utf-8")
    sources = {
        "A": GOOD,
        "B": GOOD.replace("return direct(data)",
                          "return tuple((1,) + row[1:] for row in direct(data))"),
        "C": GOOD.replace("range(8)", "range(7)"),
        "D": GOOD.replace("return direct(data)", """
    if len(data) == 2 and data[1][0][0] > 2:
        raise ValueError("late error")
    return direct(data)"""),
        "E": "raise KeyboardInterrupt",
        "F": GOOD.replace("return direct(data)", "return ([],)*8"),
        "G": "raise RuntimeError",
        "Z": GOOD,
        "AA": GOOD,
        "CU": GOOD,
    }
    for code, src in sources.items():
        (root/code).mkdir()
        (root/code/"example.py").write_text(src, encoding="utf-8")


def reject(fn, *args):
    try:
        fn(*args)
    except d.Problem:
        return
    raise AssertionError("invalid record accepted")


def schedule():
    for c in d.CODES:
        for key in d.PROFILES:
            warm, *rows = d.schedule(c, key)
            d.need(sorted(warm) == list("0123"), "warm order")
            d.need(all(sorted(col) == list("0123") for col in zip(*rows)), "positions")
            pairs = Counter((x, y) for row in rows for x, y in zip(row, row[1:]))
            d.need(len(pairs) == 12 and all(x != y and n == 1 for (x, y), n in pairs.items()),
                   "neighbors")
            cell = dict(order=[warm]+rows, ns=[[1]*4]+[[100*j+int(i) for i in seq]
                                                         for j, seq in enumerate(rows, 1)])
            d.need(tables.median(cell) == [500, 502, 504, 506], "balanced median")


def workflow(root):
    command = d.main
    mock = dict(build="313", micro=19, machine="arm64", system="Darwin", seed=d.HASH)
    with (patch.object(d, "runtime", lambda: mock.copy()),
          patch.object(d, "perf_counter_ns", count(1, 19).__next__)):
        for tag, seed in zip(d.BUILDS, (d.HASH, "813941")):
            mock.update(build=tag, seed=seed)
            command(["--check"])
            command(["--replay", str(root/f"admit{tag}.json")])
        lock = d.locked()
        gates = d.admissions(lock)
        rows = gates[0]["rows"]
        d.need(rows["B"]["reason"] == "different answers" and rows["E"]["status"] == "excluded"
               and all(rows[c]["status"] == "failed" for c in "BCFG"), "admission failures")
        alternate = deepcopy(gates)
        alternate[1]["rows"]["A"]["label"] = "Alternative"
        d.need(d.admitted(alternate, "A")["status"] == "disagree", "different builds")
        for tag in d.BUILDS:
            mock.update(build=tag, seed=d.HASH)
            files = []
            for i in range(1, 10):
                part = str(root/f"p{tag}-{i}.json")
                command(["--measure", "--batch", f"{i}/9", "--out", part])
                files.append(part)
            output = str(root/f"py{tag}.json")
            command(["--join", *reversed(files), "--out", output])
            command(["--verify", output, *files])
            command(["--replay", output])
            record = d.read(Path(output))
            d.need(record["rows"]["D"]["jobs"]["turnover"]["status"] == "failed",
                   "turnover error")
            timed = record["rows"]["A"]["jobs"]["local"]
            timed["ns"][1][1] += 1
            reject(d.validate, record, lock, gates)
            record["parts"] = {}
            timed["ns"][1][1] = True
            reject(d.validate, record, lock, gates)
            timed["ns"][1][1] = 19
            timed["order"][1] = timed["order"][2]
            reject(d.validate, record, lock, gates)
        rendered = StringIO()
        with redirect_stdout(rendered):
            tables.main([])
        report = rendered.getvalue()
        d.need("9/198" in report and "different answers" in report and "5/99" in report,
               "paired coverage")
        output = root/"RESULTS.md"
        output.write_bytes(report.encode())
        tables.main(["--check", str(output)])
        source = root/"frozen"/"speedups"/"accelerator.py"
        source.write_bytes(source.read_bytes()+b"\n")
        reject(d.locked)


def main():
    schedule()
    reject(d.pack, (0.0,), 100)
    reject(d.pack, (type("Label", (str,), {})("x"),), 100)
    reject(d.pack, 123, 3)
    reject(d.payload, (1,)*33)
    for n in (8, 32):
        d.need(d.payload((None, tuple(range(n))))["frames"] == n, "frame limit")
    with TemporaryDirectory(dir=d.HERE) as name:
        root = Path(name)
        setup(root)
        with (patch.object(d, "HERE", root), redirect_stdout(StringIO()), redirect_stderr(StringIO())):
            d.main(["--freeze", "--reject", "E=deliberate exclusion"])
            fake = d.load_runtime()
            with patch.object(d, "load_runtime", lambda: fake):
                workflow(root)
    print("Passed mock admission, source locks, type checks, order, joins, replay and reporting.")


if __name__ == "__main__":
    main()
