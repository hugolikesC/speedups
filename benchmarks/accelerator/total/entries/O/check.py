"""Correctness checks for a one-call, two-stage map."""

from collections import Counter
from sys import hash_info

from candidate import run


def checked(prepare, finish, items):
    intermediate = tuple(map(prepare, items))
    expected = tuple(map(finish, intermediate))
    raw_limit, mid_limit = Counter(items), Counter(intermediate)
    before, after = Counter(), Counter()

    def first(item):
        before[item] += 1
        assert before[item] <= raw_limit[item]
        return prepare(item)

    def second(key):
        after[key] += 1
        assert after[key] <= mid_limit[key]
        return finish(key)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    return before, after


def identity(value):
    return value


def display(key):
    return (None, False, (), 0, (key, False))[int(key) % 5]


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __getattribute__(self, name):
        raise AssertionError("unexpected metadata access")

    def __call__(self, x):
        return x % 3


def main():
    assert run(identity, identity, ()) == ()
    assert run(len, str, (b"oak",)) == ("3",)
    assert run(len, display, (b"paper", b"x", b"yz")) == (None, False, ())
    for n in (0, 1, 23, 24, 31, 32, 33, 63, 64, 65, 1023, 1024, 1025, 1057):
        checked(lambda x: str(x % 5), display, tuple(range(n)))

    checked(lambda s: s.encode("ascii"), bytes.upper, tuple(f"part {i}" for i in range(3107)))
    checked(len, display, tuple(f"P{i:04d}".encode("ascii") for i in range(3021)))
    before, after = checked(lambda x: str(x % 5), display, tuple(range(4096)))
    assert len(before) == 4096 and sum(after.values()) == 5

    # A shift from unique to recurring intermediates and back to unique.
    def phase(x):
        return str(-1 - x % 7) if 2048 <= x < 4096 else str(x)

    _, calls = checked(phase, display, tuple(range(5100)))
    assert calls["-1"] == 1
    mixed = tuple(range(1024)) + (11, 11, 20, 31) * 512 + tuple(range(2048, 3100))
    checked(lambda x: str(x % 13), display, mixed)
    checked(lambda x: str(x % 13), display, mixed[::-1])

    # Both ends can look uniform while the middle differs.
    checked(identity, display, (4,) * 450 + (45, 13, 73) + (4,) * 571)
    checked(lambda x: x if 100 <= x < 900 else 2, display, tuple(range(1024)))
    # An adverse block with all repeated work outside the sampled edges.
    adverse = tuple(range(32)) + (5000,) * 960 + tuple(range(32, 64))
    _, calls = checked(identity, display, adverse)
    assert calls[5000] == 960

    colliding = tuple(i * hash_info.modulus for i in range(-6, 7))
    checked(identity, lambda x: x // hash_info.modulus, colliding * 125)
    callback = Opaque()
    assert run(callback, callback, tuple(range(900))) == (0, 1, 2) * 300
    token = Opaque()
    assert all(x is token for x in run(callback, lambda _: token, (1, 2, 3) * 300))

    large = (b"single",) * 131072
    assert run(len, lambda _: False, large) == (False,) * len(large)
    assert run(len, lambda _: None, large) == (None,) * len(large)
    print("Values, types, call bounds, phase changes and boundary checks passed.")


if __name__ == "__main__":
    main()
