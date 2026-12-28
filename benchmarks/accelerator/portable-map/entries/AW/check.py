"""Standalone correctness checks for the type gate and local map routes."""

import sys

from candidate import run


def forbidden(*args):
    raise AssertionError("input or class was compared or hashed")


class RejectMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=RejectMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Derived(int, metaclass=RejectMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def direct_only(items):
    called = []

    def visit(x):
        called.append(x)
        return type(x) is int

    result = run(visit, items)
    assert type(result) is tuple and len(result) == len(items)
    assert len(called) == len(items)
    assert all(a is b for a, b in zip(called, items))
    assert all(r is (type(x) is int) for r, x in zip(result, items))


def transform(x):
    if type(x) is int:
        if x == 0:
            return None
        if x == 1:
            return False
        return x - 2
    return x[::-1]


def supported(items):
    called = []

    def visit(x):
        called.append(x)
        return transform(x)

    result = run(visit, items)
    expected = tuple(transform(x) for x in items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(called)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(x in remaining for x in called)


def failure(items, bad, error):
    called = []

    def visit(x):
        called.append(x)
        if x == bad:
            raise error
        return x

    try:
        run(visit, items)
    except Exception as exc:
        if type(error) is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("callback failure went missing")
    assert called[-1] == bad and called.count(bad) == 1


def main():
    assert run(transform, (2, 1, 0, -1)) == (0, False, None, -3)
    assert run(lambda x: x + 3, (4, 7, 4)) == (7, 10, 7)
    supported(())
    for n in (1, 15, 16, 17, 511, 512, 513, 4095, 4096, 4097):
        supported(tuple(i % 7 for i in range(n)))
    supported((1,) * 9000)
    supported(("gallery", "", "frame") * 3701 + ("gallery",))
    supported((b"", b"a", b"tile", b"b") * 1024 + (b"end",))
    supported(tuple("room" + str((i * i + i // 9) % 67) for i in range(1200)))
    supported((9, 8, 7) * 600 + (8, 8, 7))
    unique = tuple(range(8200))
    repeated = (0, 1, 2, 0, 5) * 1800
    supported(unique + repeated)
    supported(repeated + unique)
    supported(tuple(range(4096)) * 3)
    modulus = sys.hash_info.modulus
    supported(tuple(modulus * ((i * i + i // 3) % 11) for i in range(800)))
    supported((-1, -2, 0, 1, 2, 1) * 31)

    for odd in (True, 1.0, "1", b"1", {"x": 1}, [], Derived(1), Hostile()):
        if type(odd) is str or type(odd) is bytes:
            supported((odd,) * 64)
        else:
            direct_only((odd,) * 64)
        direct_only((1,) * 8200 + (odd,) + (1,) * 30)
        direct_only((1,) * 80 + (odd,))
    direct_only((b"one", "one", b"one") * 3500)
    direct_only((Hostile(), 1, False, Derived(0), {}))
    direct_only((True, False) * 50)
    direct_only((0.0, -0.0) * 50)

    for seq, bad in (((1, 2, 3), 2), ((4,) * 99, 4), ((1, 3, 2) * 800, 2),
                     ((1, 1, 2, 3, 1) * 99, 2), (tuple(range(8200)), 7298)):
        for error in (StopIteration("end"), ValueError("invalid"), KeyError("gap")):
            failure(seq, bad, error)
    assert run(lambda x: x + 10, repeated) == tuple(x + 10 for x in repeated)
    assert run(lambda x: -x, repeated) == tuple(-x for x in repeated)
    print("Passed map semantics, mixed and hostile inputs, order, errors and isolation")


if __name__ == "__main__":
    main()
