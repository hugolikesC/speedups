"""Check a trusted _fastqueries extension from its full or relative path."""

import argparse
import gc
from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import weakref


def same(actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError("wrong output shape")
    for position, (got, want) in enumerate(zip(actual, expected)):
        if type(got) is not type(want) or got != want:
            raise AssertionError((position, got, want))


def reject(exc, call, *args):
    try:
        call(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def nested(make, middle, root):
    # While the root is live, child allocations must not move its cell.
    # The short case switches to direct indexing. The large one stays sparse.
    calls = []

    def compute(q, read, ask):
        calls.append(q)
        if q == root:
            first = read(1024)
            total = sum(ask(i) for i in range(96))
            return first + total + ask(middle) + read(2048)
        if q == middle:
            return read(1500 + read(777))
        return read(q)

    engine = make((0,) * 2049, root + 1, compute)
    requests = (33, root, middle, root)
    old = engine.apply({}, requests)
    same(old, (0, 0, 0, 0))
    same(engine.apply({}, requests), old)
    if len(calls) != 98 or len(set(calls)) != 98:
        raise AssertionError("lost cache entries during growth")
    changes = {33: 3, 1024: 11, 1500: 5, 1501: 5, 2048: 7}
    same(engine.apply(changes, ()), ())
    changes.clear()
    same(engine.apply({}, requests), (3, 26, 5, 26))
    same(engine.apply({777: 1}, requests), (3, 26, 5, 26))
    same(engine.apply({1501: 8}, ()), ())
    for k in range(5):
        same(engine.apply({1500: k}, (33,)), (3,))
    reject(IndexError, engine.apply, {33: 9}, requests + (root + 1,))
    reject(TypeError, engine.apply, {33: 9}, (True,))
    same(engine.apply({}, requests), (3, 29, 8, 29))
    engine.clear()
    engine.clear()
    same(engine.apply({}, requests), (3, 29, 8, 29))
    same(old, (0, 0, 0, 0))


def collisions(make):
    # Small IDs with first probe in the final slot for capacities 8 to 128.
    # Inserting these keys forces wraparound and four rebuilds.
    def last_slot(q):
        h = q * 0x9e3779b97f4a7c15
        return (h ^ (h >> 32)) & 127 == 127

    ids = tuple(q for q in range(12000) if last_slot(q))[:70]
    engine = make((0,), 12000, lambda q, read, ask: q + read(0))
    same(engine.apply({}, ids), ids)
    same(engine.apply({0: 3}, ids[::-1]), tuple(q + 3 for q in reversed(ids)))


def boundaries(make):
    def value(q, read, ask):
        return read(q)

    for n in (0, 1, 2, 7, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129, 257):
        values = tuple((None, b"x", "x", q)[q % 4] for q in range(n))
        engine = make(values, n, value)
        rev = tuple(reversed(range(n)))
        same(engine.apply({}, rev), values[::-1])
        same(engine.apply({}, tuple(range(n))), values)
        for length in (32, 33):
            same(engine.apply({}, rev[:1] * length), values[-1:] * length)

    # Exercise the inherited size guard and a legal count far beyond RAM.
    def identity(q, read, ask):
        return q

    count = sys.maxsize // 160
    initial = (None,) * 1024
    engine = make(initial, count, identity)
    ids = (count - 1, 0, count - 1, count // 2)
    same(engine.apply({}, ids), ids)
    reject(IndexError, engine.apply, {}, (count,))
    reject(OverflowError, make, (), sys.maxsize + 1, identity)
    reject(MemoryError, make, initial, sys.maxsize, identity)
    if sys.maxsize == 2**63 - 1:
        reject(MemoryError, make, initial, count + 1, identity)


def recovery(make):
    class Cancel(BaseException):
        pass

    class Program:
        __hash__ = None

        def __call__(self, q, read, ask):
            if q == 260:
                return ask(259)
            if q == 259:
                for i in range(130):
                    ask(i)
                if read(1):
                    raise Cancel
            return read(0)

    payload = bytes(range(256)) * 3
    before = sys.getrefcount(payload)
    program = Program()
    engine = make((None, 0), 261, program)
    # Two incomplete ancestors and many completed leaves on cancellation.
    reject(Cancel, engine.apply, {0: payload, 1: 1}, (1, 260))
    if sys.getrefcount(payload) != before + 1:
        raise AssertionError("failed batch retained cached answers")
    result = engine.apply({1: 0}, (260, 259, 1))
    same(result, (payload,) * 3)
    engine.clear()
    same(result, (payload,) * 3)
    del result
    if sys.getrefcount(payload) != before + 1:
        raise AssertionError("clear retained cached answers")
    program.cycle = engine
    ref = weakref.ref(engine)
    same(engine.apply({}, (260,)), (payload,))
    del engine, program
    gc.collect()
    if ref() is not None or sys.getrefcount(payload) != before:
        raise AssertionError("uncollected user cycle")


def check(make):
    nested(make, 200, 256)
    shift = 32 if sys.maxsize > 2**40 else 12
    nested(make, (1 << shift) + 33, (1 << (shift + 8)) + 33)
    collisions(make)
    boundaries(make)
    recovery(make)
    print("Verified sparse growth, direct promotion, count limits and cleanup.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path)
    path = parser.parse_args().module.resolve(strict=True)
    spec = spec_from_file_location("_fastqueries", path)
    if spec is None or not isinstance(spec.loader, ExtensionFileLoader):
        parser.error("expected a trusted native extension for this interpreter")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module.make)
