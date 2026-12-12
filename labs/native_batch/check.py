#!/usr/bin/env python3
"""Explicit build and differential, exception, lifetime and re-entry tests."""
import argparse
import gc
import json
import platform
from random import Random
import sys
from threading import Thread
from weakref import ref

from build import build


def require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def raises(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError(f"missing {kind.__name__}")


def identity(x):
    return x


class Box:
    __slots__ = ("value", "__weakref__")

    def __init__(self, value):
        self.value = value

    def __hash__(self):
        raise AssertionError("unsupported row hashed")

    def __eq__(self, other):
        raise AssertionError("unsupported row compared")


class ThrowingInt(int):
    def __hash__(self):
        raise AssertionError("subclass hashed")


def strict(mod):
    class List(list):
        pass

    for call in (mod.reuse, mod.direct):
        require(call(identity, []) == [], "empty")
        raises(TypeError, call, 4, [])
        for rows in ((1,), List([1]), iter([1])):
            raises(TypeError, call, identity, rows)
    raises(TypeError, mod.reuse, identity, [], key=7)
    raises(TypeError, mod.reuse, identity, [], identity)
    for bad in (True, None, 1.0, (1,), [], Box(1), ThrowingInt(3)):
        raises(TypeError, mod.reuse, identity, [bad])
        raises(TypeError, mod.reuse, identity, [1, bad])
        raises(TypeError, mod.reuse, identity, [1], key=lambda x: bad)
    for mixed in ([1, "1"], [b"", ""], ["", 0]):
        raises(TypeError, mod.reuse, identity, mixed)
    data = [None, True, 0, 0.0, "", b"", [], object()]
    require(all(x is y for x, y in zip(mod.direct(identity, data), data)), "direct identity")
    for answer in (None, False, 0, "", b"", ()):
        require(all(x is answer for x in mod.reuse(lambda x: answer, [1, 2, 1])),
                "falsey answers")


def keys(mod):
    modulus = sys.hash_info.modulus
    collisions = [77+i*modulus for i in range(70)] + [-1, -2]
    require(len(set(map(hash, collisions))) == 2, "collision fixture")
    for group in (collisions + [2**1200, -(2**1200)], ["", "ß", "𝄞", "a\0b", "\ud800"],
                  [b"", b"\xff", b"\0x", b"\x80a"]):
        rows = group + group[::-1] + group
        calls = []
        def transform(x):
            calls.append(x)
            return x, len(calls)
        actual = mod.reuse(transform, rows)
        require(calls == group, "first-seen call order or collision")
        n = len(group)
        require(actual == [(x, group.index(x)+1) for x in rows], "different keys merged")
        require(all(actual[i] is actual[i+2*n] for i in range(n)), "answer reuse")
    for make in (lambda: int("8192318"), lambda: "décor".encode().decode(),
                 lambda: memoryview(b"item123").tobytes()):
        x, y = make(), make()
        require(x is not y and x == y, "fresh keys")
        result = mod.reuse(identity, [x, y, x, y])
        require(all(r is x for r in result), "first equal representative")
        require(mod.reuse(identity, [y, x])[1] is y, "memo leaked across calls")
    box = Box(6)
    rows = [box, box, Box(7), Box(6)]
    projected, called = [], []
    def key(x):
        projected.append(x.value)
        return x.value
    def transform(x):
        called.append(x.value)
        return x.value*3
    require(mod.reuse(transform, rows, key=key) == [18, 18, 21, 18], "projection")
    require(projected == [6, 6, 7, 6] and called == [6, 7], "projection call accounting")
    loop = []
    loop.append(loop)
    require(mod.direct(identity, loop)[0] is loop, "self alias")
    loop.clear()


def differential(mod):
    rng = Random(7123971)
    batches = positions = 0
    for n in [0, 1, 2, 4095, 4096, 4097, 8193] + [rng.randrange(128) for _ in range(65)]:
        pool = rng.choice((1, 4, n+1))
        numbers = [rng.randrange(pool) for _ in range(n)]
        for encode in (int, str, lambda x: str(x).encode()):
            rows = list(map(encode, numbers))
            expected = [x*x-7 for x in numbers]
            def score(x):
                v = int(x)
                return v*v-7
            counted = []
            def once(x):
                counted.append(x)
                return score(x)
            require(mod.direct(score, rows) == expected, "direct differential")
            require(mod.reuse(once, rows) == expected, "reuse differential")
            require(counted == list(dict.fromkeys(rows)), "unique call ordering")
            pairs = [[v, i] for i, v in enumerate(rows)]
            require(mod.reuse(lambda pair: score(pair[0]), pairs, key=lambda pair: pair[0])
                    == expected, "projection differential")
            batches += 1
            positions += n
    return dict(batches=batches, positions=positions)


def reentry(mod):
    # Deliberately adversarial callbacks probe safety outside the pure-work contract.
    for mode in ("direct", "reuse", "project"):
        rows = list(range(40))
        def nested(x):
            if x == 0:
                rows.clear()
                worker = Thread(target=rows.extend, args=(range(2000),))
                worker.start()
                worker.join()
                gc.collect()
            return mod.reuse(lambda y: y+1, [x, x])[0]
        if mode == "project":
            actual = mod.reuse(identity, rows, key=nested)
            require(actual == list(range(40)), "key re-entry changed snapshot")
        else:
            actual = getattr(mod, mode)(nested, rows)
            require(actual == list(range(1, 41)), "callback re-entry changed snapshot")
    # Clearing the original list drops all external references to its members.
    # Future arguments and earlier returned references must remain live.
    items = [Box(i) for i in range(20)]
    watched = [ref(x) for x in items]
    def drop(x):
        items.clear()
        gc.collect()
        return x
    actual = mod.reuse(drop, items, key=lambda x: x.value)
    require(all(w() is x for w, x in zip(watched, actual)), "snapshot lifetime")
    del actual
    gc.collect()
    require(all(w() is None for w in watched), "leaked rows")


def failures(mod):
    class Marker(Exception):
        pass

    class Final:
        def __del__(self):
            finalized.extend(mod.direct(identity, [1]))

    checks = 0
    for mode in ("direct", "reuse", "project"):
        for fail_at in (0, 3, 31):
            marker = Marker("exact exception")
            seen, values, finalized = [], [], []
            def key(x):
                if mode == "project" and x == fail_at:
                    raise marker
                return x
            def fn(x):
                if mode != "project" and x == fail_at:
                    raise marker
                seen.append(x)
                v = Final()
                values.append(ref(v))
                return v
            rows = list(range(32))
            try:
                if mode == "direct":
                    mod.direct(fn, rows)
                else:
                    mod.reuse(fn, rows, key=key if mode == "project" else None)
            except Marker as exc:
                require(exc is marker, "exception replaced")
                marker.__traceback__ = None
            else:
                raise AssertionError("partial result returned")
            gc.collect()
            require(seen == list(range(fail_at)), "continued after error")
            require(len(finalized) == fail_at and all(w() is None for w in values),
                    "leaked partial answers")
            checks += 1
    def interrupt(x):
        raise KeyboardInterrupt
    raises(KeyboardInterrupt, mod.direct, interrupt, [1])
    raises(KeyboardInterrupt, mod.reuse, identity, [3], key=interrupt)
    require(mod.reuse(identity, [2, 2]) == [2, 2], "failure contaminated next batch")
    return checks


def lifetimes(mod):
    row = Box(1)
    result = Box(2)
    projected = "payload key".encode().decode()
    fn = lambda x: result
    key = lambda x: projected
    rows = [row]*50
    watched = [row, result, projected, fn, key, rows]
    before = list(map(sys.getrefcount, watched))
    for _ in range(250):
        mod.direct(fn, rows)
        mod.reuse(fn, rows, key=key)
    require(before == list(map(sys.getrefcount, watched)), "reference count drift")


def verify(mod):
    strict(mod)
    keys(mod)
    reentry(mod)
    errors = failures(mod)
    lifetimes(mod)
    result = differential(mod)
    return dict(result, cleanup_cases=errors, refcount_rounds=250)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="compile in a temporary directory")
    opts = parser.parse_args()
    if not opts.build:
        parser.error("pass --build to request the temporary C build")
    mod, setup = build()
    print(json.dumps(dict(python=platform.python_version(), passed=verify(mod), setup=setup),
                     sort_keys=True))


if __name__ == "__main__":
    main()
