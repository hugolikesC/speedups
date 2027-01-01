"""Compare the checked Curve program, tailored Go formulas and launch diagnostics."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import trial

METHODS = ("Curve", "Tailored", "One", "Read")
MEASURED_CURVE = "8886dab57ad6527db7685d8cfeaf9b6f53d37a5ebd424370abc7da7c3a19e2c2"


def schedule(turn):
    order = list(range(96))
    Random(12034407).shuffle(order)
    for i in (order if turn == 1 else order[::-1]):
        rng = Random(554307 + i)
        plan = []
        for _ in range(5):
            block = list(METHODS)
            rng.shuffle(block)
            plan.extend(block)
        yield i, plan if turn == 1 else plan[::-1]


def identify(data, want):
    return sha256(data + b"\n" + want + b"\n").hexdigest()


def measure(turn, curve, control, dest):
    curve, control = curve.resolve(strict=True), control.resolve(strict=True)
    jobs = list(trial())
    assert len(jobs) == 96
    default = dict(os.environ)
    default.pop("GOMAXPROCS", None)
    single = dict(default, GOMAXPROCS="1")
    meta = dict(turn=turn, host=platform.system(), arch=platform.machine(), python=platform.python_version(),
                binaries=[sha256(path.read_bytes()).hexdigest() for path in (curve, control)])
    with TemporaryDirectory() as d, dest.open("x", encoding="ascii") as out:
        print(json.dumps(meta), file=out)
        for i, plan in schedule(turn):
            spec, data, answer = jobs[i]
            group, key, seed, n = spec
            path = Path(d) / f"{i}.json"
            path.write_bytes(data)
            commands = dict(Curve=[str(curve), str(path)], One=[str(curve), str(path)],
                            Tailored=[str(control), key, str(path)], Read=[str(control), "read", str(path)])
            ns = []
            for method in plan:
                cmd = commands[method]
                env = single if method == "One" else default
                expected = (str(n).encode("ascii") if method == "Read" else answer) + b"\n"
                start = perf_counter_ns()
                result = run(cmd, env=env, stdout=PIPE, stderr=PIPE, timeout=15)
                elapsed = perf_counter_ns() - start
                assert result.returncode == 0 and result.stdout == expected and not result.stderr, (spec, method, result)
                assert elapsed > 0
                ns.append(elapsed)
            print(json.dumps([i, spec, identify(data, answer), ns], separators=(",", ":")), file=out, flush=True)


def replay(turn, jobs):
    lines = (HERE / "measurements" / f"pass-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines) == 97
    meta = json.loads(lines[0])
    assert (meta["turn"], meta["host"], meta["arch"]) == (turn, "Darwin", "arm64")
    assert meta["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert len(meta["binaries"]) == 2 and meta["binaries"][0] == MEASURED_CURVE
    assert len(bytes.fromhex(meta["binaries"][1])) == 32
    results = {}
    for (i, plan), line in zip(schedule(turn), lines[1:]):
        j, spec, digest, times = json.loads(line)
        job, data, answer = jobs[i]
        assert i == j and tuple(spec) == job and digest == identify(data, answer)
        assert len(times) == len(plan) == 20 and all(type(t) is int and t > 0 for t in times)
        results[i] = {k: median(t for m, t in zip(plan, times) if m == k) for k in METHODS}
    assert len(results) == 96
    return meta["binaries"], [results[i] for i in range(96)]


def values(rows, method):
    original = sum(v["Curve"] for v in rows)
    other = sum(v[method] for v in rows)
    pairs = [v["Curve"] / v[method] for v in rows]
    return original / len(rows) / 1e6, other / len(rows) / 1e6, original / other, pairs


def report():
    jobs = list(trial())
    passes = [replay(t, jobs) for t in (1, 2)]
    assert len(jobs) == 96 and passes[0][0] == passes[1][0]
    assert list(schedule(1)) == [(i, p[::-1]) for i, p in reversed(list(schedule(2)))]
    rows = [p[1] for p in passes]
    def subset(page, n):
        return [row for i, row in enumerate(page) if jobs[i][0][3] == n]
    def summary(method):
        totals = [values(page, method)[2] for page in rows]
        ok = min(totals) >= 1.1 and all(values(subset(page, n), method)[2] >= 1 / 1.1
                                        for page in rows for n in (8, 200000))
        return " and ".join(f"{t:.3f}×" for t in totals), ("met" if ok else "missed")
    t, decision = summary("Tailored")
    o, other = summary("One")
    text = [
        "# Matched native launches", "",
        "[Plan](PLAN.md) · [Method](README.md) · [First pass](measurements/pass-1.jsonl) · [Second pass](measurements/pass-2.jsonl)", "",
        f"Curve took {t} as long overall as the tailored Go program. The latter {decision} the planned improvement threshold. "
        f"Relative to Curve with a single Go scheduler processor the factors were {o}. The single-processor setting {other} the threshold.", "",
        "Each factor divides the sum of Curve medians by the sum for the comparison method. Above one favors the comparison method. "
        "Times are the mean of the job medians in milliseconds. Wins count jobs where the comparison method took less time.", "",
        "| Pass | Seed set | Positions | Jobs | Comparison | Curve ms | Other ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn, page in enumerate(rows, 1):
        for family, n in (("Both", None), ("Both", 8), ("Both", 200000),
                          ("Earlier", 8), ("Earlier", 200000), ("Another", 8), ("Another", 200000)):
            batch = [row for i, row in enumerate(page) if (not n or jobs[i][0][3] == n)
                     and (family == "Both" or jobs[i][0][0] == family)]
            for method in ("Tailored", "One"):
                a, b, factor, pairs = values(batch, method)
                wins = sum(x > 1 for x in pairs)
                ties = pairs.count(1)
                text.append(f"| {turn} | {family} | {n or 'Both'} | {len(batch)} | {method} | {a:.3f} | {b:.3f} | "
                            f"{factor:.3f}× | {wins} | {ties} | {len(batch)-wins-ties} | {min(pairs):.3f}× | {max(pairs):.3f}× |")
    text.extend(["", "## How much time is left without the calculation?", "",
                 "Read uses the tailored program to load the JSON and print just the length. It is a diagnostic. "
                 "Subtracting these times cannot isolate computation because the paths, formatting and launch noise also differ.", "",
                 "| Pass | Curve ms | Tailored ms | One ms | Read ms |", "| ---: | ---: | ---: | ---: | ---: |"])
    for turn, page in enumerate(rows, 1):
        text.append(f"| {turn} | " + " | ".join(f"{values(page, m)[1]:.3f}" for m in METHODS) + " |")
    text.extend(["", "The 3,840 new processes returned 2,880 exact totals and 960 lengths. "
                 "Each pass used the same two prebuilt executables and 96 jobs from 24 applications with two seeds and two sizes. "
                 "Five shuffled blocks ran per job. The second pass reversed job and method order. The parent controller used CPython 3.13 and 3.15 on one Apple Silicon Mac. "
                 "The timer includes starting the program, opening the prepared file, calculating, output capture and exit. "
                 "The executables had already run and the file cache may be warm."])
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("measure", "report", "verify"))
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--curve", type=Path)
    p.add_argument("--control", type=Path)
    p.add_argument("--dest", type=Path)
    a = p.parse_args()
    if a.mode == "measure":
        if not (a.turn and a.curve and a.control and a.dest):
            p.error("provide --turn, --curve, --control and --dest")
        measure(a.turn, a.curve, a.control, a.dest)
    elif a.mode == "verify":
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified the 3,840 native launches")
    else:
        print(report(), end="")
