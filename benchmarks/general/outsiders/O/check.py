"""Run with python3 -B check.py path/to/trial.py after reviewing that file."""

import importlib.util
from itertools import product
from pathlib import Path
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def track(a, b, c, region):
    # Evaluate each stereo pair separately before accepting any valid pair.
    ab, ac, bc = region & a & b, region & a & c, region & b & c
    return (ab & (ab >> 1)) | (ac & (ac >> 1)) | (bc & (bc >> 1))


def main(path):
    app = load("particle_tracks", Path(__file__).with_name("workloads.py"))
    trial = load("byte_columns", path)
    methods = (trial.direct, trial.strong, trial.optimized, app.special)
    labels = app.label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)

    def compare(payload, expected):
        for method in methods:
            answer = method(payload)
            assert type(answer) is tuple and len(answer) == len(payload), method.__name__
            for block, row in zip(payload, answer):
                assert type(row) is bytes and len(row) == len(block[2][0]), method.__name__
            assert answer == expected, (method.__name__, payload, answer, expected)

    for seed in (1, 2):
        cases = app.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == app.cases(seed)
        assert len(repr(cases).encode("ascii")) <= 1 << 20
        for payload in cases.values():
            assert type(payload) is tuple and payload
            for block in payload:
                assert type(block) is tuple and block[:2] == ("meeting", None)
                cols = block[2]
                assert type(cols) is tuple and len(cols) == 4 and cols[0]
                assert all(type(col) is bytes and len(col) == len(cols[0]) for col in cols)
            reference = tuple(bytes(track(*row) for row in zip(*columns))
                              for _, _, columns in payload)
            compare(payload, reference)

    # Every two-frame pattern for the four inputs, at every possible start.
    patterns = tuple(product(range(4), repeat=4))
    for bit in range(7):
        columns = tuple(bytes(x << bit for x in column) for column in zip(*patterns))
        expected = bytes(1 << bit if g == 3 and (a, b, c).count(3) >= 2 else 0
                         for a, b, c, g in patterns)
        compare((("meeting", None, columns),), (expected,))

    # Bit 7 and the next byte's bit 0 must never form a valid segment.
    for n in (0, 1, 2, 7, 31, 32, 33, 65, 129):
        masks = (b"\x80\x01\xff\xc0\x00" * 26)[:n]
        expected = (b"\x00\x00\x7f\x40\x00" * 26)[:n]
        compare((("meeting", None, (masks,) * 4),), (expected,))

    compare((), ())
    dark = ("meeting", None, (b"\xff" * 41,) * 3 + (b"\x55" * 41,))
    bank = ("switches", None, (b"\xff\x00", b"\x0f\x00"))
    image = (b"abc", b"XYZ", b"\x00\x80\xff")
    rates = ("rate", (10, 2, 10, (0, 48)), (b"\xff\x00", b"\xff\x00", b"\x01\x00"))
    mixed = (bank, ("stencil", 0, image), dark, ("stencil", 128, image),
             rates, ("stencil", 256, image), bank)
    compare(mixed, (b"\xf0\x00", b"XYZ", bytes(41), b"aYZ",
                    b"\xff\x0a", b"abc", b"\xf0\x00"))
    print("Passed both seeds, 1792 two-frame patterns, byte boundaries and mixed requests.")


if __name__ == "__main__":
    main(sys.argv[1])
