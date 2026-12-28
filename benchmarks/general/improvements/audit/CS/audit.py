"""Independent filter checks, plus a bounded example of per-rule expiry."""

from collections import deque
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    """Materialize every violation, regardless of ordering or prediction."""
    op, rules, rows = payload
    answers = []
    for _, item in rows:
        if op == "message":
            failed = [s for s in rules if item.find(s) != -1]
        elif op == "point":
            x, y = item
            failed = [c for a, b, c in rules if c - a * x < b * y]
        elif op == "demand":
            failed = [i for i, (v, cap) in enumerate(zip(item, rules)) if v - cap > 0]
        else:
            raise ValueError(op)
        answers.append(not failed)
    return tuple(answers)


def rolling(payload):
    """Control experiment with two sightings per rule in a sliding row window."""
    op, rules, rows = payload
    if not rules:
        return (True,) * len(rows)
    if op == "message":
        def rejects(item, i):
            return rules[i] in item
    elif op == "point":
        def rejects(item, i):
            a, b, c = rules[i]
            return a * item[0] + b * item[1] > c
    elif op == "demand":
        def rejects(item, i):
            return item[i] > rules[i]
    else:
        raise ValueError(op)

    budget = len(rules).bit_length()
    recent = deque()
    last = {}
    front = {}
    answer = []
    for t, (_, item) in enumerate(rows):
        while recent and t - recent[0][0] > 2 * budget:
            when, rank = recent.popleft()
            if last[rank] == when:
                del last[rank]
                front.pop(rank, None)

        hit = None
        scan = iter(range(len(rules)))
        for candidate in front:
            i = next(scan)
            if rejects(item, i):
                hit = i
                break
            if rejects(item, candidate):
                hit = candidate
                break
        else:
            for i in scan:
                if rejects(item, i):
                    hit = i
                    break

        answer.append(hit is None)
        if hit is not None and hit + 1 >= budget:
            if hit in last:
                front.pop(hit, None)
                if len(front) == budget:
                    del front[next(iter(front))]
                front[hit] = None
            recent.append((t, hit))
            last[hit] = t
    return tuple(answer)


def make_stream(op, k, pattern):
    """Index k passes. Each other index violates its own rule exclusively."""
    if op == "point":
        rules = tuple((3 * i * i, -1, 2 * i**3 - 1) for i in range(k))
        items = tuple((j, j**3) for j in range(k + 1))
    elif op == "message":
        rules = tuple(f"<{i}>" for i in range(k))
        items = rules + ("note",)
    else:
        rules = (0,) * k
        items = tuple(tuple(int(i == j) for i in range(k)) for j in range(k + 1))
    return op, rules, tuple((source, items[j]) for source, j in pattern)


def cases():
    for op in ("point", "message", "demand"):
        for k in (0, 1, 2, 3, 4, 7, 8, 15, 16):
            yield f"{op}-empty-{k}", make_stream(op, k, ())
            pattern = tuple((i % 3, (3 * i + 2) % (k + 1)) for i in range(35))
            yield f"{op}-width-{k}", make_stream(op, k, pattern)
        for sequence in product((0, 2, 3, 4), repeat=5):
            # Include a quiet phase, two kinds of rejection and revisits.
            order = (4, 4, 2, 3) + sequence + sequence[::-1]
            pattern = tuple(((-1, 127, -1)[i % 3], j) for i, j in enumerate(order))
            yield f"{op}-switch-{sequence}", make_stream(op, 4, pattern)

    lattice = tuple((i % 3, xy) for i, xy in enumerate(product(range(-2, 3), repeat=2)))
    normals = tuple(product((-1, 0, 1), repeat=3))
    for number, pair in enumerate(product(normals, repeat=2)):
        yield f"lattice-{number}", ("point", pair, lattice)
    scale = 2**160 + 1
    rules = ((3, 4, 25 * scale), (0, 0, 0), (-3, -4, 25 * scale))
    points = tuple((i, (3 * scale + i, 4 * scale)) for i in (-1, 0, 1))
    yield "exact-disk", ("point", rules, points + tuple((i, (-x, -y)) for i, (x, y) in points))
    for rules in (("", "x"), ("a", "aa", "a", "aaa"), ("a\x00", "\x00b", "\x00")):
        yield "overlap", ("message", rules, tuple((i % 2, x) for i, x in enumerate(
            ("", "b", "ab", "aaaa", "a\x00b", "ba", "x") * 3)))
    big = 1 << 192
    yield "signed", ("demand", (-big, 0, big, 9),
                     tuple((i, (-big + i, -i, big - i, i)) for i in range(-3, 4)))


