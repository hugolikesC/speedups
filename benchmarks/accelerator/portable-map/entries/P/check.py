"""Check exact answers, callback order, fallback safety and exception behavior."""

from collections import Counter

import candidate


def same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))


def homogeneous(items, transform, expect_reuse=False):
    calls = []

    def observed(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    same(candidate.run(observed, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    assert not (Counter(calls) - Counter(items))
    if expect_reuse:
        assert len(calls) < len(items)


def forbidden(*args, **kwargs):
    raise AssertionError("fallback inspected a key")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden
    __len__ = __bool__ = __getattribute__ = forbidden


class SpecialInt(int, metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialText(str, metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __len__ = forbidden


def fallback(items):
    calls = []

    def record(x):
        calls.append(x)
        return 7

    same(candidate.run(record, items), (7,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def errors():
    for items, bad in (((1, 2, 3), 2), ((7,) * 73, 7),
                       (tuple(range(700)), 615), ((5, 6, 7) * 350, 7),
                       ((7, 8) * 256 + (7, 8, 7, 9) * 128, 9)):
        for error in (StopIteration("end"), KeyError("key"), ValueError("value")):
            calls = []

            def reject(x):
                calls.append(x)
                if x == bad:
                    raise error
                return None

            try:
                candidate.run(reject, items)
            except Exception as caught:
                if type(error) is StopIteration:
                    assert type(caught) is RuntimeError
                else:
                    assert caught is error
            else:
                raise AssertionError("callback error disappeared")
            assert calls[-1] == bad and calls.count(bad) == 1


def main():
    same(candidate.run(lambda x: x * 2, (3, 2, 3, -1)), (6, 4, 6, -2))
    same(candidate.run(forbidden, ()), ())
    pattern = (2, 1, 0, 3) * 230
    same(candidate.run(lambda x: (None, False, 0, b"x")[x], pattern),
         (0, False, None, b"x") * 230)
    same(candidate.run(lambda x: x + 2, pattern), (4, 3, 2, 5) * 230)

    fresh = tuple(range(4608))
    repeated = tuple((i * i + i // 7) % 29 for i in range(4608))
    homogeneous(fresh + repeated, lambda x: x % 19, True)
    homogeneous(repeated + fresh, lambda x: -x, True)
    homogeneous(tuple(i // 2 for i in range(10240)), lambda x: x + 5, True)
    homogeneous(fresh[:512] * 3 + fresh[:41], lambda x: x // 10, True)
    modulus = 2**61 - 1
    homogeneous(tuple((i % 13 - 6) * modulus for i in range(1543)), abs, True)
    homogeneous((1 << 333,) * 513, lambda x: x >> 79, True)

    text = tuple("panel-" + str(x) for x in fresh[:1024])
    long_text = tuple("é" * 330 + str(i // 5 % 31) for i in range(1536))
    labels = text + long_text + text[::-1]
    homogeneous(labels, lambda x: x.upper(), True)
    homogeneous(tuple(x.encode("utf-8") for x in labels[::-1]), len, True)
    for n in (1, 24, 63, 64, 65, 511, 512, 513, 1025):
        block = tuple(str(i % 7) for i in range(n))
        homogeneous(block, len)
        homogeneous(block[:-1] + ("last",), len)

    for tail in (False, 1.0, SpecialInt(1), Opaque(), {}, "1", b"1"):
        fallback((1,) * 1024 + (tail,))
    fallback(("q",) * 900 + (SpecialText("q"),))
    fallback((b"x",) * 900 + ("x",))
    fallback((True, False) * 84)
    fallback((0.0, -0.0, float("nan")) * 90)
    fallback((Opaque(),) * 100)
    fallback(({}, [], None) * 65)
    errors()
    print("All portable map checks passed.")


if __name__ == "__main__":
    main()
