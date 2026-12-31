"""Compare direct counting with the released 0.28.0 implementation and application-specific answers."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import boundaries, model, public, read, route
from product import eligible
from speedups.piecewise import _solve, piecewise_sum

BASIC = ("Kernel", "Route", "Public", "Checked")
APP = BASIC + ("Literal", "Specialist")
GROUPS = ("Small", "Long", "Edges", "Other")
FILES = HERE / "measurements"


def applications(team):
    return (read(HERE / "apps" / team / "workload.py"),
            read(HERE / "custom" / team / "specialist.py").solve)


def jobs():
    for label, n in (("Small", 8), ("Long", 200000)):
        for i, team in enumerate(model.NAMES):
            module, expert = applications(team)
            length, e = module.generate(538661 + i, n)
            model.validate(n, e)
            assert n == length and eligible(e)
            want = model.oracle(n, e)
            assert expert(n, e) == want
            yield label, team, n, e, want, module.direct, expert
    for key, n, e, want in boundaries():
        yield "Edges", key, n, e, want, None, None
    for family in ("applications", "new"):
        for i, team in enumerate(model.NAMES):
            n, e = model.load(family, team).generate(538661 + i, 200000)
            model.validate(n, e)
            assert n == 200000 and not eligible(e), (family, team)
            yield "Other", family + "/" + team, n, e, model.oracle(n, e), None, None


def extra():
    count = 0
    for team in model.NAMES:
        module, expert = applications(team)
        for n in (8, 9, 17, 39, 67, 131, 512, 4096, 200000):
            for seed in (1, 17, 785300, 55179):
                length, e = module.generate(seed, n)
                assert n == length and eligible(e)
                model.validate(n, e)
                want = model.oracle(n, e)
                for fn in (module.direct, expert, _solve, route, piecewise_sum, public):
                    actual = fn(n, e)
                    assert type(actual) is int and actual == want, (team, n, seed, fn, actual, want)
                count += 1
    assert count == 864
    print("Verified", count, "additional application problems")


def order(turn):
    ids = list(range(168))
    Random(719993).shuffle(ids)
    return ids if turn == 1 else ids[::-1]


def plan(i, turn):
    rng = Random(918774 + i)
    steps = []
    for _ in range(5):
        block = list(APP if i < 48 else BASIC)
        rng.shuffle(block)
        steps.extend(block)
    return steps if turn == 1 else steps[::-1]


def fingerprint(job):
    return sha256(repr(job[:5]).encode("ascii")).hexdigest()


def collect(turn, dest):
    work = list(jobs())
    assert len(work) == 168
    with dest.open("x", encoding="ascii") as out:
        print(json.dumps([turn, platform.python_version(), platform.system(), platform.machine()]), file=out)
        for i in order(turn):
            group, name, n, expr, want, loop, expert = work[i]
            methods = dict(zip(APP, (_solve, route, piecewise_sum, public, loop, expert)))
            times = []
            for key in plan(i, turn):
                fn = methods[key]
                start = perf_counter_ns()
                value = fn(n, expr)
                ns = perf_counter_ns() - start
                assert type(value) is int and value == want and ns > 0, (group, name, key, want, value)
                times.append(ns)
            print(json.dumps([i, group, name, n, fingerprint(work[i]), times], separators=(",", ":")), file=out)


def replay(turn, work):
    data = (FILES / f"run-{turn}.jsonl").read_bytes().splitlines()
    assert len(data) == 169
    meta = json.loads(data[0])
    assert meta[0] == turn and meta[2:] == ["Darwin", "arm64"]
    assert meta[1].startswith("3.13." if turn == 1 else "3.15.")
    groups = {name: [] for name in GROUPS}
    for j, line in zip(order(turn), data[1:]):
        i, group, name, n, digest, ns = json.loads(line)
        assert j == i and (group, name, n) == work[i][:3] and digest == fingerprint(work[i])
        steps = plan(i, turn)
        assert len(steps) == len(ns) and all(type(v) is int and v > 0 for v in ns)
        groups[group].append({k: median(t for key, t in zip(steps, ns) if key == k)
                              for k in (APP if i < 48 else BASIC)})
    assert [len(rows) for rows in groups.values()] == [24, 24, 72, 48]
    return groups


def report():
    work = list(jobs())
    assert len(work) == 168
    lines = [
        "# Counting the overlap of two changing rates", "",
        "[Design and checks](README.md) · [First pass](measurements/run-1.jsonl) · [Second pass](measurements/run-2.jsonl)", "",
        "Each ratio is the sum of job medians in the baseline column divided by the sum in the candidate column. "
        "Values above one favor the candidate. Wins and losses refer to individual job medians. Times are sums in microseconds.", "",
        "Kernel is the 0.28.0 calculation on valid trees. Route includes recognizing the product and falling back for other trees. "
        "Public and Checked add the same full validation to Kernel and Route respectively. Literal is a direct application loop. "
        "Specialist uses a formula written for that particular generator. Neither application-specific method checks arbitrary trees.", "",
        "| Pass | Group | Baseline | Candidate | Baseline µs | Candidate µs | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn in (1, 2):
        for group, rows in replay(turn, work).items():
            comparisons = [("Public", "Checked"), ("Kernel", "Route")]
            if group in ("Small", "Long"):
                comparisons.extend([("Literal", "Checked"), ("Specialist", "Checked"), ("Specialist", "Route")])
            for base, key in comparisons:
                a = sum(row[base] for row in rows)
                b = sum(row[key] for row in rows)
                ratios = [row[base] / row[key] for row in rows]
                wins = sum(t > 1 for t in ratios)
                ties = ratios.count(1)
                losses = len(rows) - wins - ties
                lines.append(f"| {turn} | {group} | {base} | {key} | {a/1000:.3f} | {b/1000:.3f} | {a/b:.3f}× | "
                             f"{wins} | {ties} | {losses} | {min(ratios):.3f}× | {max(ratios):.3f}× |")
    lines.extend(["", "Small and Long use the same 24 application generators at 8 and 200,000 positions. "
                  "Edges uses 72 hand-derived problems of length one billion to one quadrillion. "
                  "Other uses 48 prior applications at 200,000 positions, none with a matching top-level product.", "",
                  "All 7,680 timed calls returned their expected integer. Five shuffled blocks per job ran under CPython 3.13, then 3.15 "
                  "in reverse job and method order on one Apple Silicon Mac. These are calls on prepared inputs in a running interpreter. "
                  "Generating expressions, checking answers, parsing source, imports and process startup are outside the measurements."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("verify", "report", "measure", "check"))
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--dest", type=Path)
    args = p.parse_args()
    if args.mode == "measure":
        if not args.turn or not args.dest:
            p.error("supply --turn and --dest")
        collect(args.turn, args.dest)
    elif args.mode == "check":
        extra()
    elif args.mode == "verify":
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified 7,680 product timing records")
    else:
        print(report(), end="")
