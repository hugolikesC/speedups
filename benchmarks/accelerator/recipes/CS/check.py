"""Check the complete dispatch plan including conditional reads and unchanged counts."""

import example
from speedups.accelerator import Accelerator


def _check_shape(payload, want=None):
    minutes, frames = payload
    assert type(payload) is type(minutes) is type(frames) is tuple
    assert all(type(n) is int and n >= 0 for n in minutes)
    assert all(type(frame) is bytes for frame in frames)
    if want is None:
        assert 8 <= len(frames) <= 32
        assert 40 * 1024 <= sum(map(len, frames)) <= 300 * 1024
    original = repr(payload)
    assert len(original.encode()) < 250 * 1024
    reference = example.direct(payload)
    if want is not None:
        assert reference == want
    options = ({}, {"verify": True}, {"strategy": "direct"},
               {"strategy": "reuse", "capacity": 3, "verify": True})
    results = [reference]
    for settings in options:
        results.append(example.integrated(Accelerator(**settings), payload))
    for reply in results:
        assert type(reply) is tuple and len(reply) == len(frames)
        for row in reply:
            assert type(row) is tuple and len(row) == 3 * len(minutes)
            assert all(type(n) is int for n in row)
        assert reply == reference
        assert len(repr(reply).encode()) < 1024 * 1024
    assert repr(payload) == original
    return len(frames)


def _hand():
    # A hold disappears behind a full room schedule. After a cancellation
    # the first desk must see the smaller queue. The second has spare minutes
    # even when there is too little time to handle another hold.
    frames = (b"AABBCCCDEFFF", b"AAB.CCCDEFFF", b".AB.CCCDEFFF",
              b".ABBCCCD.EFF", b".ABBCCCDEEF.", b".ABBCCC.EEF.",
              b"ABB.CCC.EEF.", b"ABB.CCC.EEF.", b"............")
    expected = ((2, 0, 0, 1, 1, 2), (2, 0, 0, 1, 1, 2), (1, 1, 3, 1, 1, 2),
                (1, 2, 3, 1, 1, 2), (1, 2, 3, 1, 1, 1), (1, 2, 3, 0, 2, 1),
                (1, 2, 3, 0, 2, 1), (1, 2, 3, 0, 2, 1), (0, 0, 0, 0, 0, 0))
    for frame in frames:
        codes = b"ABCDEF"
        for i in range(len(frame) + 1):
            a = example._scan(frame[:i], codes)
            b = example._scan(frame[i:], codes)
            assert example._merge(a, b) == example._scan(frame, codes)
    return _check_shape(((30, 22), frames), expected)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    total = _hand()
    seen = []
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for payload in cases.values():
            assert payload[1] not in seen
            seen.append(payload[1])
            total += _check_shape(payload)
    print("Passed", total, "frames per path, direct and four accelerator settings")


if __name__ == "__main__":
    main()
