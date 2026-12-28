"""Self-contained toy sources and synthetic ticks. No submitted application is loaded."""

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
import evaluate as e
import trial as t
import tables

APP = """
def label():
    return "ordinary | toy", "adverse [test]"
def cases(seed):
    x = ("abc", b"bytes", None, True, seed)
    return {"ordinary": (x, x), "adverse": (x, (False, -seed))}
def special(x):
    return (1, x)
"""
PROGRAM = """
def direct(x):
    return (1, x)
strong = optimized = direct
"""
RIVAL = "def competitor(x): return (1, x)\n"


def reject(fn, *args):
    try:
        fn(*args)
    except (SystemExit, KeyError, OSError, ValueError, TypeError):
        return
    raise AssertionError("negative control unexpectedly passed")


def cli(*args):
    with patch.object(sys, "argv", ["trial.py", *map(str, args)]), \
            redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        t.main()


def basics():
    need = e.need
    need(len(t.LETTERS) == 99 and t.LETTERS[-1] == "CU", "inventory")
    for n in (1, 2, 3, 5, 26, 98, 99):
        need(sum((t.batch(f"{i}/{n}") for i in range(1, n+1)), ()) == t.LETTERS, "coverage")
    for bad in ("0/1", "3/2", "100/100", "1", "2.0/3", "01/1"):
        reject(t.batch, bad)
    methods = "01234"
    for key in t.LETTERS:
        warm, *rows = e.schedule(key)
        need(warm == methods and len(rows) == 10, "warmup")
        for column in zip(*rows, strict=True):
            need(Counter(column) == Counter(methods*2), "position balance")
        pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
        need(pairs == Counter(list(permutations(methods, 2))*2), "neighbor balance")
        for a, b in permutations(methods, 2):
            need(sum(r.index(a) < r.index(b) for r in rows) == 5, "pair balance")
    x = ("text-key", b"large", 2**255, None, (True, 1))
    clone = e.fresh((x, x), {})
    need(clone[0] is clone[1] and clone[0] is not x and e.stamp(clone) == e.stamp((x, x))
         and all(clone[0][i] is not x[i] for i in (0, 1)), "input copying")
    for bad in ([], 0.0, "é", 2**256, b"a" * 1048576):
        reject(e.stamp, bad)
    need(tables.median2([1_000_000, *range(1, 11)]) == 11, "warmup/median")
    need(tables.comparators(dict.fromkeys(e.METHODS, 5))["Fastest"] == "direct", "tie")


def arithmetic():
    def row(*costs):
        pairs = list(zip(e.METHODS, costs, strict=True))
        return {"status": {m: "ok" if n else "failed" for m, n in pairs},
                "ns": {m: [99999999] + [n * 1000] * 10 if n else [] for m, n in pairs}}
    jobs = [("A/k/1", row(8, 6, 3, 9, 12)), ("A/k/2", row(8, 6, 3, 1, 1)),
            ("B/k/1", row(6, 5, 2, 4, 3)), ("B/k/2", row(10, 8, 4, 6, 7)),
            ("C/k/1", row(3, 9, 5, 0, 11)), ("C/k/2", row(3, 9, 0, 4, 11))]
    e.need(tables.stats(jobs, "Fastest") ==
           (5, "0.0190", "0.0170", f"{0.9**0.2:.5f}", "0.33333", "2.00000", 3, 0, 2, "1/2"),
           "paired totals, speed ratios and eligibility")
    for method in ("All four", "Rival"):
        e.need(tables.stats(jobs, method)[0] == 4, "missing rival")
    for method in ("Base", "Special"):
        e.need(tables.stats(jobs, method)[-4:] == (4, 0, 1, "2/2" if method == "Base" else "1/2"),
               "control comparison")


