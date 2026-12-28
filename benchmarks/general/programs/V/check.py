"""Checks for the three complete-history computations. No timing."""

from itertools import product
from random import Random

import trial


def _one(tag, state, value):
    if tag == "stock":
        return min(24, max(0, state + value - 128))
    if tag == "light":
        if 88 <= value <= 167:
            return state
        return int(value > 167)
    if value in (10, 13):
        return 0
    if value == 8:
        return max(0, state - 1)
    advance = 8 - state % 8 if value == 9 else 1
    return (state + advance) % 128


def _trace(tag, data):
    state = 12 if tag == "stock" else 0
    out = bytearray()
    for value in data:
        state = _one(tag, state, value)
        out.append(state)
    return bytes(out)


def _check(payload):
    tag, snapshots = payload
    assert type(tag) is str and tag.isascii()
    assert type(snapshots) is tuple and all(type(x) is bytes for x in snapshots)
    expected = tuple(_trace(tag, data) for data in snapshots)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized):
        answer = method(payload)
        assert type(answer) is tuple and all(type(x) is bytes for x in answer)
        assert answer == expected
        saved.append(answer)
        assert method((tag, (b"", b"\xff"))) == (b"", _trace(tag, b"\xff"))
    assert all(a == expected for a in saved)
    return expected


def _boundaries():
    yield from (b"", b"", b"\0", b"\0\0", b"\0", b"v", b"v\0", b"v", b"")
    for length in (1, 31, 32, 33, 63, 64, 65, 130):
        base = bytes([128]) * length
        yield base
        for pos in (0, 1, 30, 31, 32, 33, length - 1):
            if pos < length:
                modified = bytearray(base)
                modified[0] = 129
                modified[pos] = 255
                yield bytes(modified)
                yield base
    # After a one-byte change, the first matching state can straddle the cutoff.
    for gap in (30, 31, 32, 33):
        tail = bytes([128]) * gap + b"\xff" + bytes([128]) * 40
        yield b"\0" + tail
        yield b"\xff" + tail
    for values in product((0, 8, 9, 10, 128, 255), repeat=3):
        yield bytes(values)


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    for tag, states in (("stock", 25), ("columns", 128), ("light", 2)):
        _, scan, step = trial._program(tag)
        for state in range(states):
            for value in range(256):
                expected = _one(tag, state, value)
                assert step(state, value) == expected
                assert scan(bytes([value]), state) == bytes([expected])
        _check((tag, ()))
        _check((tag, tuple(_boundaries())))

    earlier = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for key, payload in cases.items():
            assert type(payload) is tuple and payload != earlier.get(key)
            expected = _check(payload)
            assert max(len(repr(payload)), len(repr(expected))) < 2**20
            if key == "adverse":
                assert all(all(x != y for x, y in zip(a, b))
                           for a, b in zip(expected, expected[1:]))
        earlier = cases
        rng = Random(seed)
        dense = tuple(rng.randbytes(257) for _ in range(18))
        for tag in ("stock", "columns", "light"):
            _check((tag, dense + dense[::-1]))
    print("All state transitions, snapshots and complete ordered answers passed.")


if __name__ == "__main__":
    main()