def cycle(k, mode):
    budget = k.bit_length()
    count = budget + int(mode == "local")
    failed = 0
    for i in range(36 * budget):
        if mode == "holes" and (i + 1) % (2 * budget) == 0:
            yield i, k
        else:
            j = k - count + failed % count
            yield (j if mode == "local" else i), j
            failed += 1


def heavy():
    # The first offset is negative, so the disk shortcut is disabled.
    weight = (1 << 8192) - 1
    planes = ((-1, 0, -1), (1, 0, 2), (0, weight, 3 * weight), (0, -1, 0))
    data = ((1, 4),) * 2 + ((1, -2),) * 2 + ((3, 3),) * 256
    return "point", planes, tuple(enumerate(data))


def exact(reply, expected):
    return (type(reply) is tuple and all(type(v) is bool for v in reply)
            and reply == expected)


def compare(label, job, methods):
    expected = reference(job)
    saved = []
    for method in methods:
        try:
            result = method(job)
            if not exact(result, expected):
                raise AssertionError((method.__name__, expected, result))
        except Exception as exc:
            raise AssertionError((label, method.__name__, job)) from exc
        saved.append((method.__name__, result))
    return expected, saved


def measure(job, method, expected):
    """Supplement ordinary integer tests with equivalent counted products."""
    op, planes, rows = job
    if op != "point" or planes[0][2] >= 0:
        raise AssertionError("Counts require an immediately disabled disk.")
    probes = [0] * len(planes)

    class Coefficient(int):
        def __new__(cls, value, position):
            obj = int.__new__(cls, value)
            obj.position = position
            return obj

        def __mul__(self, other):
            probes[self.position] += 1
            return int.__mul__(self, other)

    counted = tuple((a, Coefficient(b, i), c) for i, (a, b, c) in enumerate(planes))
    answer = method((op, counted, rows))
    if not exact(answer, expected):
        raise AssertionError(("instrumented result", method.__name__, answer, expected))
    return probes


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and improved modules in that order.")
    original = load("original", sys.argv[1])
    submission = load("submission", sys.argv[2])
    methods = original.direct, submission.improved, rolling
    saved = []
    jobs = rows = 0

    def check(label, job):
        nonlocal jobs, rows
        expected, replies = compare(label, job, methods)
        saved.append((label, expected, replies))
        jobs += 1
        rows += len(expected)
        return expected

    for label, job in cases():
        check(label, job)

    print("Point probes", *(method.__name__ for method in methods))
    for k in (7, 15, 31, 63):
        for mode in ("reject", "holes", "local"):
            pattern = tuple(cycle(k, mode))
            for op in ("demand", "message", "point"):
                job = make_stream(op, k, pattern)
                expected = check(f"{op}-{k}-{mode}", job)
                if expected != tuple(j == k for _, j in pattern):
                    raise AssertionError(("generator", op, k, mode))
                if op == "point":
                    counts = [sum(measure(job, method, expected)) for method in methods]
                    print(k, mode, *counts)

    job = heavy()
    expected = check("stale-heavy", job)
    samples = [measure(job, method, expected) for method in methods]
    print("Stale total", *(sum(sample) for sample in samples))
    print("Stale wide coefficient", *(sample[2] for sample in samples))
    for label, expected, replies in saved:
        for name, result in replies:
            if not exact(result, expected):
                raise AssertionError(("retained", label, name))
    print("PASS", jobs, "jobs", rows, "rows per implementation", jobs * len(methods), "saved tuples")


if __name__ == "__main__":
    main()
