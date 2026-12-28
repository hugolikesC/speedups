"""Small deterministic differential checks for batch reductions."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from improved import improved


def load(name, path):
    # The caller supplies the two previously reviewed source files.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    tag, initial, edits = payload
    rows = list(initial)

    def score():
        best = 0
        if tag == "jobs":
            remaining = 0
            for r, d in reversed(rows):
                remaining += d
                best = max(best, r + remaining)
        elif tag == "tank":
            low = 1 << 32
            for x in reversed(rows):
                best = max(best, x - low)
                low = min(low, x)
        elif tag == "text":
            width = 0
            for part in rows:
                for byte in part:
                    if byte == 10:
                        best = max(best, width)
                        width = 0
                    else:
                        width += 1
            best = max(best, width)
        else:
            raise ValueError(tag)
        return best

    out = [score()]
    for i, replacement in edits:
        rows[i] = replacement
        out.append(score())
    return tuple(out)


def edges():
    for tag in ("text", "tank", "jobs"):
        yield "empty", (tag, (), ())
    yield "zeros", ("jobs", ((0, 0),), ((0, (0, 0)), (0, (2**120, 0)), (0, (0, 2**119))))
    yield "all work", ("jobs", ((0, 1),) * 256, tuple((i, (0, 2)) for i in range(96)))
    yield "reset", ("jobs", ((3, 4),) * 70 + ((2**100, 0),) + ((0, 0),) * 15,
                    ((0, (1, 200)), (70, (2**101, 3)), (72, (2, 7)), (70, (2**100, 4))))
    yield "tight waits", ("jobs", tuple((i, 1) for i in range(58)),
                          ((0, (0, 0)), (1, (1, 2)), (2, (9, 0)), (57, (0, 8))))
    dense = tuple((2*i, 2) for i in range(104))
    changes = tuple((i, (1000 - i, 0)) for i in range(104))
    yield "all guards disputed", ("jobs", dense, changes + tuple(enumerate(dense)))
    yield "binary", ("text", (b'', b'\0\r', b'abc', b'\xff\n\n', b'abcd', b'\n'),
                     ((3, b''), (1, b'\n\n'), (0, b'xx'), (5, b''), (2, b'xyz\nQ\n')))
    yield "long line", ("text", (b'a' * 1024, b'', b'z' * 4096),
                        ((1, b'\n'), (1, b'\n'), (1, b''), (0, b'\n' * 2000)))
    for n in (64, 65):
        sites = tuple((2*i, b'\n' + b'*' * (i % 7) + b'\n') for i in range(n))
        trailing = ((1, b'longer'), (0, b''), (2*n, b'end'), (2*n-2, b'abc'))
        yield "future LF sites", ("text", (b'.',) * (2*n + 1), sites + trailing)
    top = (1 << 32) - 1
    yield "single reading", ("tank", (top,), ((0, 0), (0, top)))
    yield "extreme readings", ("tank", (0, top, top, 0, top),
                               ((3, 1), (1, 0), (2, 0), (4, 0), (0, top)))
    yield "bounded rises", ("tank", tuple(2*i for i in range(140)),
                            tuple((i, 2*i+1) for i in range(140)))
    levels = tuple(v for i in range(132) for v in (100 + 10*i, 98 + 10*i))
    yield "many peaks", ("tank", levels, tuple((2*i+1, 70 + i*10) for i in range(132)))
    yield "global peak changes", ("tank", tuple(range(190, 0, -1)),
                                   tuple((0, v) for v in (top, 0, 1000, 0, top, 1)))
    yield "one long section", ("tank", tuple(range(120, 0, -1)),
                               tuple((i, top - i) for i in range(0, 120, 4)))
    for tag, records in (
        ("jobs", tuple((i * 5, i % 11) for i in range(401))),
        ("tank", tuple((i * 109) % 97 for i in range(401))),
        ("text", (b'aa', b'', b'abc\n\n', b'\xff', b'x\n') * 80 + (b'Z',)),
    ):
        active = (0, 1, 73, 198, 199, 390, 400)
        writes = tuple((i, records[(i + 7) % 401]) for i in active)
        restores = tuple((i, records[i]) for i in reversed(active))
        yield "frozen runs", (tag, records, (writes + restores) * 4)


def generated(seed):
    rng = Random(seed)
    for n in (1, 2, 7, 8, 9, 17, 47, 48, 49, 63, 64, 65, 99, 137):
        for tag in ("jobs", "text", "tank"):
            def draw():
                if tag == "jobs":
                    return rng.randrange(4*n), rng.randrange(8)
                if tag == "text":
                    return bytes(rng.choice((10, 10, 13, 0, 99, 255)) for _ in range(rng.randrange(9)))
                return rng.choice((0, rng.randrange(300), rng.getrandbits(32)))

            initial = tuple(draw() for _ in range(n))
            changes = tuple((rng.randrange(n), draw()) for _ in range(25))
            yield f"extra {seed} {n}", (tag, initial, changes)


def main(original, challenger):
    study = load("original", original)
    rival = load("rival", challenger)
    methods = (study.direct, study.strong, study.optimized, rival.competitor, improved)
    tests = list(edges())
    for seed in (1, 2):
        tests.extend((f"visible {seed} {name}", job)
                     for name, job in study.cases(seed).items())
        tests.extend(generated(seed))
    saved = []
    work = {}
    for name, payload in tests:
        expected = oracle(payload)
        tag, initial, edits = payload
        counts = work.setdefault(tag, [0, 0])
        counts[0] += 1
        counts[1] += len(expected)
        for method in methods:
            context = (name, tag, method.__name__)
            try:
                actual = method(payload)
            except Exception:
                print("Exception in", context)
                raise
            if type(actual) is not tuple or len(actual) != len(expected):
                raise AssertionError((context, "wrong type or length", actual))
            for index, (x, y) in enumerate(zip(actual, expected)):
                if type(x) is not int or x != y:
                    raise AssertionError((context, index, x, y))
            saved.append((context, actual, expected))
    for context, actual, expected in saved:
        if actual != expected:
            raise AssertionError((context, "changed saved answer"))
    print("PASS", len(tests), "payloads per method,", len(saved), "saved tuples")
    for tag, (cases, replies) in work.items():
        print(tag, cases, "payloads,", replies, "scores per method")


if __name__ == "__main__":
    main(*sys.argv[1:])
