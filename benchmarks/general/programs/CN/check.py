"""Offline checks for the preview benchmark."""

from itertools import product

import trial


def shape(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for x in value:
            shape(x, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert value is None or type(value) in (bool, bytes)


def compare(job):
    before = repr(job)
    shape(job)
    assert len(before) < 2**20
    expected = trial.direct(job)
    shape(expected)
    assert len(repr(expected)) < 2**20
    assert len(expected[0]) == len(job[3])
    state = list(job[2])
    for k, value in job[3]:
        state[k] = value
    assert tuple(state) == expected[1]
    for method in (trial.optimized, trial.strong):
        got = method(job)
        shape(got)
        assert got == expected
    assert repr(job) == before
    return expected


def tiny():
    words = (4, 4, 4, 4)
    page = (0, 10, 12, 16, 0, 2, 3)
    edits = ((5, 3), (4, 1), (1, 14), (4, 0), (1, 10))
    assert compare(("lines", words, page, edits))[0] == (
        (2, 4), (2, 3, 4), (3, 4), (3, 4), (2, 4))
    jobs = ((0, 4), (0, 4), (1, 5), (4, 2))
    crew = (0, 2, 3, 4, 0, 1, 3, 5)
    assert compare(("servers", jobs, crew, ((4, 0), (4, 1))))[0] == (
        ((0, 4), (1, 4), (0, 9), (1, 6)),
        ((0, 4), (1, 4), (2, 6), (0, 6)))
    gray = (0, 1, 3, 7, 0, 10, 0, 4)
    assert compare(("gray", bytes((0, 127, 128, 255)), gray, ((4, 0), (4, 1))))[0] == (
        bytes((0, 0, 255, 255)), bytes((0, 255, 255, 255)))

    # Hidden preset edits, switches, idempotent writes and branch reversals.
    choices = ((0, 1), (0, 0), (2, 13), (4, 1), (5, 1))
    for stream in product(choices, repeat=4):
        compare(("lines", words, page, stream + stream[::-1]))
    for kind, data, state, field, base in (
        ("lines", words, page, 1, 10),
        ("servers", jobs, crew, 1, 1),
        ("gray", bytes(range(32)), gray, 1, 1),
    ):
        fresh = tuple((field, base + i) for i in range(20))
        for n in (0, 1, 11, 12, 13, 20):
            compare((kind, data, state, fresh[:n]))
        compare((kind, data, state, fresh[:12] + fresh[:2] * 10))


def main():
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    a, b = trial.cases(1), trial.cases(2)
    assert list(a) == list(b) == ["first", "second", "third", "adverse"]
    assert a == trial.cases(1) and b == trial.cases(2)
    saved = []
    for key in a:
        assert a[key] != b[key]
        for job in (a[key], b[key]):
            saved.append((trial.optimized(job), compare(job)))
    tiny()
    for job in reversed(tuple(b.values())):
        compare(job)
    assert all(got == want for got, want in saved)
    print("Preview checks passed.")


if __name__ == "__main__":
    main()
