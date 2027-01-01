"""Recheck each loop result, work breakdown, time record and table."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect_loops as m


def serial(row):
    return json.dumps(row, separators=(",", ":"))


def rows(folder, replay, engine=None):
    if engine:
        sys.path.insert(1, str(engine))
        import instant_loop as api
    hashes = m.inputs()
    jobs = {}
    work = {}
    pins = []
    config = None
    assert {f.name for f in folder.glob("*.jsonl")} == {"pass-1.jsonl", "pass-2.jsonl"}
    for t in (1, 2):
        file = folder / f"pass-{t}.jsonl"
        pins.append(f"{m.digest(file)}  measurements/{file.name}\n")
        stream = iter(file.read_bytes().decode("ascii").splitlines())
        first = next(stream)
        header = json.loads(first)
        if config is None:
            config = {k: header[k] for k in ("python", "system", "os", "cpu", "binaries")}
            lib = "libstepfast." + ("dylib" if config["system"] == "Darwin" else "so")
            assert list(config["binaries"]) == [lib, "stepfast_native.abi3.so", "bytecode"]
            assert all(len(bytes.fromhex(v)) == 32 for v in config["binaries"].values())
        assert first == serial(dict(turn=t, **config, sources=hashes))
        for k, n, seed, order in m.schedule(t):
            text = next(stream)
            row = json.loads(text)
            if replay:
                answer = m.reference(k, n, seed)
            else:
                answer = m.result(tuple(row[3]) if type(row[3]) is list else row[3])
            parts, times = row[4], row[-1]
            assert text == serial([k, n, seed, answer, parts, order, times])
            assert list(parts) == ["concrete", "polynomial", "cycle", "native", "proofs"]
            assert all(type(x) is int and x >= 0 for x in parts.values())
            assert sum(list(parts.values())[:4]) == n and parts["proofs"] <= 32
            if engine:
                actual = api.report(m.path(k).read_bytes(), "solve", seed, n)
                assert m.result(actual.pop("value")) == answer and actual == parts
            assert len(times) == len(order) == 12
            data = {method: [] for method in m.METHODS}
            for method, (outer, setup, call) in zip(order, times):
                assert all(type(x) is int for x in (outer, setup, call))
                assert (setup == 0 if method in m.METHODS[:2] else setup > 0)
                assert call > 0 and setup + call <= outer
                data[method].append((outer, setup, call, setup + call))
            assert all(len(records) == 3 for records in data.values())
            values = {method: tuple(map(median, zip(*v))) for method, v in data.items()}
            values["best"] = tuple(map(min, zip(values["plain"], values["expert"])))
            assert (t, n, k) not in jobs
            jobs[t, n, k] = values
            work[t, n, k] = parts
        assert next(stream, None) is None
    assert len(jobs) == len(work) == 48
    return jobs, work, config, "".join(pins)


PAIRS = [
    ("Command", "plain", "source", 0),
    ("Command", "best", "source", 0),
    ("Command", "best", "installed", 0),
    ("Command", "source", "installed", 0),
    ("First use", "plain", "source", 3),
    ("First use", "best", "source", 3),
    ("First use", "best", "installed", 3),
    ("First use", "source", "installed", 3),
    ("After import", "plain", "source", 2),
    ("After import", "best", "source", 2),
]


def report(jobs, work, config):
    out = ["# Ordinary loop timings", "",
           "From [all observations](measurements) under the [fixed plan](PLAN.md). "
           "Each observation comes from a new Python process. The three internal intervals "
           "are import and loading, first computation, and their sum before taking a median. "
           "The outer clock includes the rest of the command. Times are means of per-job "
           "medians in milliseconds.", "",
           f"CPython {config['python']}, {config['system']} {config['os']}, {config['cpu']}.", ""]
    for k, v in config["binaries"].items():
        out.append(f"- {k} `{v}`")
    out += ["", "## Average elapsed time", "",
            "| Ticks | Pass | Method | Outer ms | Import ms | Call ms | First use ms |",
            "| ---: | ---: | --- | ---: | ---: | ---: | ---: |"]
    names = m.NAMES
    for n in m.SIZES:
        for t in (1, 2):
            for label in (*m.METHODS, "best"):
                means = [sum(jobs[t, n, k][label][i] for k in names)/len(names)/1e6 for i in range(4)]
                out.append(f"| {n:,} | {t} | {label} | "+" | ".join(
                    "—" if i == 1 and not x else f"{x:.6f}" for i, x in enumerate(means))+" |")
    out += ["", "Best takes the faster Python control for each job and clock. Both control "
            "functions are ready at the start of their inner clocks.", "",
            "## Ratios", "", "Each row divides the total for the left method by the total on the "
            "right. Above one favors the right. Each count requires the same file to clear the "
            "threshold on both passes. Worst is the largest right-side time divided by the "
            "comparison time for a single file and pass.", "",
            "| Ticks | Comparison | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >1.25× | Both >5× | Both >10× | Worst |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for n in m.SIZES:
        for label, left, right, i in PAIRS:
            def total(t, key):
                return sum(jobs[t, n, k][key][i] for k in names)
            scores = {(t, k): jobs[t, n, k][left][i] / jobs[t, n, k][right][i]
                      for t in (1, 2) for k in names}
            minima = [min(scores[t, k] for t in (1, 2)) for k in names]
            agg = " | ".join(f"{total(t, left)/total(t, right):.5f}" for t in (1, 2))
            per = " | ".join(str(sum(scores[t, k] > 1 for k in names)) for t in (1, 2))
            counts = " | ".join(str(sum(x > b for x in minima)) for b in (1, 1.25, 5, 10))
            worst, t, name = max((1/x, t, k) for (t, k), x in scores.items())
            out.append(f"| {n:,} | {label} {left} / {right} | {agg} | {per} | {counts} | {name} pass {t} {worst:.6g}× |")
    out += ["", "## Every file at one million iterations", "",
            "Counts show how many iterations were skipped by polynomial proofs or exact cycles. "
            "The four timing ratios are the worse of the two passes for the source translator.",
            "", "| File | Skipped 1 | Skipped 2 | Command vs plain | Command vs better | "
            "First use vs better | After import vs better |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    n = 1_000_000
    for k in names:
        cells = []
        for t in (1, 2):
            part = work[t, n, k]
            total = part["polynomial"] + part["cycle"]
            cells.append(f"{total:,}")
        for index in (0, 1, 5, 9):
            _, a, b, i = PAIRS[index]
            cells.append(f"{min(jobs[t, n, k][a][i]/jobs[t, n, k][b][i] for t in (1, 2)):.6g}")
        out.append(f"| [{k}](applications/{k}.py) | "+" | ".join(cells)+" |")
    return "\n".join(out)+"\n"


def check(root, mode, engine):
    jobs, work, config, pins = rows(root / "measurements", mode != "tables", engine)
    for file, text in (("TABLES.md", report(jobs, work, config)), ("measurements.sha256", pins)):
        path = root / file
        if mode == "write":
            path.write_bytes(text.encode("utf-8"))
        elif path.read_bytes() != text.encode("utf-8"):
            raise RuntimeError(file)
    print("Verified 576 single-query processes, 48 jobs and both Python answers." if mode != "tables"
          else "Verified 576 observations and derived tables.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("write", "verify", "tables"))
    parser.add_argument("--engine", type=Path)
    opt = parser.parse_args()
    check(HERE, opt.mode, opt.engine)
