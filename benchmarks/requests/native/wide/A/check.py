"""Synthetic correctness checks for one trusted, explicitly built _fastqueries."""

import gc
from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys
import weakref


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted


def reject(error, operation, *args):
    try:
        operation(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def aligned(make):
    # All pages share 16 offsets. They exercise column 63 in every group.
    slots = [1024 * page + offset for page in range(16) for offset in range(1008, 1024)]
    calls = [0] * len(slots)

    def lookup(q, read, ask):
        calls[q] += 1
        return read(slots[q])

    engine = make((None,) * 16384, len(slots), lookup)
    ids = tuple(range(len(slots)))
    wanted = [None] * len(slots)
    same(engine.apply({}, ids), wanted)
    for start in range(0, len(slots), 16):
        page = ids[start:start + 16]
        wanted[start:start + 16] = page
        changes = {slots[q]: q for q in page}
        same(engine.apply(changes, ids), wanted)
        same(engine.apply(changes, ids), wanted)  # equal assignments
        assert calls == [2 if q < start + 16 else 1 for q in ids]

    # A much older entry can still exclude every change via its page.
    for start in range(16, len(slots), 16):
        same(engine.apply({slots[start]: -1}, ()), ())
        wanted[start] = -1
    same(engine.apply({}, ids), wanted)
    assert calls == [2 + int(q > 0 and q % 16 == 0) for q in ids]


def separate_groups(make):
    # An offset collision in one group cannot combine with a page
    # collision in a different group. A constant child adds no inputs.
    calls = [0] * 3

    def total(q, read, ask):
        calls[q] += 1
        if q == 0:
            return 0
        if q == 1:
            return read(0) + read(1)
        return ask(1) + ask(0)

    e = make((0,) * 1025, 3, total)
    same(e.apply({}, (1, 2)), (0, 0))
    same(e.apply({1024: 1, 16: 1}, (2,)), (0,))
    same(e.apply({1024: 2}, ()), ())
    same(e.apply({16: 2}, (2,)), (0,))
    assert calls == [1, 1, 1]
    same(e.apply({1: 3}, (2,)), (3,))
    assert calls == [1, 2, 2]


def staggered(make):
    # 0 and 1024 share a column. 0 and 17 share a group and a page.
    # A real edit at 0 must survive later overwrites of either clock.
    state = [0] * 16384
    calls = [0] * 5

    def route(q, read, ask):
        calls[q] += 1
        if q < 2:
            return read(i=1024 * q)
        if q == 2:
            return read(16383)
        if q == 3:
            return ask(q=ask(2))
        ask(3)
        return ask(3)

    e = make(initial=tuple(state), compute=route, count=5)
    same(e.apply(edits={}, requests=(0, 1, 2, 4)), (0, 0, 0, 0))
    for value, first, last in ((1, 1024, 17), (2, 17, 1024)):
        for i in (0, first, last):
            same(e.apply({i: value}, ()), ())
        same(e.apply({}, (4, 0, 4)), (value,) * 3)

    # Move to an equal-valued branch. Its old dependency must disappear.
    same(e.apply({16383: 1}, (1, 2, 3, 4)), (2, 1, 2, 2))
    before = calls[:]
    same(e.apply({0: 8}, (4,)), (2,))
    assert calls == before
    for value in (b"", "", None, 0):
        same(e.apply({1024: value}, (4, 3, 4)), (value,) * 3)


def streams(make):
    # A binary tree chooses a preferred child at each internal node.
    # The reference computes every node in order, with no persistent cache.
    rng = Random(4321)
    pool = (None, None, 0, 1, -10**18, 10**18, "", b"", b"x", "x", "\ud800")
    frames = outputs = 0
    for width in (1, 64, 1024, 1025, 4097, 16384, 16385, 17409, 65537):
        state = [None] * width
        slots = [((j * 1024) + 17 * (j % 4)) % width for j in range(32)]
        gates = [rng.randrange(width) for _ in range(31)]
        touched = slots + gates + [0, width - 1]
        calls = []
        cached, original_fill, grouped_fill = {}, {}, {}

        def query(q, read, ask):
            calls.append(q)
            if q < 32:
                return read(slots[q])
            j = q - 32
            choice = 2 * j + int(type(read(gates[j])) is bytes)
            first = ask(choice)
            return ask(choice ^ 1) if first is None else first

        # Model the original rule by eagerly removing dirty offset sets.
        # The independent bottom-up oracle supplies the current child paths.
        def original(q):
            if q not in cached:
                slot = slots[q] if q < 32 else gates[q - 32]
                offsets = {slot % 1024}
                for child in paths[q]:
                    offsets.update(original(child))
                cached[q] = offsets
                original_fill[q] = step
            return cached[q]

        engine = make(tuple(state), 63, query)
        held = []
        edits = {}
        for step in range(70):
            if step in (12, 58):
                edits.update(dict.fromkeys(range(width), step))
            else:
                for _ in range(step % 9):
                    edits[rng.choice(touched)] = rng.choice(pool)
            if step % 11 == 0:
                ids = tuple(reversed(range(63))) + (62, 0, 62)
            elif step % 4 == 1:
                ids = ()
            else:
                ids = (rng.randrange(63), 62, 36, 62)
            dirty = set()
            for i, value in edits.items():
                if type(state[i]) is not type(value) or state[i] != value:
                    dirty.add(i % 1024)
                state[i] = value
            expected = [state[i] for i in slots]
            paths = [()] * 32
            for j, gate in enumerate(gates):
                pair = (2 * j, 2 * j + 1)
                if type(state[gate]) is bytes:
                    pair = pair[::-1]
                path = pair if expected[pair[0]] is None else pair[:1]
                paths.append(path)
                expected.append(expected[path[-1]])
            if step == 42:
                assert engine.clear() is None
                cached.clear()
                original_fill.clear()
                grouped_fill.clear()
            for q in tuple(cached):
                if not cached[q].isdisjoint(dirty):
                    del cached[q]
            for q in ids:
                original(q)
            wanted = tuple(expected[i] for i in ids)
            calls.clear()
            actual = engine.apply(edits, ids)
            same(actual, wanted)
            # Each new fill must have a distinct matching original fill.
            for q in calls:
                assert q in cached and grouped_fill.get(q, -1) < original_fill[q] <= step
                grouped_fill[q] = step
            edits.clear()
            held.append((actual, wanted))
            frames += 1
            outputs += len(ids)
        del engine
        for reply in held:
            same(*reply)
    return frames, outputs


def guards(make):
    same(make((), 0, lambda *_: None).apply({}, ()), ())
    same(make((), 1, lambda *_: None).apply({}, (0, 0)), (None, None))

    # Pages 0 and 17 have the same tag. This can cause extra work but
    # must never hide an edit, even after two changes without requests.
    alias = make((0,) * 17409, 2, lambda q, read, ask: read(q * 17408))
    same(alias.apply({}, (0, 1)), (0, 0))
    same(alias.apply({17408: b"x"}, ()), ())
    same(alias.apply({0: "x"}, ()), ())
    same(alias.apply({}, (1, 0)), (b"x", "x"))

    class Stop(BaseException):
        pass

    class Chain:
        __hash__ = None

        def __call__(self, q, read, ask):
            if not q:
                return read(16384)
            answer = ask(q - 1)
            if q == 1 and read(1024):
                raise Stop
            return answer

    fn = Chain()
    engine = make((0,) * 16385, 25, fn)
    same(engine.apply({16384: 5}, (23,)), (5,))
    reject(IndexError, engine.apply, {16384: 6}, (0,) * 33 + (25,))
    reject(TypeError, engine.apply, {16384: 7, 0: True}, (23,))
    same(engine.apply({}, (23,)), (5,))
    reject(ValueError, engine.apply, {}, (24,))  # cached path is too deep
    reject(ValueError, engine.apply, {}, (24,))  # cold path is too deep
    reject(Stop, engine.apply, {16384: b"saved", 1024: 1}, (0, 2))
    old = engine.apply({1024: 0}, (23,))
    same(old, (b"saved",))
    assert engine.clear() is None and engine.clear() is None
    same(engine.apply({}, (23,)), old)
    fn.cycle = engine
    refs = weakref.ref(fn), weakref.ref(engine)
    del fn, engine
    gc.collect()
    assert all(ref() is None for ref in refs)
    same(old, (b"saved",))


def main(path):
    if not __debug__:
        raise RuntimeError("run these checks with assertions enabled")
    loader = ExtensionFileLoader("_fastqueries", str(path))
    spec = spec_from_file_location(loader.name, path, loader=loader)
    mod = module_from_spec(spec)
    loader.exec_module(mod)
    aligned(mod.make)
    separate_groups(mod.make)
    staggered(mod.make)
    guards(mod.make)
    frames, outputs = streams(mod.make)
    print(f"PASS  projections, gaps, recovery, GC and {frames} tree frames with {outputs} answers")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/_fastqueries.so")
    main(Path(sys.argv[1]).resolve(strict=True))
