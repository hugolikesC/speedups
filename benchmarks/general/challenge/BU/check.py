"""Usage: python3 -B check.py path/to/trial.py"""

from runpy import run_path
from sys import argv

from competitor import competitor


def oracle(payload):
    kind, sources, queries = payload
    answers = []
    for k, a, b in queries:
        section = sources[k][a:b]
        if kind == "energy":
            answers.append(sum(x ** 2 for x in section))
        elif kind == "sales":
            answers.append(sum(q * p - c for q, p, c in section))
        else:
            answers.append(sum(x == 10 for x in section))
    return tuple(answers)


def verify(payload, target):
    expected = oracle(payload)
    for name in ("direct", "strong", "optimized"):
        reply = target[name](payload)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected, name
    result = competitor(payload)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected, payload[0]
    return result, expected


def custom_cases():
    for kind, data in (("energy", (0, -5, 1, -2, 3, 2 ** 60) * 16),
                       ("sales", ((0, 100, 99), (3, 41, 0), (1, 1, 55)) * 32),
                       ("breaks", b"\nxy\nzz" * 16)):
        yield kind, (), ()
        yield kind, (data[:0],), ((0, 0, 0),) * 24
        sources = (data,) + (data[::-1],) * 31 + (data[1:] + data[:1],)
        spans = ((1, 65), (2, 66), (0, 64), (0, 64), (3, 30), (3, 62),
                 (3, 4), (3, 96), (96, 96), (60, 96), (39, 60), (0, 96))
        yield kind, sources, tuple((k, a, b) for a, b in spans for k in (0, 32, 0))
        # Scatter first, then overlap. Also force the converse selection.
        scatter = ((0, 0, 8), (0, 72, 88), (0, 18, 53), (0, 86, 96)) * 6
        local = tuple((0, a, a + 32) for a in range(32))
        yield kind, sources, scatter + local
        yield kind, sources, local + scatter
        yield kind, (data,), tuple((0, a, b) for a in range(9) for b in range(a, 10))


def main(path):
    target = run_path(path)
    saved = []
    for seed in (1, 2):
        jobs = target["cases"](seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            saved.append(verify(payload, target))
    for payload in custom_cases():
        saved.append(verify(payload, target))
    assert all(a == b for a, b in saved)
    print("All", len(saved), "full-output comparisons passed")


if __name__ == "__main__":
    main(argv[1])
