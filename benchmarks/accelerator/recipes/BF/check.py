"""Deterministic end-to-end checks for label selection."""

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        return all(_immutable(v) for v in value)
    return value is None or type(value) in (int, bytes, str, bool)


def _reply(payload, answer):
    _, frames = payload
    assert type(answer) is tuple and len(answer) == len(frames)
    assert len(repr(answer).encode()) < 1024 * 1024
    for row, (_, requests) in zip(answer, frames):
        assert type(row) is tuple and len(row) == len(requests)
        for result in row:
            assert type(result) is tuple and len(result) == 3
            assert tuple(map(type, result)) == (str, int, int)


def _compare(payload, expected=None):
    snapshot = repr(payload)
    reference = example.direct(payload)
    _reply(payload, reference)
    if expected is not None:
        assert reference == expected
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator()):
        answer = example.integrated(engine, payload)
        _reply(payload, answer)
        assert answer == reference
    assert repr(payload) == snapshot


def _hand():
    setup = (("essay", b"Bluebird\tin\nflight"), ("card", b"Bird"))
    a = ("essay", "card", 60, 3)
    b = ("essay", "card", 120, 6)
    c = ("essay", "card", 60, 1)
    requests = (a, b, c)
    frames = (
        ((), requests),
        ((("essay", 4, 4, b" "),), requests),
        ((("card", 0, 4, b"Blue bird"),), requests),
        ((("essay", 4, 5, b"-"),), requests),
        ((("essay", 4, 5, b""),), requests),
        ((("essay", 4, 4, b"\r"), ("essay", 5, 5, b"\v\f")), requests),
        ((("essay", 4, 7, b""), ("card", 4, 5, b"")), requests),
        ((), (c, a, b, c)),
    )
    first = (("essay", 3, 0), ("essay", 2, 4), ("card", 1, 0))
    split = (("card", 1, 2), ("essay", 2, 4), ("card", 1, 0))
    overflow = (("card", 2, 1), ("essay", 2, 4), ("card", 2, -1))
    joined = (("essay", 3, 0), ("essay", 2, 4), ("card", 2, -1))
    _compare((setup, frames), (first, split, overflow, joined, joined, overflow,
                               first, (first[2],) + first))


def _generated():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70 and title.isascii()
    assert all(c.isalnum() or c in " -" for c in title)
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            assert _immutable(payload) and payload not in seen
            seen.add(payload)
            assert len(repr(payload).encode()) < 250 * 1024
            setup, frames = payload
            assert 8 <= len(frames) <= 32
            size = sum(len(text) for _, text in setup)
            size += sum(len(edit[3]) for edits, _ in frames for edit in edits)
            assert 40 * 1024 <= size <= 300 * 1024
            assert 500 <= sum(len(row) for _, row in frames) <= 5000
            _compare(payload)


if __name__ == "__main__":
    _hand()
    _generated()
