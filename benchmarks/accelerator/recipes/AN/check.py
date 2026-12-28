"""Exercise layout boundaries and compare complete replies in every mode."""

import example
from speedups.accelerator import Accelerator


def _check_answers(actual, expected):
    assert type(actual) is tuple and actual == expected
    for reply in actual:
        assert type(reply) is tuple and tuple(map(type, reply)) == (int, int, str)
    assert len(repr(actual).encode()) < 1024 * 1024


def _compare(frames, expected):
    _check_answers(example.direct(frames), expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _check_answers(example.integrated(engine, frames), expected)


def _hand_check():
    edge = b"08:00 01 Briar Meadow P1\n"  # 24 columns and a terminator
    wide = b"08:00 01 Briar Meadows P1\n"
    # Inserting 's' makes the unchanged platform digit open another line.
    frames = (b"", edge, wide, wide[:-1], wide, wide, wide + edge,
              wide * 60, wide * 60 + edge, wide * 60 + edge[:-1],
              edge[:-1], b"\n", b"")
    expected = (
        (0, 0, "clear"), (1, 1, "print"), (2, 1, "print"),
        (2, 1, "hold"), (2, 1, "print"), (2, 1, "print"),
        (3, 1, "print"), (120, 2, "print"), (121, 3, "revise"),
        (121, 3, "hold"), (1, 1, "hold"), (0, 0, "clear"),
        (0, 0, "clear"),
    )
    _compare(frames, expected)


def main():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70 and title.isascii()
    assert all(c.isalnum() or c in " -" for c in title)
    _hand_check()
    seen = set()
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for frames in cases.values():
            assert type(frames) is tuple and 8 <= len(frames) <= 32
            assert all(type(frame) is bytes for frame in frames)
            assert frames not in seen
            seen.add(frames)
            assert 40 * 1024 <= sum(map(len, frames)) <= 300 * 1024
            assert len(repr(frames).encode()) < 250 * 1024
            expected = example.direct(frames)
            assert len(expected) == len(frames)
            _compare(frames, expected)


if __name__ == "__main__":
    main()
