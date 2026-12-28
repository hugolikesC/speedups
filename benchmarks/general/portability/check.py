"""Exercise the portability framework using toy applications and fake ticks only."""

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t
import tables

READ = """
def cases(seed):
    ordinary = tuple((i%4, seed, i%3, i) for i in range(128))
    adverse = tuple((i%4, seed+i, i+1, i) for i in range(128))
    return {'ordinary': (ordinary, ()), 'adverse': (adverse, ())}

def compute(row):
    return (row[1], row[0]) if row[0] else (row[2], 0)

def special(rows, requests):
    return tuple(map(compute, rows))
"""

FIND = """
def cases(seed):
    rows = tuple((k%37, k, seed) for k in range(256))
    q = tuple(seed+i for i in range(11))
    return {'ordinary': (rows, q+(-1,)), 'adverse': (rows, (-1,)+q[::-1])}

def project(row):
    return row[0]+row[2]

def special(rows, requests):
    keys = list(map(project, rows))
    return tuple(keys.index(q) if q in keys else -1 for q in requests)
"""


def reject(fn, *args):
    try:
        fn(*args)
    except (SystemExit, ValueError, OSError, TypeError):
        return
    raise AssertionError("accepted invalid control")


def cli(*args):
    with patch.object(sys, "argv", ["trial.py", *map(str, args)]), \
            redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
        t.main()
        return out.getvalue()


def coverage():
    t.need(len(t.LETTERS) == 99 and t.LETTERS[-1] == "CU" and
           Counter(t.FAMILY.values()) == {"READ": 50, "FIND": 49}, "assignment order")
    for code in t.LETTERS:
        warm, *rows = t.orders(code)
        t.need(set(warm) == set(t.METHODS) and len(rows) == 8, "warmup")
        for block in (rows[:4], rows[4:]):
            pairs = [pair for row in block for pair in zip(row, row[1:])]
            t.need(Counter(pairs) == Counter(permutations(t.METHODS, 2)), "neighbors")
            for col in zip(*block, strict=True):
                t.need(Counter(col) == Counter(t.METHODS), "positions")
    item = (1, 2, 3)
    copied, _ = t.fresh(((item, item), ()))
    t.need(copied[0] is not item and copied[0] is not copied[1], "shared hash state")
    reject(t.stamp, "READ", ((True, 1),), 1)
    reject(t.stamp, "FIND", ((0, 1),), 1)
    reject(t.inputs, "READ", (((False, 2, 3),)*128, ()))
    reject(t.inputs, "FIND", ((item,)*2048, tuple(range(96))))


def large(manifest, data):
    # Bound the wire size for a full toy enrollment even with 19-digit times.
    lock, record = deepcopy(t.unseal(manifest)), deepcopy(t.unseal(data))
    rows = record["cases"]
    for code in t.LETTERS:
        example = "A" if t.FAMILY[code] == "READ" else "B"
        lock["entries"][code] = lock["entries"][example]
        for seed in t.SEEDS:
            for label in t.KINDS:
                key = f"{code}/{label}/{seed}"
                row = deepcopy(rows[f"{example}/{label}/{seed}"])
                row["order"] = t.orders(key)
                row["warmup_ns"] = dict.fromkeys(t.METHODS, 10**18)
                row["ns"] = {k: [10**18]*8 for k in t.METHODS}
                rows[key] = row
    record["sequence"] = list(rows)
    record["manifest"] = t.seal(lock)
    envelope = t.seal(record)
    size = len(t.wire(envelope)) + 1
    with redirect_stdout(StringIO()) as out:
        tables.render(record["manifest"], [envelope, envelope])
    report_size = len(out.getvalue().encode("utf-8"))
    t.need(len(rows) == 396 and max(size, report_size) < t.LIMIT, "size bounds")
    print("Toy full enrollment JSON and Markdown bytes", size, report_size)


def run(folder):
    held = folder.parent / "held"
    for code, source in (("A", READ), ("B", FIND), ("CU", READ),
                         ("C", 'raise AssertionError("must not import")')):
        directory = held / code
        directory.mkdir(parents=True)
        (directory / "workload.py").write_text(source)
    cli("--freeze", "--held-directory", held, "--reject", "C=invalid-contract")
    reject(cli, "--freeze")
    manifest = t.read(folder / "sources.json")
    t.need(b"held" not in t.wire(manifest), "unexpected path")
    for code in ("A", "B", "CU"):
        shutil.copytree(held / code, folder / code)
    t.need(t.enrollment(manifest) == ["A", "B", "CU"], "enrollment")
    cli("--check")
    for version in ("3.13", "3.15"):
        env = dict(python=version+".0", machine="mock", os="Mock", hash_seed=t.HASH_SEED)
        dest = folder / ("py" + version.replace(".", "") + ".json")
        ticks = count(1, 7)
        with patch.object(t, "environment", lambda: env), patch.object(t, "perf_counter_ns", ticks.__next__):
            cli("--measure", "--out", dest)
        t.need(next(ticks) == 1 + 12*9*4*2*7, "measurement count")
        reject(cli, "--measure", "--out", dest)
        cli("--verify", dest)
        cli("--replay", dest)
    files = tables.checked(manifest)
    with redirect_stdout(StringIO()) as out:
        tables.render(manifest, files)
    t.need("invalid-contract" in out.getvalue() and "CU/adverse" in out.getvalue(), "report")
    first = next(iter(t.unseal(files[0])["cases"].values()))
    other = deepcopy(first)
    other["ns"]["Simple"] = [1] * 8
    t.need(tables.summarize([first, other], "Best")[-4:] == (0, 1, 1, 0), "tie and loss")
    for field in ("input", "output", "general_calls", "order", "ns", "warmup_ns"):
        modified = deepcopy(t.unseal(files[0]))
        row = next(iter(modified["cases"].values()))
        if field == "ns":
            row[field]["Direct"][2] = True
        elif field == "order":
            row[field][2].reverse()
        else:
            row[field] = 0
        reject(t.verify, t.seal(modified), manifest)
    large(manifest, files[0])
    (folder / "A/workload.py").write_text(READ + "\n")
    reject(t.verify, files[0], manifest)
    # A new intake must check every included program, even after the first error.
    (folder / "A/workload.py").write_text(READ.replace("row[0] else", "len(row) else"))
    (folder / "B/workload.py").write_text(FIND.replace("else -1", "else True"))
    second = folder / "second.json"
    cli("--freeze", "--manifest", second)
    with redirect_stderr(StringIO()) as errors:
        reject(t.collect, t.read(second), False)
    messages = errors.getvalue()
    t.need("A TypeError" in messages and "B ValueError" in messages and "CU passed" in messages,
           "incomplete diagnostics")
    t.need(t.read(folder / "sources.json") == manifest, "lost original enrollment")


def main():
    coverage()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "general" / "portability"
        folder.mkdir(parents=True)
        for f in (*t.PINS, "trial.py", "tables.py", "check.py", "PLAN.md"):
            target = folder / f
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE / f, target)
        with patch.object(t, "HERE", folder), patch.object(t.gc, "collect", lambda *args: 0), \
                patch.object(t, "perf_counter_ns", side_effect=AssertionError("unexpected clock")):
            run(folder)
    print("Mock enrollment, optimizers, clocks, verification, replay and reports passed.")


if __name__ == "__main__":
    main()
