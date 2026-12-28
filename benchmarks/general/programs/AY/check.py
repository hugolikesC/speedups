"""Independent formulas, batch boundaries and retained-answer checks."""

from itertools import product

import trial


def valid(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for child in value:
            valid(child, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert value is None or type(value) in (bytes, bool)


def reference(payload):
    tag, sources, requests = payload
    answers = []
    for i, n in requests:
        src = sources[i]
        if tag == "columns":
            assert 0 <= n <= len(src)
            result = tuple(len(src[:j].expandtabs(8)) for j in range(1, n + 1))
        elif tag == "inventory":
            level, limit, week = src
            assert 0 <= level <= limit and len(week) == 7 and n >= 0
            values = []
            for delta in (week * ((n + 6) // 7))[:n]:
                level = min(limit, max(0, level + delta))
                values.append(level)
            result = tuple(values)
        else:
            assert tag == "line"
            a, b, width = src
            assert width > 0 and 0 <= n <= width + 1
            result = tuple((2 * ((width - x) * a + x * b) + width) // (2 * width)
                           for x in range(n))
        answers.append(result)
    return tuple(answers)


def verify(payload):
    valid(payload)
    before = repr(payload)
    assert len(before) < 2**20
    expected = reference(payload)
    answers = []
    for method in (trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        valid(result)
        assert result == expected and all(type(x) is int for row in result for x in row)
        assert len(repr(result)) < 2**20
        answers.append(result)
    assert repr(payload) == before
    return answers, expected


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first = trial.cases(1)
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for key, job in jobs.items():
            if seed == 2:
                assert first[key] != job
            saved.append(verify(job))

    # Empty, duplicate, interleaved and decreasing requests, plus unused sources.
    for tag, sources in (
        ("columns", (b"a\tb", b"\t\tZ", b"")),
        ("inventory", ((1, 4, (-5, 7, -1, 0, 6, -7, 8)), (0, 0, (1,) * 7))),
        ("line", ((1, -2, 2), (-3, 4, 2), (0, 0, 1))),
    ):
        verify((tag, (), ()))
        choices = tuple(product(range(2), range(4)))
        for queries in product(choices, repeat=3):
            verify((tag, sources, queries))
    verify(("inventory", ((0, 7, (8, -2, -4, 1, 1, 0, -6)),),
            ((0, 7), (0, 65), (0, 1), (0, 64), (0, 0))))
    verify(("line", ((2**120, -(2**120), 4),), ((0, 5), (0, 0), (0, 2))))
    assert trial.cases(1) == first
    assert all(answer == expected for answers, expected in saved for answer in answers)
    print("OK")


if __name__ == "__main__":
    main()
