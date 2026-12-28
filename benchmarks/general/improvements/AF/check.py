"""Bounded differential checks. Supply the two reviewed Python source files."""

import ast
import importlib.util
from itertools import combinations_with_replacement, product
from pathlib import Path
from random import Random
import sys

from improved import improved


MAX = (1 << 64) - 1


def load_reviewed(name, path):
    # Catch unexpected imports or top-level actions in the reviewed modules.
    # This check supplements manual review and assumes trusted source files.
    tree = ast.parse(Path(path).read_bytes())
    allowed = {"bisect", "itertools", "operator", "random"}
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if isinstance(node, ast.Assign) and ast.unparse(node) == "_OPEN = 1 << 64":
            continue
        if isinstance(node, ast.ImportFrom) and not node.level and node.module in allowed:
            continue
        if isinstance(node, ast.FunctionDef) and not node.decorator_list:
            continue
        raise ValueError("unreviewed top-level statement")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and node not in tree.body:
            raise ValueError("unexpected import")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {"exec", "eval", "compile", "open", "__import__"}:
                raise ValueError("unexpected call")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tiny_oracle(payload):
    kind, data, queries = payload
    # Enumerate plans independently of any monotone sweep.
    feasible = []
    if kind == "route":
        stack = [(0, MAX, 0)]
        while stack:
            vertex, limit, cost = stack.pop()
            if vertex == len(data) - 1:
                feasible.append((limit, cost))
            for dest, cap, fee in data[vertex]:
                stack.append((dest, min(limit, cap), cost + fee))
        return tuple(min((cost for cap, cost in feasible if cap >= x), default=None)
                     for x in queries)
    if kind == "schedule":
        for subset in product((0, 1), repeat=len(data)):
            jobs = sorted(job for job, take in zip(data, subset) if take)
            limit = min((b[0] - a[1] for a, b in zip(jobs, jobs[1:])), default=MAX)
            feasible.append((limit, sum(job[2] for job in jobs)))
        return tuple(max(pay for cap, pay in feasible if cap >= x) for x in queries)

    if not data:
        return (0,) * len(queries)
    for cuts in product((0, 1), repeat=len(data) - 1):
        left = width = 0
        for right, cut in enumerate(cuts + (1,), 1):
            if cut:
                part = data[left:right]
                width = max(width, max(part) - min(part))
                left = right
        feasible.append((width, sum(cuts) + 1))
    return tuple(min(count for width, count in feasible if width <= x) for x in queries)


def small():
    q = (MAX, 1, 0, 3, 2, 1, MAX - 1)
    for kind, data in (("route", ((),)), ("signal", ()), ("schedule", ())):
        yield kind, data, ()
        yield kind, data, q
    yield "route", (((1, MAX, MAX),), ((2, MAX, MAX),), ()), q
    yield "route", (((2, MAX, 0),), ((3, MAX, 0),), (), ()), q
    yield "route", (((1, 3, 0), (2, 2, 0)), ((2, 3, 0),), ((3, 1, 8),), ()), q
    yield "schedule", ((MAX - 1, MAX, MAX), (0, 1, MAX), (1, 2, MAX)), q
    yield "schedule", ((4, 8, 1), (4, 5, 0), (1, 4, 3), (4, 8, 1)), q
    yield "schedule", ((0, 1, 2), (3, 6, 4), (7, 9, 1),
                       (21, 24, 9), (18, 20, 2), (16, 19, 2)), (1, 5, 2, 0, 0)
    yield "signal", (-MAX, MAX, 0, -MAX, -1, 1), q
    yield "signal", (9, 0, 2, 3, 8, 8, 10, 11, 5), (10, 5, 7, 0, 3, 1, 2, 1)
    yield "signal", (8, 3, 7, 3, 6, 4, 5), (4, 4, 4)

    choices = ((), ((0, 0),), ((2, 0),), ((1, 3), (MAX, 4)))
    for a, b, c in product(choices, repeat=3):
        one = tuple((1, *edge) for edge in a) + tuple((2, *edge) for edge in b)
        two = tuple((2, *edge) for edge in c)
        yield "route", (one, two, ()), q
    jobs = ((0, 2, 0), (0, 4, 4), (0, 2, 3), (1, 2, 3),
            (2, 4, 1), (3, 5, 4), (5, 6, 3))
    for group in combinations_with_replacement(jobs, 3):
        yield "schedule", group[::-1], q
    for size in range(1, 6):
        for signal in product((-1, 0, 2), repeat=size):
            yield "signal", signal, q


