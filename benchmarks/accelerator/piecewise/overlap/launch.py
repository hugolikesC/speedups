"""Measure one supported rate product per new Python process."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit import applications, fingerprint, model

METHODS = ("Public", "Checked", "Literal", "Specialist")


def cases():
    data = []
    for n in (8, 200000):
        for i, team in enumerate(model.NAMES):
            module, expert = applications(team)
            length, e = module.generate(861410 + i, n)
            assert n == length
            model.validate(n, e)
            expected = model.oracle(n, e)
            assert expert(n, e) == expected
            data.append(("Fresh", team, n, e, expected))
    return data


def schedule(turn):
    ids = list(range(48))
    Random(891415).shuffle(ids)
    for i in (ids if turn == 1 else ids[::-1]):
        order = []
        rng = Random(646801 + i)
        for _ in range(3):
            block = list(METHODS)
            rng.shuffle(block)
            order.extend(block)
        yield i, order if turn == 1 else order[::-1]


def collect(turn, dest):
    data = cases()
    with TemporaryDirectory() as tmp, dest.open("x", encoding="ascii") as out:
        print(json.dumps([turn, platform.python_version(), platform.system(), platform.machine()]), file=out)
        for i, order in schedule(turn):
            job = data[i]
            _, team, n, e, answer = job
            path = Path(tmp) / f"{i}.json"
            path.write_text(json.dumps([n, e]), encoding="ascii")
            times = []
            for key in order:
                args = [sys.executable, "-IBS", "one.py", key, team, str(path)]
                start = perf_counter_ns()
                result = run(args, cwd=HERE, stdout=PIPE, stderr=PIPE, timeout=15)
                ns = perf_counter_ns() - start
                assert result.returncode == 0 and not result.stderr, result.stderr
                assert result.stdout == f"{answer}\n".encode("ascii") and ns > 0, (team, key, n)
                times.append(ns)
            print(json.dumps([i, team, n, fingerprint(job), times], separators=(",", ":")), file=out, flush=True)


def replay(turn, data):
    lines = (HERE / "measurements" / f"launch-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines) == 49
    meta = json.loads(lines[0])
    assert meta[0] == turn and meta[2:] == ["Darwin", "arm64"]
    assert meta[1].startswith("3.13." if turn == 1 else "3.15.")
    groups = {8: [], 200000: []}
    for (i, order), line in zip(schedule(turn), lines[1:]):
        j, team, n, digest, times = json.loads(line)
        assert i == j and (team, n) == data[i][1:3] and fingerprint(data[i]) == digest
        assert len(times) == 12 and all(type(v) is int and v > 0 for v in times)
        groups[n].append({k: median(v for key, v in zip(order, times) if key == k) for k in METHODS})
    assert all(len(v) == 24 for v in groups.values())
    return groups


def report():
    data = cases()
    lines = [
        "# What remains after a fresh Python launch?", "",
        "[Arithmetic comparison](RESULTS.md) · [Runner](one.py) · [First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)", "",
        "One prepared JSON file supplies one product to a fresh interpreter. Public is the unmodified 0.28.0 function. Checked includes the shortcut and the same full validation. "
        "Literal and Specialist are the direct loop and tailored formula for that application. Each child imports only its own implementation and reads the same input. "
        "The parent times process creation through exit and output capture, then requires the exact answer and an empty error stream.", "",
        "Every row compares 24 applications. Times are the mean of their per-job medians in milliseconds. Ratios divide the sum of the baseline medians by that of Checked. "
        "A number above one favors Checked. Wins, ties and losses use the same direction.", "",
        "| Pass | Length | Baseline | Baseline ms | Checked ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn in (1, 2):
        for n, rows in replay(turn, data).items():
            for base in ("Public", "Literal", "Specialist"):
                a = sum(v[base] for v in rows)
                b = sum(v["Checked"] for v in rows)
                ratios = [v[base] / v["Checked"] for v in rows]
                wins = sum(v > 1 for v in ratios)
                ties = ratios.count(1)
                lines.append(f"| {turn} | {n} | {base} | {a/24e6:.3f} | {b/24e6:.3f} | {a/b:.3f}× | "
                             f"{wins} | {ties} | {24-wins-ties} | {min(ratios):.3f}× | {max(ratios):.3f}× |")
    lines.extend(["", "All 1,152 child processes returned the required output. Three shuffled blocks ran per application and length. "
                  "The second pass reversed both orders. The machine was the same Apple Silicon Mac running CPython 3.13 and 3.15. "
                  "Each application used seed 861410 plus its roster position, different from the in-memory trial. "
                  "Timing excludes installation, input creation and parent-side checks. System file caches may be warm. "
                  "These timings include the different imports used by each implementation. Small differences may reflect launch noise."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("measure", "report", "verify"))
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--dest", type=Path)
    args = p.parse_args()
    if args.mode == "measure":
        if not args.turn or not args.dest:
            p.error("supply --turn and --dest")
        collect(args.turn, args.dest)
    elif args.mode == "verify":
        assert report().encode() == (HERE / "LAUNCH.md").read_bytes()
        print("Verified 1,152 launch observations")
    else:
        print(report(), end="")
