"""Small deterministic integration and boundary checks."""
import re

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        for item in value:
            _immutable(item)
    else:
        assert type(value) in (bytes, int, str, bool, type(None))


def _check(payload, expected=None):
    _immutable(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024**2
    replies = example.direct(payload)
    if expected is not None:
        assert replies == expected
    assert len(replies) == len(payload[1])
    assert len(repr(replies).encode()) < 1024**2

    def validate(result):
        assert type(result) is tuple and result == replies
        for reply, (_, view) in zip(result, payload[1]):
            assert type(reply) is tuple and len(reply) == len(view)
            assert all(type(value) is bytes for value in reply)
        assert repr(payload) == original

    validate(replies)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        validate(example.integrated(engine, payload))
    return replies


def _hand():
    a = (b"proof-0 1 5\napproved-0 1\nproof-1 2 3\napproved-1 1\n"
         b"job-0 0 10 2\njob-1 1 5 1\njob-2 hold\n")
    # Job 1 changes its selected proof while both answers remain WAIT.
    b = a + b"proof-0 10 7\njob-1 0 5 1\n"
    c = b + b"approved-1 2\n"
    d = c + b"approved-0 10\n"
    e = d + b"job-2 1 3 2"
    f = e + b"\njob-0 hold\n"
    frames = ((a, (2, 0, 1, 0)), (b, (1, 0)), (c, (1,)), (d, ()),
              (e, (2, 1, 0)), (f, (0, 1, 2)), (a, (0, 2)))
    start = b"RUN 0 v1 10x 2-sided 30 sheets"
    small = b"RUN 1 v2 3x 2-sided 6 sheets"
    single = b"RUN 0 v10 5x 1-sided 35 sheets"
    double = b"RUN 0 v10 10x 2-sided 40 sheets"
    expected = ((b"HELD", start, b"WAIT", start), (b"WAIT", b"WAIT"), (b"WAIT",),
                (), (small, single, double), (b"HELD", single, small), (start, b"HELD"))
    _check(((2, 3), frames), expected)


def _cuts():
    scan, merge = example._scan, example._merge
    data = b"approved-0 1\njob-2 hold\napproved-0 10\njob-2 0 3 2\napproved-0 11"
    whole = scan(data)
    for i in range(len(data) + 1):
        left = scan(data[:i])
        for j in range(i, len(data) + 1):
            mid, right = scan(data[i:j]), scan(data[j:])
            assert merge(merge(left, mid), right) == whole
            assert merge(left, merge(mid, right)) == whole


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    name = example.label()
    assert type(name) is str and re.fullmatch("[A-Za-z0-9 -]{1,70}", name)
    _hand()
    _cuts()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            assert payload not in seen
            seen.add(payload)
            _, frames = payload
            assert 8 <= len(frames) <= 32
            assert 40 * 1024 <= sum(len(data) for data, _ in frames) <= 300 * 1024
            assert len(set(_check(payload))) > 1


if __name__ == "__main__":
    main()
