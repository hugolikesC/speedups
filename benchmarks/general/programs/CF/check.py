"""Ordered differential checks for the block and tree implementations."""

from itertools import accumulate
from random import Random

from trial import cases, direct, label, optimized, strong


def oracle(tag, values):
    if tag == "text":
        return max(map(len, b"".join(values).split(b"\n")))
    if tag == "jobs":
        # A job can only delay the final completion by its release plus
        # the service times from there to the end.
        end = tail = 0
        for release, duration in reversed(values):
            tail += duration
            end = max(end, release + tail)
        return end
    return max((hi - x for hi, x in zip(accumulate(values, max), values)), default=0)


def check(payload):
    tag, initial, edits = payload
    rows = list(initial)
    expected = [oracle(tag, rows)]
    for i, value in edits:
        rows[i] = value
        expected.append(oracle(tag, rows))
    expected = tuple(expected)
    saved = [fn(payload) for fn in (direct, strong, optimized)]
    for answer in saved:
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected
    return saved, expected


def small():
    for tag, sample in (
        ("text", (b"", b"a", b"\n", b"\nabc\n", b"xy", b"\n\n")),
        ("jobs", ((0, 0), (30, 5), (5, 100), (400, 0), (10, 1))),
        ("tank", (0, 1, 2**32 - 1, 30, 30, 9)),
    ):
        check((tag, (), ()))
        for n in (1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 65, 129):
            rows = tuple(sample[i % len(sample)] for i in range(n))
            edits = tuple((i, x) for i in (0, n - 1, n // 2, min(7, n - 1),
                                           min(8, n - 1)) for x in sample)
            check((tag, rows, edits + edits[::-1]))
    check(("text", (b"abc",) * 50, ((8, b"\n"), (15, b"\n"), (8, b"abc"))))
    check(("tank", (1, 9, 1), ()))
    check(("jobs", ((3, 1),), ((0, (3, 1)),) * 10))


def varied(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    for tag, value in (
        ("jobs", lambda: (draw(1000), draw(15))),
        ("tank", lambda: draw(2**32)),
        ("text", lambda: bytes((10, 32, 97)[draw(3)] for _ in range(draw(30)))),
    ):
        for _ in range(10):
            n = 1 + draw(180)
            rows = tuple(value() for _ in range(n))
            edits = tuple((draw(n), value()) for _ in range(36))
            check((tag, rows, edits))


def allowed(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(allowed(item, depth + 1) for item in x)
    return ((type(x) is str and x.isascii()) or type(x) in (bool, bytes) or
            x is None or (type(x) is int and x.bit_length() <= 256))


def main():
    assert type(label()) is tuple and len(label()) == len(set(label())) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in label())
    small()
    saved = []
    for seed in (1, 2):
        varied(seed)
        fixtures = cases(seed)
        assert tuple(fixtures) == ("first", "second", "third", "adverse")
        for payload in fixtures.values():
            assert allowed(payload) and len(repr(payload)) < 2**20
            results, want = check(payload)
            assert allowed(want) and len(repr(want)) < 2**20
            saved.append((results, want))
        assert fixtures == cases(seed)
    assert all(a != b for a, b in zip(cases(1).values(), cases(2).values()))
    for results, want in saved:
        assert all(answer == want for answer in results)
    print("ok")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
