"""Screen candidate excerpts with syntax parsing and charged full-file fallback."""
from argparse import ArgumentParser
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fixtures import NAMES, SIZES, neighbours, module

METHODS = ("whole", *NAMES)
BLOCKS = 3


def readers():
    result = [None]
    digests = {}
    for name in NAMES:
        p = HERE / "candidates" / name / "reader.py"
        result.append(runpy.run_path(str(p))["extract"])
        digests[name] = sha256(p.read_bytes()).hexdigest()
    return result, digests


def plan(turn):
    catalog = neighbours()
    rng = Random(76212462)
    jobs = []
    for index, name in enumerate(NAMES):
        for size in SIZES:
            order = []
            for _ in range(BLOCKS):
                block = list(range(len(METHODS)))
                rng.shuffle(block)
                order.extend(block)
            jobs.append((index, size, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    for index, size, order in (jobs if turn == 1 else jobs[::-1]):
        tag, source, target = module(catalog, "applications", index, size, turn)
        yield tag, source, target, order


def whole(source, line):
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == "total" and node.lineno == line:
            return node
    raise AssertionError("missing function")


def sample(f, source, first, expected):
    start = perf_counter_ns()
    if not f:
        result = whole(source, first)
        elapsed = perf_counter_ns() - start
        assert ast.dump(result) == expected
        return "whole", elapsed
    try:
        piece = f(source, first, "total")
        if piece is None:
            why = "declined"
        elif type(piece) is not bytes or not piece:
            why = "invalid"
        else:
            body = ast.parse(piece).body
            cost = perf_counter_ns() - start
            if len(body) == 1 and ast.dump(body[0]) == expected:
                return "hit", cost
            why = "different"
    except Exception as exc:
        why = type(exc).__name__
    elapsed = perf_counter_ns() - start
    # A miss cannot accelerate the real wrapper. Charge a full parse again.
    start = perf_counter_ns()
    result = whole(source, first)
    elapsed += perf_counter_ns() - start
    assert ast.dump(result) == expected
    return why, elapsed


def record(turn, path):
    functions, digests = readers()
    with path.open("x", encoding="ascii") as out:
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), candidates=digests)
        print(json.dumps(head), file=out)
        for i, (tag, source, target, order) in enumerate(plan(turn), 1):
            expected = ast.dump(ast.parse(target).body[0])
            reasons = {}
            durations = []
            for k in order:
                why, elapsed = sample(functions[k], source, tag[4], expected)
                assert why == reasons.setdefault(METHODS[k], why) and elapsed > 0
                durations.append(elapsed)
            print(json.dumps([tag, reasons, durations], separators=(",", ":")), file=out, flush=True)
            if i % 24 == 0:
                print(path.name, i, "of 72 cases", flush=True)


def replay(version, turn):
    p = HERE / "screening" / f"readers-{version}-{turn}.jsonl"
    data = p.read_bytes().splitlines()
    head = json.loads(data[0])
    functions, digests = readers()
    assert head["turn"] == turn and head["python"].startswith(f"3.{version[1:]}.")
    assert head["candidates"] == digests and head["system"] == "Darwin" and head["cpu"] == "arm64"
    values = {}
    for line, (meta, source, target, order) in zip(data[1:], plan(turn), strict=True):
        tag, reasons, times = json.loads(line)
        assert tag == meta and set(reasons) == set(METHODS) and reasons["whole"] == "whole"
        assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
        row = {}
        for k, name in enumerate(METHODS):
            assert isinstance(reasons[name], str) and reasons[name]
            row[name] = (reasons[name], median(t for j, t in zip(order, times) if j == k))
        assert (tag[0], tag[1]) not in values
        values[tag[0], tag[1]] = row
    assert len(values) == 72
    return head["python"], values


def tables():
    versions = {}
    sums = {}
    counts = {m: Counter() for m in METHODS}
    for version in ("313", "315"):
        for turn in (1, 2):
            actual, values = replay(version, turn)
            assert actual == versions.setdefault(version, actual)
            for size in SIZES:
                for m in METHODS:
                    rows = [r[m] for (_, g), r in values.items() if g == size]
                    assert len(rows) == 24
                    sums[m, size, version, turn] = sum(t for _, t in rows)
                    counts[m].update(label for label, _ in rows)
    rating = {}
    for name in NAMES:
        rating[name] = sum(sums[name, size, version, turn] for size in SIZES
                           for version in versions for turn in (1, 2))
    out = ["# Locating and parsing one function", "",
           "Each method saw the same 72 modules on each pass. Each timing includes locating a function and "
           "parsing its excerpt. An unusable excerpt also pays for the whole-file route. This screen omits "
           "imports, opening the file, matching the loaded code and running the calculation. An accepted excerpt "
           "must reproduce the function’s syntax. It cannot authorize an answer.", "",
           "The table is ordered by summed time across the 288 comparisons per candidate. Time totals are sums "
           "of three-sample medians. Hit and miss counts cover both Python versions and both passes. A miss "
           "includes a decline, unsuitable syntax, a different tree or an exception. Ratios divide the full parse "
           "time by the candidate time. Each pair lists the smallest and largest ratios over four comparisons.", "",
           "| Candidate | Hits | Declines | Other misses | Total ms | Single | 16 KiB | 192 KiB |",
           "| --- | ---: | ---: | ---: | ---: | --- | --- | --- |"]
    for m in sorted(NAMES, key=rating.get):
        reasons = counts[m]
        hit, decline = reasons["hit"], reasons["declined"]
        assert sum(reasons.values()) == 288
        columns = []
        for size in SIZES:
            ratios = [sums["whole", size, version, turn] / sums[m, size, version, turn]
                      for version in versions for turn in (1, 2)]
            columns.append(f"{min(ratios):.2f}–{max(ratios):.2f}×")
        out.append(f"| [{m}](candidates/{m}/reader.py) | {hit} | {decline} | {288-hit-decline} | "
                   f"{rating[m]/1e6:.3f} | " + " | ".join(columns) + " |")
    out.extend(["", "## Per-pass costs", "",
                "Times below are milliseconds across 24 modules at each size. The whole row uses the full "
                "syntax tree. The two numbers in each column use different neighbouring code and position.", ""])
    for v, version in versions.items():
        out.extend([f"### Python {version}", "",
                    "| Candidate | Single | 16 KiB | 192 KiB |",
                    "| --- | ---: | ---: | ---: |"])
        for m in METHODS:
            costs = [" / ".join(f"{sums[m, size, v, t]/1e6:.3f}" for t in (1,2)) for size in SIZES]
            out.append(f"| {m} | " + " | ".join(costs) + " |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "write", "verify"))
    parser.add_argument("--turn", type=int, choices=(1,2))
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    if args.action == "record":
        if not args.turn or not args.dest:
            parser.error("record requires --turn and --dest")
        args.dest.mkdir(parents=True, exist_ok=True)
        version = f"{sys.version_info.major}{sys.version_info.minor}"
        record(args.turn, args.dest / f"readers-{version}-{args.turn}.jsonl")
    else:
        page = tables()
        path = HERE / "SCREENING.md"
        if args.action == "write":
            path.write_text(page, encoding="utf-8")
        else:
            assert page == path.read_text(encoding="utf-8")
        print("Checked 21,600 extraction and parsing measurements")
