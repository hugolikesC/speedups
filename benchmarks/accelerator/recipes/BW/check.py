"""Check the queue, cut boundaries and exact public output types."""

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for item in value:
            _plain(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _compare(payload, expected=None):
    _plain(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024**2
    direct = example.direct(payload)
    _plain(direct)
    assert type(direct) is tuple and len(direct) == len(payload[1])
    assert all(type(reply) is tuple for reply in direct)
    assert len(repr(direct).encode()) < 1024**2
    if expected is not None:
        assert direct == expected and repr(direct) == repr(expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        answer = example.integrated(engine, payload)
        _plain(answer)
        # Plain leaves have distinct representations even for True and 1.
        assert answer == direct and repr(answer) == repr(direct)
    assert repr(payload) == original


def _hand():
    # A switches from B to C with equal length, then only C grows.
    setup = ((3, (2, 4, 7)), (0, (1, 4, 8)), (0, (2, 2, 2)))
    frames = (b"AAABC", b"AAACB", b"AAACCB", b"AAACCBB",
              b"BBAAA", b"", b"AAABBBB", b"AAABC")
    short = (("A", "background", 3, 4),)
    extended = (("A", "background", 3, 5), ("A", "mist", 5, 5))
    expected = (
        short, short, extended, extended + (("B", "background", 2, 2),),
        (("A", "background", 3, 3), ("B", "background", 2, 2)),
        (),
        (("A", "background", 3, 6), ("B", "background", 2, 4),
         ("A", "mist", 5, 6)),
        short,
    )
    _compare((setup, frames), expected)
    for data in frames:
        for i in range(len(data) + 1):
            left = example._scan(data[:i])
            right = example._scan(data[i:])
            assert example._merge(left, right) == example._scan(data)


def main():
    _hand()
    label = example.label()
    assert 1 <= len(label) <= 70 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    prior = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert repr(streams) == repr(example.inputs(seed))
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            setup, frames = payload
            assert prior is None or frames != prior[name][1]
            assert 8 <= len(frames) <= 32
            assert 40 * 1024 <= sum(map(len, frames)) <= 300 * 1024
            for snapshot in frames:
                assert type(snapshot) is bytes
                shots = [s for s, _ in example._scan(snapshot)]
                assert len(shots) == len(set(shots))
                assert all(0 <= s < len(setup) for s in shots)
            _compare(payload)
        prior = streams


if __name__ == "__main__":
    main()
