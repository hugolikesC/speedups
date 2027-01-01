"""Verify each timed result, order, source and table of the CPython binding test."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as m


def serial(row):
    return json.dumps(row, separators=(",", ":"))


def rows(folder, replay):
    hashes = m.sources()
    jobs = {}
    pins = []
    config = None
    assert {f.name for f in folder.glob("*.jsonl")} == {"pass-1.jsonl", "pass-2.jsonl"}
    for t in (1, 2):
        file = folder / f"pass-{t}.jsonl"
        raw = file.read_bytes()
        pins.append(f"{sha256(raw).hexdigest()}  measurements/{file.name}\n")
        stream = iter(raw.decode("ascii").splitlines())
        first = next(stream)
        header = json.loads(first)
        if config is None:
            config = {k: header[k] for k in ("system", "cpu", "os", "python", "binaries")}
            lib = "libstepfast." + ("dylib" if config["system"] == "Darwin" else "so")
            assert list(config["binaries"]) == ["stepfast.py", lib, "stepfast_native.abi3.so"]
            assert all(len(bytes.fromhex(v)) == 32 for v in config["binaries"].values())
            assert config["binaries"]["stepfast.py"] == m.base.base.digest(HERE.parent/"stepfast.py")
        assert first == serial(dict(turn=t, **config, sources=hashes))
        for name, n, order in m.plan(t):
            arg = m.seed(t, name)
            text = next(stream)
            row = json.loads(text)
            if replay:
                state, answer = m.base.reference(name, arg, n)
            else:
                state, answer = tuple(row[3]), tuple(row[4])
                m.base.base.previous.checked(state)
                m.base.base.previous.checked(answer)
            times = row[-1]
            assert text == serial([name, n, arg, state, answer, order, times])
            assert len(times) == len(order) == 12
            data = {k: [] for k in m.METHODS}
            for method, (outer, setup, call) in zip(order, times):
                assert all(type(x) is int for x in (outer, setup, call))
                assert (setup == 0 if method in m.METHODS[:2] else setup > 0)
                assert call > 0 and setup + call <= outer
                data[method].append((outer, setup, call, setup + call))
            assert all(len(rows) == 3 for rows in data.values())
            values = {k: tuple(map(median, zip(*v))) for k, v in data.items()}
            values["best"] = tuple(map(min, zip(values["direct"], values["specialist"])))
            assert (t, n, name) not in jobs
            jobs[t, n, name] = values
        assert next(stream, None) is None
    assert len(jobs) == 216
    return jobs, config, "".join(pins)


PAIRS = [
    ("Import", "ctypes", "native", 1),
    ("First calculation after import", "ctypes", "native", 2),
    ("First use", "ctypes", "native", 3),
    ("First use vs ready Python", "best", "native", 3),
    ("First use vs literal Python", "direct", "native", 3),
    ("Whole command", "ctypes", "native", 0),
    ("Whole command vs better Python", "best", "native", 0)
]


def report(jobs, config):
    out = ["# CPython first-use measurements", "",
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
    names = m.base.ALL
    for n in m.SIZES:
        for t in (1, 2):
            for label in (*m.METHODS, "best"):
                means = [sum(jobs[t, n, k][label][i] for k in names)/len(names)/1e6 for i in range(4)]
                out.append(f"| {n:,} | {t} | {label} | "+" | ".join(
                    "—" if i == 1 and not x else f"{x:.6f}" for i, x in enumerate(means))+" |")
    out += ["", "Best takes the faster Python control for each job and clock. Both control "
            "functions are ready at the start of their inner clocks.", "",
            "## Ratios", "", "Above one favors the direct native extension. The comparison is "
            "against ctypes unless specified. Each count requires the same file to clear the "
            "threshold on both passes. Worst is the largest extension time divided by the "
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
            out.append(f"| {n:,} | {label} | {agg} | {per} | {counts} | {name} pass {t} {worst:.6g}× |")
    out += ["", "## Per-program results", "",
            "Smaller of the two ratios. Each row compares the native extension against "
            "ctypes or the better Python control, including the first import where applicable.", "",
            "| Program | Ticks | First use vs ctypes | First use vs ready Python | Command vs ctypes | Command vs Python |",
            "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for k in names:
        for n in m.SIZES:
            cells = []
            for index in (2, 3, 5, 6):
                _, a, b, i = PAIRS[index]
                cells.append(f"{min(jobs[t, n, k][a][i]/jobs[t, n, k][b][i] for t in (1, 2)):.6g}")
            out.append(f"| {k} | {n:,} | "+" | ".join(cells)+" |")
    return "\n".join(out)+"\n"


def check(root, mode):
    jobs, config, pins = rows(root / "measurements", mode != "tables")
    for file, text in (("TABLES.md", report(jobs, config)), ("measurements.sha256", pins)):
        path = root / file
        if mode == "write":
            path.write_bytes(text.encode("utf-8"))
        elif path.read_bytes() != text.encode("utf-8"):
            raise RuntimeError(file)
    print("Verified 2,592 single-query processes across 216 jobs.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("write", "verify", "tables"))
    check(HERE, parser.parse_args().mode)
