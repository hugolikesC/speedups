"""Compare complete printing schedules and check a room reassignment by hand."""

from speedups.accelerator import Accelerator

import example


def check_types(value):
    if type(value) is tuple:
        for child in value:
            check_types(child)
    else:
        assert value is None or type(value) is int


def validate(payload):
    check_types(payload)
    assert len(repr(payload).encode("ascii")) < 2 * 1024**2
    initial, frames = payload
    assert len(initial) == 336 and 8 <= len(frames) <= 32
    data = list(initial)
    for edits, requests in frames:
        assert len(dict(edits)) == len(edits)
        for index, value in edits:
            assert 0 <= index < len(initial)
            data[index] = value
        for i in range(0, 48, 2):
            assert 0 <= data[i + 1] <= data[i] <= 10**18
        for i in range(48, 336, 4):
            assert all(x >= 0 for x in data[i:i + 3])
            assert sum(data[i:i + 3]) <= 10**18
            assert data[i + 3] in (None, 0, 1)
        assert len(requests) >= 4 and all(0 <= x < 72 for x in requests)


def compare(payload, engines, saved, manual=None):
    validate(payload)
    before = repr(payload)
    expected = example.direct(payload)
    if manual is not None:
        assert expected == manual
    assert len(expected) == len(payload[1])
    assert len(repr(expected).encode("ascii")) < 1024**2
    for answer in expected:
        assert type(answer) is tuple and len(answer) == 4
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(n) is int for n in pair)
    for engine in engines:
        actual = example.integrated(engine, payload)
        check_types(actual)
        assert actual == expected
        saved.append((actual, expected))
    assert repr(payload) == before


def hand():
    # Branch zero has two ten-place rooms. Moving packet zero to room
    # one initially changes no count. Blocking four of its seats then matters.
    initial = ((10, 0) * 24 +
               (48, 16, 4, 0, 30, 30, 0, None, 70, 0, 2, None,
                115, 10, 0, 0, 1, 0, 0, None) +
               (0, 0, 0, None) * 67)
    route = (1, 0, 2, 3, 4, 5)
    frames = (
        ((), route),
        (((51, 1),), route),
        (((3, 4),), route),
        (((1, 10), (64, 140)), route),
        ((), route[::-1]),
        (((51, None), (48, 1), (3, 0)), route),
        ((), (5, 2, 1, 1, 0, 5)),
        (((64, 0), (60, 0), (61, 0), (56, 0), (58, 0)), (4, 5, 2, 3)),
    )
    first = ((3, 115), (2, 72), (1, 60), (0, 58))
    expected = (
        first, first,
        ((3, 115), (0, 62), (2, 72), (1, 60)),
        ((3, 125), (4, 140), (0, 62), (2, 72)),
        ((4, 140), (3, 125), (2, 72), (0, 62)),
        ((3, 125), (4, 140), (2, 72), (1, 60)),
        ((2, 72), (1, 60), (1, 60), (0, 21)),
        ((4, 0), (5, 0), (2, 0), (3, 0)),
    )
    return (initial, frames), expected


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(c.isalnum() or c in " -" for c in name)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    saved = []
    sample, answer = hand()
    compare(sample, engines, saved, answer)
    previous = None
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed) and jobs["local"] != jobs["turnover"]
        for mode, payload in jobs.items():
            if previous is not None:
                assert previous[mode] != payload
            count = sum(len(requests) for _, requests in payload[1])
            assert 500 <= count <= 5000
            compare(payload, engines, saved)
            print(seed, mode, "requests", count, "input bytes", len(repr(payload)),
                  "output bytes", len(repr(saved[-1][0])), "distinct frames",
                  len(set(saved[-1][0])))
        previous = jobs
    assert all(got == expected for got, expected in saved)
    print("PASS")


if __name__ == "__main__":
    main()