def mixed(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for _ in range(24):
        n = 3 + pick(6)
        q = tuple(pick(11) for _ in range(1 + pick(12)))
        graph = tuple(tuple((j, pick(11), pick(5))
                            for j in range(i + 1, n)
                            if j == i + 1 or pick(5) == 0)
                      for i in range(n))
        yield "route", graph, q
        jobs = []
        for _ in range(n):
            s = pick(40)
            jobs.append((s, s + 1 + pick(7), pick(8)))
        yield "schedule", tuple(jobs), q
        yield "signal", tuple(pick(14) - 7 for _ in range(n)), q


def series(m):
    # All adjacent requested settings have different answers.
    q = tuple(range(1, m + 2))[::-1]
    graph = tuple(((i, i, 1), (i, m + 1, 2)) for i in range(1, m + 1)) + ((),)
    yield ("route", graph, q), tuple(m + x - 1 for x in q)
    # Replace the more expensive edge by a two-leg route.
    stages = []
    for i in range(1, m + 1):
        stages.append(((2 * i, i, 1), (2 * i - 1, m + 1, 1)))
        stages.append(((2 * i, m + 1, 1),))
    yield ("route", tuple(stages) + ((),), q), tuple(m + x - 1 for x in q)
    jobs = []
    signal = []
    for i in range(1, m + 1):
        base = 4 * m * i
        jobs.extend(((base, base + 1, 1), (base + 1 + i, base + 2 + i, 2)))
        signal.extend((base, base + i, base))
    yield ("schedule", tuple(reversed(jobs)), q), tuple(3 * m - x + 1 for x in q)
    t = tuple(range(m + 1))
    yield ("signal", tuple(signal), t), tuple(3 * m - 2 * x for x in t)

    # A single coupled group. The best compatible job disappears at each step.
    jobs = tuple((0, i, i) for i in range(1, m + 1)) + ((m, m + 1, m + 1),)
    yield ("schedule", jobs, t), tuple(2 * m + 1 - x for x in t)
    tied = tuple((i, i, 1) for i in range(1, m + 1))
    graph = (tied,) + (((m + 1, m, 1),),) * m + ((),)
    yield ("route", graph, q), tuple(None if x > m else 2 for x in q)


def main(original_path, rival_path):
    original = load_reviewed("original", original_path)
    rival = load_reviewed("rival", rival_path)
    methods = (original.direct, original.strong, original.optimized, rival.competitor, improved)
    saved = []
    failures = []

    def compare(label, payload, expected):
        for method in methods:
            try:
                result = method(payload)
                if (type(result) is not tuple or len(result) != len(expected)
                        or any(type(a) is not type(b) or a != b for a, b in zip(result, expected))):
                    raise AssertionError((result, expected))
                saved.append((result, expected))
            except Exception as exc:
                failures.append((label, method.__name__, repr(exc)))

    for seed in (1, 2):
        for name, payload in original.cases(seed).items():
            expected = original.direct(payload)
            compare((seed, name), payload, expected)
            print("visible", seed, name, "requests", len(expected),
                  "distinct answers", len(set(expected)))
        for index, payload in enumerate(mixed(seed)):
            compare(("mixed", seed, index, payload[0]), payload, tiny_oracle(payload))
        print("mixed batches", seed, index + 1)
    count = 0
    for count, payload in enumerate(small(), 1):
        compare(("small", count, payload[0]), payload, tiny_oracle(payload))
    print("exhaustive and boundary batches", count)
    for index, (payload, expected) in enumerate(series(32)):
        compare(("series", index, payload[0]), payload, expected)
        print("series", index, payload[0], "requests", len(expected),
              "distinct answers", len(set(expected)))
    for result, expected in saved:
        assert result == expected
    print("full replies checked", len(saved), "individual results", sum(len(a) for a, _ in saved))
    for failure in failures:
        print("FAIL", failure)
    if failures:
        raise AssertionError(len(failures))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and rival source files")
    main(*sys.argv[1:])
