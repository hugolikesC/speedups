"""Check stable job identities, whole replies and strategy independence."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(data):
    if type(data) is tuple:
        for element in data:
            _plain(element)
    else:
        assert type(data) is int


def _validate(payload):
    _plain(payload)
    assert len(repr(payload).encode("ascii")) < 2 * 1024 * 1024
    (k, initial), frames = payload
    assert 1 <= k <= len(initial) and 8 <= len(frames) <= 32
    assert tuple(job[0] for job in initial) == tuple(range(len(initial)))
    for edits in (initial,) + frames:
        assert len({job[0] for job in edits}) == len(edits)
        for slot, revision, remaining, (width, height, passes) in edits:
            assert 0 <= slot < len(initial) and revision > 0 and remaining >= 0
            assert width > 0 and height > 0 and passes
            assert all(divisor > 0 and samples > 0 for divisor, samples in passes)


def _blocks(size, divisor):
    pixels = 1 + (size - 1) // divisor
    return 1 + (pixels - 1) // 64


def _reference(payload):
    (k, initial), frames = payload
    current = list(initial)
    result = []
    for edits in frames:
        for job in edits:
            current[job[0]] = job
        rows = []
        for slot, rev, left, (width, height, passes) in current:
            cost = sum(_blocks(width, d) * _blocks(height, d) * s
                       for d, s in passes)
            rows.append((slot, rev, left * cost))
        rows.sort(key=lambda row: (-row[2], row[0]))
        result.append(tuple(rows[:k]))
    return tuple(result)


def _check(payload, hand=None):
    _validate(payload)
    expected = _reference(payload)
    if hand is not None:
        assert expected == hand
    direct = example.direct(payload)
    _plain(direct)
    assert direct == expected and len(repr(direct).encode("ascii")) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"), Accelerator(strategy="reuse"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _plain(actual)
        assert actual == direct


def _hand():
    # Per-frame costs are 10, 5 and 18. Even a partial tile counts.
    p = (65, 64, ((1, 4), (2, 2)))
    q = (64, 64, ((1, 5),))
    r = (129, 65, ((1, 2), (2, 3)))
    initial = ((0, 1, 2, p), (1, 1, 2, p), (2, 4, 4, q), (3, 2, 1, r))
    frames = (
        (),
        ((1, 2, 2, p),),
        ((3, 2, 2, r), (0, 1, 1, p)),
        ((2, 5, 2, p), (1, 3, 2, p)),
        ((3, 3, 1, p), (1, 3, 1, p)),
        ((0, 2, 4, q), (2, 5, 0, p)),
        ((3, 4, 6, q), (1, 4, 6, q)),
        (),
    )
    expected = (
        ((0, 1, 20), (1, 1, 20)),
        ((0, 1, 20), (1, 2, 20)),
        ((3, 2, 36), (1, 2, 20)),
        ((3, 2, 36), (1, 3, 20)),
        ((2, 5, 20), (0, 1, 10)),
        ((0, 2, 20), (1, 3, 10)),
        ((1, 4, 30), (3, 4, 30)),
        ((1, 4, 30), (3, 4, 30)),
    )
    _check(((2, initial), frames), expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", name)
    _hand()
    previous = None
    for seed in (1, 2):
        data = example.inputs(seed)
        assert type(data) is dict and tuple(data) == ("local", "turnover")
        assert data == example.inputs(seed)
        assert data["local"] != data["turnover"]
        for kind, payload in data.items():
            if previous is not None:
                assert payload != previous[kind]
            (_, initial), frames = payload
            assert 500 <= len(initial) + sum(map(len, frames)) <= 5000
            _check(payload)
        assert data == example.inputs(seed)
        previous = data


if __name__ == "__main__":
    main()