def write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def fixtures(folder):
    held = folder.parent / "held"
    for code in t.LETTERS:
        paths = t.paths(code, held)
        if code != "E":
            write(paths["program"], PROGRAM)
        if code != "B":
            write(paths["rival"], RIVAL)
        if code != "K":
            write(paths["application"], APP)
    write(t.paths("C", held)["application"], APP.replace("(1, x)", "(True, x)"))
    write(t.paths("D", held)["application"], "raise ValueError('fixture')\n")
    write(t.paths("F", held)["application"], APP.replace("(x, x)", "[x, x]"))
    write(t.paths("G")["rival"], "raise ImportError('fixture')\n")
    write(t.paths("H")["program"], PROGRAM + """
n = 0
def optimized(x):
    global n
    n += 1
    if n == 2:
        raise ArithmeticError
    return (1, x)
""")
    write(t.paths("I")["program"], PROGRAM.replace("(1, x)", "[]"))
    write(t.paths("J")["program"], PROGRAM + "def direct(x): raise ValueError\n")
    write(t.paths("L")["rival"], "def competitor(:\n")
    write(t.paths("M")["rival"], "def competitor(x): return None\n")
    cli("--freeze", "--held-directory", held)
    reject(cli, "--freeze")
    manifest = t.read(folder / "sources.json")
    e.need(manifest == t.freeze(held) and b"held" not in t.wire(manifest), "stable pins")
    shutil.copytree(held, folder, dirs_exist_ok=True)
    e.need(t.freeze() == manifest, "relocatable seeds")
    return manifest


def run(folder):
    manifest = fixtures(folder)
    cli("--check", "--batch", "2/99")  # a missing rival is explicit and allowed
    reject(cli, "--check")             # all other synthetic failures are reported
    files = []
    for version, parts in (("3.13", 1), ("3.15", 3)):
        env = dict(python=version+".0", machine="mock", os="Mock", hash_seed=t.HASH_SEED)
        with patch.object(t, "environment", lambda: env), \
                patch.object(e, "perf_counter_ns", count(0, 7).__next__):
            for part in range(1, parts+1):
                path = folder / f"{version}-{part}.json"
                args = ("--measure", "--batch", f"{part}/{parts}", "--out", path)
                cli(*args)
                reject(cli, *args)
                files.append(path)
    cli("--verify", *files)
    cli("--replay", files[0])
    runs = tables.combine(manifest, files)
    reject(tables.combine, manifest, files[:-1])
    reject(tables.combine, manifest, files + [files[0]])
    with redirect_stdout(StringIO()) as output:
        tables.render(manifest, runs)
    report = output.getvalue()
    for text in ("missing-rival", "missing-program", "missing-application", "import-rival.SyntaxError",
                 "call.ArithmeticError@1", "output.ValueError@0", "mismatch.", "no-reference",
                 "input.ValueError", "import-application.ValueError", "CU/adverse", "All four"):
        e.need(text in report, text)
    e.need(len(report.encode("utf-8")) <= t.LIMIT, "report bound")
    body = t.unseal(t.read(files[0]))
    clean = next(iter(body["programs"]["A"]["jobs"].values()))
    e.need(tables.stats([("A/k/1", clean), ("A/k/2", clean)], "Base")[-4:] ==
           (0, 2, 0, "0/1"), "ties")
    late = body["programs"]["H"]["jobs"][f"H/ordinary/{body['seeds'][0]}"]
    e.need(late["ns"]["optimized"] == [7], "valid prefix")
    for field in ("status", "input", "output", "order", "ns"):
        modified = deepcopy(body)
        item = next(iter(modified["programs"]["A"]["jobs"].values()))
        if field == "ns":
            item[field]["direct"][3] = True
        else:
            item[field] = {}
        reject(t.verify, t.seal(modified), manifest)
    altered = deepcopy(t.unseal(manifest))
    altered["seeds"].reverse()
    reject(t.inventory, t.seal(altered))
    write(t.paths("A")["application"], APP + "\n")
    reject(t.inventory, manifest)
    print("Full toy matrix bytes", files[0].stat().st_size, "combined report", len(report.encode("utf-8")))


def main():
    basics()
    arithmetic()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "general/outsiders"
        folder.mkdir(parents=True)
        for file in t.sources():
            shutil.copy(HERE / file, folder / file)
        with patch.object(t, "HERE", folder), patch.object(e.gc, "collect", lambda *a: 0), \
                patch.object(e, "perf_counter_ns", side_effect=AssertionError("unexpected clock")):
            run(folder)
    print("Toy application, error, batching, replay and synthetic timing checks passed.")


if __name__ == "__main__":
    main()
