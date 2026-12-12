"""Independent checks of exact ordered values, work and immediate release."""
from __future__ import annotations

import gc
from pathlib import Path
from random import Random
import sys
import weakref

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import retained, simple


def require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def exact(left, right):
    return (type(left) is tuple and len(left) == len(right)
            and all(type(a) is type(b) and a == b for a, b in zip(left, right)))


class Probe:
    """Unhashable wrapper. Calls are observed outside the pure calculation."""
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn
        self.calls = []

    def __call__(self, q, read, ask):
        self.calls.append(q)
        return self.fn(q, read, ask)


def replay(factory, initial, count, fn, frames):
    probe = Probe(fn)
    engine = factory(initial, count, probe)
    state = list(initial)
    live = set()
    saved = []
    scratch = {}
    for t, (edits, roots) in enumerate(frames):
        before = tuple((type(v), v) for v in state)
        for i, v in edits.items():
            state[i] = v
        if factory is simple or before != tuple((type(v), v) for v in state):
            live.clear()

        # Independent bottom-up table and traversed children for this state.
        values, graph = [], []
        for q in range(count):
            children = set()

            def child(p):
                require(0 <= p < q, "invalid test edge")
                children.add(p)
                return values[p]

            values.append(fn(q, state.__getitem__, child))
            graph.append(children)
        pending = list(roots)
        needed = set()
        while pending:
            q = pending.pop()
            if q not in live and q not in needed:
                needed.add(q)
                pending.extend(graph[q])
        live.update(needed)

        scratch.clear()
        scratch.update(edits)
        probe.calls.clear()
        out = engine.apply(scratch, roots)
        require(scratch == edits, ("mutated edits", t))
        scratch.clear()
        require(sorted(probe.calls) == sorted(needed), ("calls", t, probe.calls, needed))
        answer = tuple(values[q] for q in roots)
        require(exact(out, answer), ("values", t))
        saved.append((out, answer))
    require(all(exact(*x) for x in saved), "old answers")
    return len(saved)


def choose(q, read, ask):
    if q < 3:
        return read(q)
    if q == 3:
        return None
    if q == 4:
        return ask(read(3))
    if q == 5:
        return ask(1) if ask(4) is None else ask(4)
    return ask(5) if type(read(2)) is bytes else ask(3)


def nested(q, read, ask):
    if q < 8:
        return read(q)
    parent = q - 8
    previous = ask(parent)
    if previous is None or read(q % 8) is None:
        return ask((q // 8) % 8)
    return ask(parent)  # The second occurrence must be shared.


def exercise(factory):
    calls = replay(factory, (), 0, lambda *args: None, [({}, ()), ({}, ())])
    calls += replay(factory, (), 1, lambda *args: None, [({}, (0, 0)), ({}, (0,))])
    word = "é" * 2048
    raw = bytes(range(256)) * 8
    initial = (word, 10**18, raw, 0, 99)
    repeated = (6, 4, 5, 0, 4, 6)
    frames = [
        ({}, ()), ({}, repeated),
        ({0: word.encode().decode(), 2: bytes(bytearray(raw)), 1: int(str(10**18))}, repeated),
        ({4: -10**18}, repeated),  # Even an unread change flushes the whole memo.
        ({3: 0, 0: None, 1: -1, 2: 2}, ()), ({}, (4, 1, 0, 4)),
        ({2: "name", 3: 3}, (6, 6, 5)), ({2: b"name"}, repeated),
        ({2: b"name", 1: None, 3: 1}, ()), ({3: 3}, ()), ({}, repeated),
        ({1: None}, (3, 5, 3)), ({1: 7}, ()), ({1: None}, (3, 5, 3)),
    ]
    calls += replay(factory, initial, 7, choose, frames)

    rng = Random(6313)
    domain = (None, -10**18, 10**18, "", b"", "é", b"\xc3\xa9", raw, word)
    count = 24 * 8
    frames = [({}, (count - 1,) * 4)]
    for t in range(180):
        edits = {rng.randrange(8): rng.choice(domain) for _ in range(t % 6)}
        roots = tuple(rng.randrange(count) for _ in range(t % 31))
        frames.append((edits, roots + roots[:3]))
    calls += replay(factory, tuple(range(8)), count, nested, frames)

    # No cycle may keep either the engine or its compute callback alive.
    probe = Probe(choose)
    engine = factory(initial, 7, probe)
    other = factory((None, 1, None, 0, 2), 7, choose)
    require(exact(engine.apply({}, (4,)), (word,)), "first engine")
    require(exact(other.apply({}, (4,)), (None,)), "second engine")
    refs = tuple(map(weakref.ref, (probe, engine, other)))
    del engine, probe, other
    if sys.implementation.name == "cpython":
        require(all(ref() is None for ref in refs), "cycle survives release")
    return calls


if __name__ == "__main__":
    enabled = gc.isenabled()
    gc.disable()
    try:
        for method in (simple, retained):
            print(method.__name__, exercise(method), "frames passed")
    finally:
        if enabled:
            gc.enable()
