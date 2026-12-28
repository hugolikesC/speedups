"""Deterministic examples for the bounded window map."""

import sys

from candidate import run


def render(key):
    if key == 0:
        return None
    if key == 1:
        return False
    return key - 2


def same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for a, b in zip(got, expected):
        assert type(a) is type(b) and a == b


def homogeneous(items, convert, reuse=False):
    calls = []

    def traced(key):
        calls.append(key)
        return convert(key)

    expected = tuple(map(convert, items))
    same(run(traced, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    assert all(key in positions for key in calls)
    if reuse:
        assert len(calls) < len(items)


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Integer(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Callable:
    __getattribute__ = __bool__ = forbidden

    def __call__(self, x):
        return render(x)


def fallback(items):
    seen = []

    def observe(key):
        seen.append(key)
        return type(key) is int

    same(run(observe, items), tuple(type(x) is int for x in items))
    assert len(seen) == len(items)
    assert all(x is y for x, y in zip(seen, items))


def fresh_calls(items):
    calls = []

    def convert(x):
        calls.append(x)
        return render(x)

    expected = tuple(map(render, items))
    same(run(convert, items), expected)
    calls.clear()
    same(run(convert, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def errors(items):
    for failure in (ValueError("bad key"), StopIteration("bad key")):
        seen = []

        def transform(key):
            seen.append(key)
            if key == -999:
                raise failure
            return key

        try:
            run(transform, items)
        except RuntimeError:
            assert type(failure) is StopIteration
        except ValueError as caught:
            assert caught is failure
        else:
            raise AssertionError("callback exception was lost")
        assert seen[-1] == -999


def main():
    same(run(render, ()), ())
    same(run(render, (0, 1, 2, -4, 1)), (None, False, 0, -6, False))
    cold = tuple((i << 22) + 41 for i in range(4608))
    hot = tuple((i // 3 + 5 * (i // 37)) % 23 for i in range(4096))
    for traffic in (cold + hot, hot + cold, cold + hot + cold, cold + hot[:180]):
        homogeneous(traffic, render, True)
    for n in (1, 63, 64, 65, 511, 512, 513, 1025, 9001):
        homogeneous(tuple(i % 37 for i in range(n)), render)
    homogeneous((7,) * 9000, render, True)
    homogeneous(tuple(range(512)) * 4, render, True)
    homogeneous(tuple("marker" + str(x) for x in hot), str.upper, True)
    homogeneous(tuple(bytes((x, 0, 120)) for x in hot), bytes.hex, True)
    modulus = sys.hash_info.modulus
    homogeneous(tuple((x - 11) * modulus for x in hot), render, True)
    homogeneous((-1, -2, 1 << 200, -(1 << 210)) * 50, render, True)
    groups = tuple(300 * i + j // 2 for i in range(18) for j in range(512))
    homogeneous(groups + groups[:512], render, True)
    fresh_calls(hot)
    same(run(Callable(), hot), tuple(map(render, hot)))
    same(run(lambda x: -x, hot), tuple(-x for x in hot))

    for key in (True, False, 1.0, {}, [], Integer(1), Opaque()):
        fallback((key,) * 100)
        fallback(hot + (key,))
    fallback((1, True, 1.0, b"x", "x", {}, Opaque()) * 100)
    fallback((b"cue",) * 9000 + ("cue",))

    for items in ((1, -999, 3), (1, -999, 2) * 500,
                  hot[:125] + (-999,) + hot, hot + (-999, 7),
                  (True,) + hot + (-999, 8)):
        errors(items)


if __name__ == "__main__":
    main()
