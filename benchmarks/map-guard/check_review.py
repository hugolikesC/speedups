"""Independent checks for strict GuardedMap. Use --native to include the C path."""

import argparse
import gc
from itertools import chain, count
from operator import itemgetter
from random import Random
import weakref
from unittest.mock import patch

import guarded as g


class Opaque:
    def __hash__(self):
        raise AssertionError("hashed an unsupported object")

    def __eq__(self, other):
        raise AssertionError("compared an unsupported object")


class TextChild(Opaque, str):
    pass


def require(ok):
    if not ok:
        raise AssertionError("guard check failed")


def oversized(cls):
    # Same length and ends, different interior, or equal bit length and low bits.
    def text(x, y):
        return ("q" if y else "p") * 32768 + chr(1024 + x) + "z" * 32768

    def number(x, y):
        return (1 << (16384 + y)) + (x << 128)

    for make in (text, lambda x, y: text(x, y).encode(), number,
                 lambda x, y: -number(x, y)):
        a, b, c = make(0, 0), make(0, 1), make(1, 0)
        fresh = make(0, 0)
        require(a == fresh and a is not fresh and a != c)
        prefix = [a, fresh, b, make(0, 1), fresh]
        for rows, elapsed, plan, expected_calls in [
            (prefix, 1499, "bypass", 5),
            (prefix, 1500, "signature", 2),
            (prefix + [c, a], 1500, "fallback", 4),
            (prefix + [TextChild("bad"), b], 1500, "fallback", 4),
        ]:
            for keyed in (False, True):
                calls = []
                key = itemgetter(0) if keyed else None
                items = list(zip(rows, range(len(rows)))) if keyed else rows

                def fn(item):
                    value = key(item) if keyed else item
                    calls.append(value)
                    return None if isinstance(value, Opaque) else value

                mapper = cls(fn, key=key)
                want = list(map(fn, items))
                calls.clear()
                # Force each side of the decision without timing real work.
                with patch.object(g, "now", iter([0, elapsed]).__next__):
                    require(mapper(iter(items)) == want)
                require(len(calls) == expected_calls)
                require(mapper.last == g.Plan(plan, len(items), expected_calls, 0))


    # Existing tags still work when the table fills. A new tag starts direct execution.
    rows = [number(0, 0), *range(4095), number(0, 0), 4094, 4095, 4094]
    calls = []

    def identity(value):
        calls.append(value)
        return value

    mapper = cls(identity)
    with patch.object(g, "now", iter([0, 1500]).__next__):
        require(mapper(rows) == rows)
    require(len(calls) == 4098 and mapper.last == g.Plan("fallback", 4100, 4098, 0))


def boundaries(cls):
    for typ, inside, outside in [
        (int, (1 << 16384) - 1, 1 << 16384),
        (str, "a" * 65536, "a" * 65537),
        (bytes, bytes(65536), bytes(65537)),
        (tuple, (0,) * 8, (0,) * 9),
        (tuple, (1 << 64, None, True, 4.0), (1 << 64, Opaque())),
        (tuple, (-(1 << 16383),), (-(1 << 16384),)),
        (tuple, ("a" * 65536,), ("a" * 65537,)),
        (tuple, (b"a",), ((b"a",),)),
    ]:
        for batch in (tuple, list):
            require(cls._validate(batch([inside]), typ) is True)
            require(cls._validate(batch([inside, outside]), typ) is False)
    require(cls._validate(["a", TextChild("a")], str) is False)

    def fn(value):
        return type(value) is str and len(value) == 1

    for bad in (Opaque(), TextChild("a"), ("a", Opaque()), [], "b" * 65537):
        for index in (31, 32, 2079, 2080, 4127, 4128, 6144):
            rows = ["a"] * 6145
            rows[index] = bad
            mapper = cls(fn, rng=Random(843))
            ticks = chain([0, 30], count(3000030, 100))
            with patch.object(g, "now", ticks.__next__):
                require(mapper(rows) == list(map(fn, rows)))
            if index >= 2080:
                require(mapper.last.strategy == "fallback")


def ownership(cls):
    # Missing keys must release a partially filled result without running a job.
    def unexpected(key):
        raise AssertionError("unexpected job")

    memo = g.Memo()
    memo.fn = unexpected
    memo["known"] = Opaque()
    ref = weakref.ref(memo["known"])
    keys = ["known"] * 2047
    for _ in range(40):
        require(cls._known_text(memo, keys + ["absent"]) is None)
    out = cls._known_text(memo, tuple(keys))
    del memo
    require(len(out) == len(keys) and all(x is ref() for x in out))
    del out
    gc.collect()
    require(ref() is None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    classes = [g.GuardedMap]
    if parser.parse_args().native:
        from native_guard import build_type
        classes.append(build_type())
    for cls in classes:
        oversized(cls)
        boundaries(cls)
        ownership(cls)
        print(cls.__name__, "passed tag, eligibility, fallback and ownership checks")
