"""Synthetic-only audit. No real program or recording is loaded."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from fractions import Fraction
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables as report
from tables import need, trial


MODULE = '''
def label():
    return ("first | label", "second", "third", "adverse <script>")

def cases(seed):
    return {kind: (i, seed) for i, kind in enumerate(("first", "second", "third", "adverse"))}

def direct(x):
    return x[1], (x[0], True, b"answer")

strong = optimized = direct
'''


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("expected rejection")


def fake(code, version):
    """Each ordinary stream is exactly 2x. Both adverse streams are exactly 0.5x."""
    inputs = trial.program(trial.directory(code), code, trial.SEEDS, "replay")
    for i, (key, row) in enumerate(inputs["cases"].items()):
        regular = "/adverse/" not in key
        d, s = (50000, 200000) if (i + i//4) % 2 else (200000, 50000)
        times = [dict(direct=d, strong=s, optimized=25000 if regular else 100000)
                 for _ in range(6)]
        row.update(ns=times, order=trial.orders(key))
    runtime = dict(python="3." + version[1:] + ".0", os="Darwin", machine="arm64",
                   hash_seed=trial.t.HASH_SEED)
    return dict(format=1, runtime=runtime, sources=trial.pins(code), **inputs)


def write(code, version, record):
    path = trial.directory(code) / f"py{version}.json"
    path.write_bytes(report.encode(trial.e.seal(record)))
    return path


def modify(blob, reference, optimized, indices=range(6)):
    ordinary = [x for k, x in blob["cases"].items() if "/adverse/" not in k]
    for i in indices:
        for j, sample in enumerate(ordinary[i]["ns"]):
            sample.update(direct=(reference+j%2)//2, strong=(reference+j%2)//2,
                          optimized=(optimized+j%2)//2)


def gates(record):
    result = report.score(record)
    need(result["passes"] and result["reference_median4_ns"] == 200000, "inclusive thresholds")
    need(result["ordinary"]["faster"]["product"] == ["64", "1"]
         and result["ordinary"]["direct"]["geo"] == result["ordinary"]["strong"]["geo"] == "4.000000",
         "per-stream baseline")
    for target in ("duration", "geo", "wins", "adverse"):
        bad = deepcopy(record)
        if target == "duration":
            modify(bad, 99999, 49999, range(3))  # center 49,999.75 ns
        elif target == "geo":
            modify(bad, 100000, 50001, (0,))
        elif target == "wins":
            modify(bad, 100000, 100000, (0,))
            modify(bad, 100000, 25000, (1,))
        elif target == "adverse":
            row = next(v for k, v in bad["cases"].items() if "/adverse/" in k)
            for m in row["ns"]:
                m["optimized"] += 1
        flags = report.score(bad)["gates"]
        need([k for k, v in flags.items() if not v] == [target], (target, flags))

    # Median of paired minima is different from minimum of medians.
    row = {"ns": [dict(direct=i, strong=201-i) for i in (1, 2, 100, 101, 199, 200)]}
    need(min(report.twice(row, m) for m in ("direct", "strong")) == 201, "odd doubled median")
    need(report.us(201) == "0.1005", "half-ns formatting")
    need(report.root(Fraction(3999999, 2000000)**6, 6) == "2.000000", "half up")
    need(report.root(Fraction(199999949, 100000000)**6, 6) == "1.999999", "root below half")
    reject(report.load, b'{"A":1,"A":2}')


def audit(folder):
    need(len(report.ASSIGNMENTS) == 99 and report.ASSIGNMENTS[25:28] == ("Z", "AA", "AB"),
         "assignment order")
    for code in report.ASSIGNMENTS:
        path = trial.directory(code)
        path.mkdir(parents=True)
        for file, text in (("trial.py", MODULE), ("check.py", "# fixture"), ("README.md", code)):
            (path / file).write_text(text, encoding="utf-8")
        trial.freeze(code)
        for version in report.VERSIONS:
            record = fake(code, version)
            if code == "A" and version == "313":
                gates(record)
            if code == "B" and version == "315":
                modify(record, 1000000, 25000)
            if code == "C":
                modify(record, 2 * 10**18 + 1, 10**18)
            if code == "CU" and version == "313":
                modify(record, 100000, 50001)
            write(code, version, record)
    result = report.build()
    need(result["denominator"] == result["counts"]["ranked"] == 99 and len(result["leads"]) == 98,
         "complete denominator")
    need(result["ranking"] == ["C", "A", "B", *report.ASSIGNMENTS[3:]], "exact paired ranking")
    need(result["entries"]["C"]["score"] == result["entries"]["A"]["score"] == "2.000000",
         "rank before rounding")
    signature = report.sha256(report.encode(result)).hexdigest()

    # Retain only three pairs. Vary evidence independently of the record checksum.
    for code in report.ASSIGNMENTS[3:]:
        for v in report.VERSIONS:
            (trial.directory(code) / f"py{v}.json").unlink()
    for code in "DEFGHI":
        r = fake(code, "313")
        row = next(iter(r["cases"].values()))
        if code == "D":
            row["ns"][2]["optimized"] = True
        if code == "E":
            row["output"] = "0"*64
        if code == "F":
            row["order"].reverse()
        if code == "G":
            r["runtime"]["python"] = "3.15.0"
        if code == "H":
            r["runtime"]["machine"] = "x86_64"
        write(code, "313", r)
    failures = folder / "failures.json"
    failures.write_bytes(report.encode(dict(J="rejected | <hidden>", I="second runtime absent")))
    partial = report.build()
    need(partial["counts"] == dict(invalid=5, failed=2, missing=89, ranked=3), "failure counts")
    need(partial["entries"]["I"]["records"]["313"]["status"] == "verified", "one-sided record")
    out = StringIO()
    with redirect_stdout(out):
        report.render(partial)
    text = out.getvalue()
    need("3/99" in text and "## Lead A" in text and "&#124;" in text
         and "<script>" not in text and "<hidden>" not in text and "| CU | missing" in text,
         "complete escaped register")
    for code in "DEFGH":
        (trial.directory(code) / "py313.json").unlink()
    register = folder / "screen.json"
    with redirect_stdout(StringIO()):
        with patch.object(sys, "argv", ["tables.py", "--json", str(register)]):
            report.main()
        with patch.object(sys, "argv", ["tables.py", "--check", str(register)]):
            report.main()
            altered = report.load(register.read_bytes())
            altered["leads"] = ["Z"]
            register.write_bytes(report.encode(altered))
            reject(report.main)
    failures.write_bytes(report.encode(dict(A="attempted omission")))
    reject(report.build)
    failures.write_bytes(report.encode(dict(CV="unassigned")))
    reject(report.build)
    print("Synthetic complete-register digest", signature)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        with patch.object(trial, "directory", lambda code: folder / "programs" / code), \
             patch.object(report, "HERE", folder), \
             patch.object(trial, "perf_counter_ns", side_effect=AssertionError("clock forbidden")):
            audit(folder)
    print("All 99 synthetic pairs, rankings, evidence, boundaries and failure checks passed.")
