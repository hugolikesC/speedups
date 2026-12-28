"""Independent whole-prefix checks. Run with python3 -B check.py."""

from itertools import product
from random import Random

import trial


def valid(value, depth=0):
    t = type(value)
    if t is tuple:
        return depth < 12 and all(valid(v, depth + 1) for v in value)
    if t is int:
        return value.bit_length() <= 256
    return value is None or t in (bool, bytes) or (t is str and value.isascii())


def oracle(payload):
    kind, rows, reads = payload
    answers = []
    for cut, wanted in reads:
        if kind == "tile":
            state = bytes(64)
        elif kind == "garage":
            state = (50, 0, 0)
        else:
            state = ()
        for i in range(cut):
            k, reset, arg = rows[i]
            if k != wanted:
                continue
            if reset:
                state = arg
            elif kind == "tile":
                pos, ink = arg
                pixels = bytearray(state)
                pixels[pos:pos + len(ink)] = ink
                state = bytes(pixels)
            elif kind == "garage":
                capacity, used, refused = state
                new = max(0, used + arg)
                state = capacity, min(capacity, new), refused + max(0, new - capacity)
            else:
                state = tuple(dict.fromkeys((arg,) + state))[:6]
        answers.append(state)
    return tuple(answers)


def verify(payload):
    want = oracle(payload)
    for method in (trial.direct, trial.strong, trial.optimized):
        got = method(payload)
        assert valid(got) and got == want and repr(got) == repr(want)
    return want


def examples():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = None
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert valid(payload) and len(repr(payload)) < 1 << 20
            expected = verify(payload)
            assert len(repr(expected)) < 1 << 20
            if previous is not None:
                assert previous[name] != payload and oracle(previous[name]) != expected
            for method in (trial.optimized, trial.strong, trial.direct):
                saved.append((method(payload), repr(expected)))
        previous = cases
    for answer, original in saved:
        assert repr(answer) == original


def boundaries():
    verify(("menu", (), ()))
    verify(("garage", (), ((0, -1), (0, -2), (0, -1))))
    # Every ordering of two resets and two relative edits over five positions.
    kinds = ((-1, True, (8, 0, 0)), (-2, True, (10, 9, 0)),
             (-1, False, 9), (-2, False, -6))
    reads = tuple((i, k) for i in range(5, -1, -1) for k in (-1, -2))
    for rows in product(kinds, repeat=5):
        verify(("garage", rows, reads + ((3, -1), (5, 42))))
    # Force a bounded gap to spill, and a shared stack to overflow after
    # another slot has already completed. Exercise immediate reuse and ties.
    rows = tuple((0, False, i % 11) for i in range(250)) + ((1, True, (2,)),)
    for cut in (0, 1, 63, 64, 65, 66, 67, 68, 69, 70, 250):
        verify(("menu", rows, ((cut, 0),)))
        verify(("menu", rows, ((cut, 0), (cut, 0), (0, 0))))
        verify(("menu", rows, ((251, 1), (cut, 0), (0, 1), (cut, 0))))
    verify(("tile", ((2, False, (63, b"\xff")), (2, True, b"a" * 64),
                     (2, False, (0, b"\x00\x01"))),
            ((3, 2), (2, 2), (1, 2), (0, 0), (2, 2))))


def generated():
    for seed in (1, 2):
        rng = Random(seed)
        def draw(n):
            return int(rng.random() * n)
        for count in (0, 1, 8, 63, 72, 128, 321):
            for kind in ("garage", "menu", "tile"):
                rows = []
                for _ in range(count):
                    key = draw(6)
                    replace = draw(10) == 0
                    if kind == "garage":
                        arg = (15, draw(16), 0) if replace else draw(51) - 25
                    elif kind == "menu":
                        arg = (draw(9),) if replace else draw(10)
                    else:
                        arg = bytes([draw(256)]) * 64 if replace else (draw(64), bytes([draw(256)]))
                    rows.append((key, replace, arg))
                q = tuple((draw(count + 1), draw(8)) for _ in range(39))
                verify((kind, tuple(rows), q + q[::3]))


if __name__ == "__main__":
    examples()
    boundaries()
    generated()
    print("All four jobs, 1024 exhaustive logs and additional differential checks passed.")
