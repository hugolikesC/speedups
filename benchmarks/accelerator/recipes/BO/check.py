"""Hand-calculated queue changes and deterministic end-to-end comparisons."""

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for item in value:
            _plain(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, wanted in zip(actual, expected):
            _same(got, wanted)
    else:
        assert actual == expected


def _check(payload, expected=None):
    _plain(payload)
    before = repr(payload)
    assert len(before.encode()) < 2 * 1024**2
    baseline = example.direct(payload)
    assert type(baseline) is tuple and len(baseline) == len(payload[1])
    assert len(repr(baseline).encode()) < 1024**2
    _plain(baseline)
    if expected is not None:
        _same(baseline, expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _same(example.integrated(engine, payload), baseline)
    assert repr(payload) == before


def _hand():
    # A and B share X. A 60-second shot ranks below a 61-second shot.
    shots = (("A", "X", 57), ("B", "X", 50), ("C", "Y", 58))
    frames = (
        (("A", b"P"), ("X", b"V."), ("B", b"SS"), ("C", b"V"), ("Y", b"")),
        (("A", b"P"), ("X", b"VVVV"), ("B", b"SS"), ("C", b"V"), ("Y", b"")),
        (("A", b"P"), ("X", b"PPPP"), ("B", b"VVVVV"), ("C", b"."), ("Y", b"")),
        (("Y", b""), ("C", b"V" * 22), ("A", b"P"), ("B", b"VVVVV"), ("X", b"S")),
    )
    expected = (
        ((("A", 1), ("X", 3), ("B", 2), ("C", 3), ("Y", 0)), ("C", "A")),
        ((("A", 1), ("X", 12), ("B", 2), ("C", 3), ("Y", 0)), ("A", "B")),
        ((("A", 1), ("X", 1), ("B", 15), ("C", 0), ("Y", 0)), ("B", "A")),
        ((("Y", 0), ("C", 66), ("A", 1), ("B", 15), ("X", 1)), ("C", "B")),
    )
    _check((shots, frames), expected)
    data = b"PS..VPPPSS."
    for cut in range(len(data) + 1):
        assert example._merge(example._scan(data[:cut]), example._scan(data[cut:])) == (4, 3, 1)


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(ch.isalnum() or ch in " -" for ch in name)
    _hand()
    previous = []
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        repeat = example.inputs(seed)
        for kind, payload in streams.items():
            _same(payload, repeat[kind])
            assert payload not in previous
            previous.append(payload)
            shots, frames = payload
            assert 8 <= len(frames) <= 32
            layers = {name for fg, bg, _ in shots for name in (fg, bg)}
            assert all(len(frame) == len(layers) and {key for key, _ in frame} == layers
                       for frame in frames)
            assert sum(len(data) for frame in frames for _, data in frame) == 221_184
            assert len(repr(payload).encode()) < 250 * 1024
            _check(payload)


if __name__ == "__main__":
    main()
