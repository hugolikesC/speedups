"""Fresh launches of the native command and three Python controls."""
from argparse import ArgumentParser
from hashlib import sha256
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
from reference import jobs

BASIC = ("Curve", "Python")
ALL = BASIC + ("Literal", "Specialist")


def schedule(turn):
    indices = list(range(96))
    Random(710133).shuffle(indices)
    for i in (indices if turn == 1 else indices[::-1]):
        order = []
        rng = Random(184673 + i)
        for _ in range(3):
            block = list(ALL if i < 48 else BASIC)
            rng.shuffle(block)
            order.extend(block)
        yield i, order if turn == 1 else order[::-1]


def key(job):
    return sha256(repr(job).encode("ascii")).hexdigest()


def measure(turn, binary, dest):
    data = list(jobs())
    assert len(data) == 96
    binary = str(binary.resolve(strict=True))
    with TemporaryDirectory() as temp, dest.open("x", encoding="ascii") as out:
        meta = [turn, platform.python_version(), platform.system(), platform.machine(),
                sha256(Path(binary).read_bytes()).hexdigest()]
        print(json.dumps(meta), file=out)
        for i, order in schedule(turn):
            group, name, n, e, answer = data[i]
            path = Path(temp) / f"{i}.json"
            path.write_text(json.dumps([n, e]), encoding="ascii")
            times = []
            for method in order:
                cmd = ([binary, str(path)] if method == "Curve" else
                       [sys.executable, "-IBS", "child.py", method, name, str(path)])
                start = perf_counter_ns()
                result = run(cmd, cwd=HERE, stdout=PIPE, stderr=PIPE, timeout=15)
                ns = perf_counter_ns() - start
                assert result.returncode == 0 and not result.stderr, (method, name, result.stderr)
                assert result.stdout == f"{answer}\n".encode("ascii") and ns > 0, (method, name)
                times.append(ns)
            print(json.dumps([i, group, name, n, key(data[i]), times], separators=(",", ":")), file=out, flush=True)


def replay(turn, data):
    lines = (HERE / "measurements" / f"launch-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines) == 97
    meta = json.loads(lines[0])
    assert meta[0] == turn and meta[2:4] == ["Darwin", "arm64"]
    assert meta[1].startswith("3.13." if turn == 1 else "3.15.") and len(bytes.fromhex(meta[4])) == 32
    groups = {g: [] for g in ("Tiny", "Long", "New", "Huge")}
    for (i, order), line in zip(schedule(turn), lines[1:]):
        j, group, name, n, digest, times = json.loads(line)
        assert i == j and (group, name, n) == data[i][:3] and key(data[i]) == digest
        assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
        groups[group].append({k: median(t for method, t in zip(order, times) if method == k)
                              for k in (ALL if i < 48 else BASIC)})
    assert all(len(rows) == 24 for rows in groups.values())
    return meta[4], groups


def report():
    data = list(jobs())
    assert len(data) == 96
    runs = [replay(i, data) for i in (1, 2)]
    assert runs[0][0] == runs[1][0]
    lines = [
        "# One exact sum per process", "",
        "[Method](README.md) · [First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)", "",
        "Each row compares one command with Curve over the same 24 problems. Times in milliseconds are the mean of per-job medians. "
        "Each ratio divides the sum of the other program’s medians by the sum for Curve. Values above one favor Curve. "
        "Wins and losses refer to Curve on individual jobs.", "",
        "| Pass | Group | Other | Curve ms | Other ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn, (_, groups) in enumerate(runs, 1):
        for group, rows in groups.items():
            for method in tuple(rows[0])[1:]:
                a = sum(v[method] for v in rows)
                b = sum(v["Curve"] for v in rows)
                ratios = [v[method] / v["Curve"] for v in rows]
                wins = sum(r > 1 for r in ratios)
                ties = ratios.count(1)
                lines.append(f"| {turn} | {group} | {method} | {b/24e6:.3f} | {a/24e6:.3f} | {a/b:.3f}× | "
                             f"{wins} | {ties} | {24-wins-ties} | {min(ratios):.3f}× | {max(ratios):.3f}× |")
    lines.extend(["", "All 1,728 launches matched the expected answer. Tiny and Long cover 24 earlier applications at 8 and 200,000 positions. "
                  "New and Huge use different expressions at 200,000 and 10¹⁵ positions. Python is the checked 0.28.0 method. Literal and Specialist are the direct Python loop and a tailored Python formula for each earlier application.", "",
                  "Each program starts from a prepared JSON file. Timing includes launch, imports, reading, computation, output capture and exit. "
                  "Input generation, build, installation and parent-side verification are separate. File caches can be warm. "
                  "Three shuffled blocks per problem ran on one Apple Silicon Mac with CPython 3.13 and 3.15. The second pass reversed both orders. "
                  "The native binary was identical. These comparisons include interpreter costs and do not isolate arithmetic speed."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("verify", "report", "measure"))
    p.add_argument("--binary", type=Path)
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--dest", type=Path)
    args = p.parse_args()
    if args.mode == "measure":
        if not args.turn or not args.dest or not args.binary:
            p.error("supply --turn, --binary and --dest")
        measure(args.turn, args.binary, args.dest)
    elif args.mode == "verify":
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified 1,728 fresh processes")
    else:
        print(report(), end="")
