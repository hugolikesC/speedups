"""Offline, synthetic checks on a trusted _fastqueries build."""

import argparse
import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import runpy
import sys
import weakref


LIMIT = 10**18
POOL = (None, "", b"", b"\xff", "x", b"x", "é", "\udfff", -1, 0, 1, LIMIT, -LIMIT)


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def expect(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(("missing exception", error))


def code(value):
    if value is None:
        return 17
    if type(value) is int:
        return value
    return len(value) + (5 if type(value) is bytes else 9)


class Fresh:
    """Independent memo that never survives an application."""

    def __init__(self, initial, compute):
        self.state = list(initial)
        self.compute = compute

    def ask(self, q):
        if q not in self.memo:
            self.memo[q] = self.compute(q, self.state.__getitem__, self.ask)
        return self.memo[q]

    def apply(self, edits, requests):
        for i, v in edits.items():
            self.state[i] = v
        self.memo = {}
        return tuple(map(self.ask, requests))


def check_streams(make):
    rng = Random(69787)
    frames = answers = 0
    for n in (1, 63, 64, 65, 127, 128, 129, 255, 256, 257, 1023, 1024, 1025, 2049, 4099):
        def compute(q, read, ask):
            if q < 8:
                return read((q * 1024 + n - 1) % n)
            lane = (q // 8 - 1) * 8
            control = code(ask(lane + q % 8))
            i = (q * 127 + control) % n
            value = read(i)
            other = ask(lane + code(value) % 8)
            if q % 3 == 0:
                return other if control % 2 else read((i + code(other)) % n)
            return (control + 13 * code(other) + code(value)) % 997

        initial = tuple(rng.choices(POOL, k=n))
        oracle, engine = Fresh(initial, compute), make(initial, 64, compute)
        kept = []
        for step in range(128):
            width = (1, 0, 2, 8, 3, 0, 1, n)[step % 8]
            edits = {i: rng.choice(POOL) for i in rng.sample(range(n), min(width, n))}
            if step % 13 == 0:
                requests = tuple(reversed(range(64))) * 2
            elif step % 4 == 0:
                requests = ()
            else:
                requests = (63, rng.randrange(64), 63, step % 8, 57)
            if step == 62:
                engine.clear()
                engine.clear()
            expected = oracle.apply(edits, requests)
            actual = engine.apply(edits, requests)
            edits.clear()
            require(type(actual) is tuple and actual == expected, (n, step))
            require(tuple(map(type, actual)) == tuple(map(type, expected)), "type mismatch")
            kept.append((actual, expected))
            frames += 1
            answers += len(requests)
        del engine
        require(all(a == b for a, b in kept), "old answers changed")
    return frames, answers


def delayed(make):
    calls = [0, 0, 0]

    def program(q, read, ask):
        calls[q] += 1
        if q < 2:
            return read(i=q * 1024)
        return ask(q=0) + ask(1)

    e = make(compute=program, count=3, initial=(3,) + (0,) * 1023 + (7,))
    require(e.apply(requests=(2, 2), edits={}) == (10, 10), "first answer")
    for k in range(200):
        e.apply({3: k}, ())
    require(e.apply({}, (2,)) == (10,) and calls == [1, 1, 1], "forgot disjoint history")
    e.apply({1024: 11}, ())
    for k in range(200):
        e.apply({9: k}, ())
    require(e.apply({}, (2,)) == (14,), "lost old colliding write")


def errors(make):
    class Bad(int):
        def __eq__(self, other):
            raise AssertionError("called subclass equality")

    def echo(q, read, ask):
        return read(q)

    expect(TypeError, make, (True,), 1, echo)
    expect(ValueError, make, (LIMIT + 1,), 1, echo)
    expect(TypeError, make, (), False, echo)
    expect(ValueError, make, (), -(1 << 900), echo)
    expect(TypeError, make, (), 0, None)
    e = make((1,), 1, echo)
    for v in (True, Bad(1), [], (), 3.0, bytearray()):
        expect(TypeError, e.apply, {0: v}, ())
    for i in (-1, 1, 1 << 1000, -(1 << 1000)):
        expect(IndexError, e.apply, {0: 9}, (0, i))
        expect(IndexError, e.apply, {i: 9}, ())
    expect(TypeError, e.apply, {0: 9}, (False,))
    require(e.apply({}, (0,)) == (1,), "rejected batch changed state")

    def chain(q, read, ask):
        return ask(q - 1) if q else read(0)

    e = make((5,), 25, chain)
    require(e.apply({}, (23, 7)) == (5, 5), "24 levels rejected")
    expect(ValueError, e.apply, {}, (24,))  # cached subtree
    expect(ValueError, e.apply, {}, (24,))  # uncached

    def suppress(q, read, ask):
        try:
            ask(q)
        except ValueError:
            return 9

    expect(RuntimeError, make((), 1, suppress).apply, {}, (0,))
    expect(TypeError, make((), 1, lambda *_: False).apply, {}, (0,))


def recovery(make):
    calls, escaped = [], []

    def compute(q, read, ask):
        calls.append(q)
        if not q:
            return read(0)
        expect(RuntimeError, engine.clear)
        expect(RuntimeError, engine.apply, {}, ())
        for fn in escaped:
            expect(RuntimeError, fn, 0)
        escaped.extend((read, ask))  # Deliberate misuse for the guard check.
        answer = ask(0)
        if read(1):
            raise KeyboardInterrupt()
        return answer

    engine = make((0, 0), 2, compute)
    expect(KeyboardInterrupt, engine.apply, {0: 7, 1: 1}, (1,))
    require(engine.apply({1: 0}, (1, 1)) == (7, 7), "lost committed edit")
    require(calls == [1, 0, 1, 0], "failed query retained a child")
    for fn in escaped:
        expect(RuntimeError, fn, 0)
    require(engine.apply({0: 9}, (1,)) == (9,), "stale callback")
    del engine
    for fn in escaped:
        expect(RuntimeError, fn, 0)


def lifetimes(make):
    class Program:
        def __call__(self, q, read, ask):
            return read(0)

    prog = Program()
    engine = make((7,), 1, prog)
    refs = weakref.ref(engine), weakref.ref(prog)
    engine.apply({}, (0,))
    del prog, engine
    require(all(ref() is None for ref in refs), "delayed release")
    prog = Program()
    engine = make((7,), 1, prog)
    prog.cycle = engine
    refs = weakref.ref(engine), weakref.ref(prog)
    engine.apply({}, (0,))
    del prog, engine
    gc.collect()
    require(all(ref() is None for ref in refs), "uncollectable user cycle")


def check(make):
    delayed(make)
    errors(make)
    recovery(make)
    lifetimes(make)
    frames, answers = check_streams(make)
    print(f"Verified {frames:,} synthetic frames and {answers:,} answers, guards and lifetimes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", type=Path, required=True, help="trusted extension file")
    parser.add_argument("--public", type=Path, help="optional path to benchmarks/requests")
    args = parser.parse_args()
    path = args.module.resolve(strict=True)
    spec = spec_from_file_location("_fastqueries", path)
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    check(mod.make)
    if args.public:
        review = runpy.run_path(str(args.public / "verification/review.py"))
        audit = runpy.run_path(str(args.public / "G/audit.py"))
        print("Public review frames and answers", review["check"](mod.make))
        print("Public G audit frames", audit["exercise"](mod.make))
        require(audit["release_probe"](mod.make), "public release probe")
