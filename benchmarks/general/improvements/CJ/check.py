"""Compare complete ordered replies from two reviewed modules and improved."""

import importlib.util
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def edges():
    for tag, data in (("text", "."), ("route", ((0, 0, 0),)), ("roster", (0,))):
        yield tag, data, ()

    for n in range(1, 5):
        order = (*range(n), *reversed(range(n)))
        for chars in product("().", repeat=n):
            edits = tuple((i, c) for i in order for c in "()).")
            yield "text", "".join(chars), edits
        for turns in product(range(4), repeat=n):
            data = tuple((a, 2 * i - 1, 5 - i) for i, a in enumerate(turns))
            edits = tuple((i, (a, 1 - i, i - 3)) for i in order for a in range(4))
            yield "route", data, edits

    large = (1 << 137) + 37
    yield "route", ((3, -large, large), (2, 1, -large), (0, 4, 1)), (
        (2, (0, 4, 1)), (0, (1, large, 1)), (0, (1, large, 1)), (2, (0, 0, 0)),
        (1, (3, -large, -large)), (0, (3, -large, large)))
    yield "text", "()" * 90, tuple((72, c) for c in "(.)).." * 20)
    yield "text", "(" * 255, tuple((i, ")") for i in range(255))
    yield "text", ")" * 256, tuple((i, "(") for i in range(255, -1, -1))
    yield "route", ((0, 1, 0),) * 65, tuple((i, (i % 4, 0, 1)) for i in range(65))

    full = (1 << 168) - 1
    for bits in product((0, 1, 1 << 167, full), repeat=3):
        yield "roster", bits, ((1, bits[1]), (1, 0), (2, full), (0, 1), (1, full),
                                (2, 0), (2, 0), (1, bits[1]), (0, bits[0]))


def adverse():
    # Repeated endpoint jumps force rebuilding. Then visit every physical leaf.
    for n in (5, 7, 8, 9, 13, 15, 16, 17, 31, 32, 33, 61, 65):
        jump = (0, n - 1) * 10
        positions = jump + tuple(range(n)) + tuple(reversed(range(n)))
        text = tuple((i, "()"[(j // 2) % 2]) for j, i in enumerate(positions))
        legs = tuple((j % 4, j - 3, j + 1) for j in range(n))
        route = tuple((i, (j % 4, -j, j + n)) for j, i in enumerate(positions))
        yield "text", "." * n, text
        yield "route", legs, route

    # Simultaneous increments and decrements across powers of two.
    full = (1 << 168) - 1
    odd = full // 3
    even = full ^ odd
    for bound in (2, 16):
        data = (odd,) + (full,) * (bound - 1) + (0,) * (65 - bound)
        yield "roster", data, ((0, odd),) + ((0, even), (0, odd)) * 32
    for bound in (1, 2, 4, 8, 16, 32, 64, 128):
        for n in (bound, bound + 1):
            data = (odd,) + (full,) * (bound - 1) + (0,) * (n - bound)
            flips = ((0, even), (0, odd)) * 9
            clear = tuple((i, 0) for i in range(n))
            refill = tuple((i, full) for i in range(n - 1, -1, -1))
            yield "roster", data, flips + clear + refill + clear

    # Different bit positions enter or leave the upper planes independently.
    masks = tuple((1 << (i + 1)) - 1 for i in range(168))
    edits = tuple((i, full ^ masks[i]) for i in range(167, -1, -1))
    yield "roster", masks, edits + tuple(enumerate(masks))


def main(original_path, competitor_path):
    original = load("original", original_path)
    rival = load("rival", competitor_path)
    methods = (("strong", original.strong), ("optimized", original.optimized),
               ("competitor", rival.competitor), ("improved", improved))
    saved = []
    failures = []
    cases = (("seed 1", original.cases(1).values()), ("seed 2", original.cases(2).values()),
             ("small and boundary", edges()), ("adverse", adverse()))
    for label, jobs in cases:
        count = replies = 0
        for job in jobs:
            count += 1
            tag, data, edits = job
            before = tuple(data) if tag != "text" else data
            expected = original.direct(job)
            replies += len(edits)
            for name, method in methods:
                context = label, count, tag, name
                try:
                    actual = method(job)
                except Exception as exc:
                    failures.append((context, type(exc).__name__, str(exc)))
                    continue
                if not exact(actual, expected):
                    if type(actual) is tuple and len(actual) == len(expected):
                        j = next(j for j, a in enumerate(actual) if not exact(a, expected[j]))
                        failures.append((context, j, edits[j], expected[j], actual[j]))
                    else:
                        failures.append((context, "answer tuple shape", type(actual)))
                else:
                    saved.append((context, expected, actual))
            if not exact(data, before):
                failures.append((label, count, "changed input"))
        print(label, count, "jobs", replies, "answers per method")
    for context, expected, actual in saved:
        if not exact(actual, expected):
            failures.append((context, "retained answer changed"))
    if failures:
        for failure in failures:
            print("FAIL", failure)
        raise SystemExit(1)
    print("PASS", len(saved), "complete replies compared with direct and rechecked")


if __name__ == "__main__":
    main(*sys.argv[1:])
