"""Check answers against full table walks and count the bytes passed to step."""

import gc
from pathlib import Path
from random import Random
import sys
import weakref


def reference(doc, transitions, costs, state=0):
    score = 0
    for byte in doc:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def forbidden(*args, **kwargs):
    raise AssertionError("inspected a callback")


class Opaque:
    __slots__ = ("fn", "__weakref__")
    __hash__ = None
    __getattribute__ = __bool__ = __repr__ = __eq__ = forbidden

    def __init__(self, fn):
        self.fn = fn

    def __call__(self, *args):
        return object.__getattribute__(self, "fn")(*args)


def create(make, doc, transitions, costs):
    cells = tuple(tuple(zip(t, c)) for t, c in zip(transitions, costs))
    states = len(cells)
    calls = []

    def step(data, state, /):
        assert type(data) is bytes and type(state) is int and 0 <= state < states
        calls.append(len(data))
        total = 0
        for byte in data:
            state, gain = cells[state][byte]
            total += gain
        return state, total

    def scan(data, /):
        return tuple(step(data, s) for s in range(states))

    def merge(a, b, /):
        return tuple((b[s][0], cost + b[s][1]) for s, cost in a)

    callbacks = [Opaque(f) for f in (scan, merge, step)]
    engine = make(doc, *callbacks, states)
    refs = [weakref.ref(x) for x in callbacks + [engine]]
    return engine, calls, refs


class Case:
    def __init__(self, make, doc, transitions, costs):
        self.doc, self.transitions, self.costs = doc, transitions, costs
        self.engine, self.calls, self.refs = create(make, doc, transitions, costs)
        self.saved = []
        self.verify(self.engine.value())
        assert sum(self.calls) == len(doc)

    def verify(self, answer):
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        expected = reference(self.doc, self.transitions, self.costs)
        count = len(self.calls)
        assert answer == expected == self.engine.value() == self.engine.value()
        assert count == len(self.calls)
        self.saved.append((answer, expected))

    def edit(self, start, stop, data):
        self.calls.clear()
        updated = self.doc[:start] + data + self.doc[stop:]
        answer = self.engine.replace(start, stop, data)
        if updated == self.doc:
            assert not self.calls
        self.doc = updated
        self.verify(answer)
        assert sum(self.calls) <= len(updated)
        return answer

    def release(self):
        del self.engine
        if sys.implementation.name == "cpython":
            assert all(ref() is None for ref in self.refs)
        assert all(actual == expected for actual, expected in self.saved)


def checkpoints(make):
    # 1 toggles, 2 resets, other bytes preserve state. Costs use source state.
    t = tuple(tuple(0 if b == 2 else s ^ int(b == 1) for b in range(256))
              for s in range(2))
    c = tuple(tuple((s + 1) * (b + 1) - 1 for b in range(256)) for s in range(2))
    n = 65536
    doc = b"\0" * n
    case = Case(make, doc, t, c)
    assert case.calls == [512] * 128
    assert case.edit(0, n, doc[:513] + b"\3" + doc[514:]) == (0, 3)
    assert case.calls == [512]
    case.edit(511, 517, case.doc[511:517])
    case.edit(0, n, doc)
    assert case.calls == [512]
    case.edit(0, n, doc[:513] + b"\3" + doc[513:])
    assert case.calls == [513]
    case.edit(0, n + 1, doc)
    assert case.calls == [512]

    # First visit to state 1 reaches the end. Returning to a known route
    # still changes the whole score, but only one block needs evaluation.
    for i in range(3):
        assert case.edit(0, 1, b"\1") == (1, n)
        assert sum(case.calls) == (n if i == 0 else 512)
        assert case.edit(0, 1, b"\0") == (0, 0)
        assert case.calls == [512]
    case.release()

    # The reset block contributes a different score despite equal exit states.
    reset = 8192
    case = Case(make, doc[:reset] + b"\2" + doc[reset + 1:], t, c)
    assert case.edit(reset - 1, reset, b"\1") == (0, 6)
    assert case.calls == [512, 512]
    assert case.edit(reset - 1, reset, b"\0") == (0, 2)
    assert case.calls == [512]
    case.edit(reset, reset + 1, b"\0")
    assert case.edit(reset - 1, reset, b"\1") == (1, n - reset + 1)
    case.release()

    single = Case(make, doc, ((0,) * 256,), (tuple(range(-128, 128)),))
    assert single.edit(12, 13, b"\xff") == (0, -128 * n + 255)
    assert sum(single.calls) == 2
    single.release()


def tables(rng, n):
    transitions = tuple(tuple(rng.randrange(n) for _ in range(256)) for _ in range(n))
    costs = tuple((-(1 << 31), (1 << 31) - 1) +
                  tuple(rng.randrange(-(1 << 31), 1 << 31) for _ in range(254))
                  for _ in range(n))
    return transitions, costs


def layout(case, module):
    e = case.engine
    pages = e._pages
    assert len(pages) == len(e._ends) and 0 <= e._gap <= len(pages)
    pos = state = total = 0
    for p, page in enumerate(pages):
        size = subtotal = 0
        assert len(page.blocks) == len(page.ends) == len(page.path) <= module._MANY
        assert len(pages) == 1 or len(page.blocks) >= module._FEW
        for block, end, result in zip(page.blocks, page.ends, page.path):
            data = block.data
            assert type(data) is bytes and len(data) <= module._MAX
            assert len(data) >= module._MIN or len(case.doc) == len(data)
            assert case.doc.startswith(data, pos)
            assert result == reference(data, case.transitions, case.costs, state)
            state, gain = result
            pos += len(data)
            size += len(data)
            subtotal += gain
            assert size == end
        assert page.score == subtotal
        assert pos == e._ends[p] + (e._shift if p >= e._gap else 0)
        total += subtotal
    assert len(case.doc) == pos and e.value() == (state, total)


def interleaved(module):
    rng = Random(937)
    cases = [Case(module.make, bytes(range(256)) * 98, *tables(rng, n))
             for n in (1, 7, 16)]
    for step in range(96):
        for case in cases:
            doc = case.doc
            n = len(doc)
            if step == 0:
                case.edit(0, n, b"\0" * 33000)
            elif step == 1:
                case.edit(0, n, b"\1" * 33000)
            elif step % 31 == 8:
                case.edit(0, n, b"")
            elif step % 31 == 9:
                case.edit(0, 0, b"")
            elif step % 31 == 10:
                case.edit(0, 0, rng.randbytes(32801))
            else:
                a = rng.choice((0, n, n // 2, rng.randrange(n + 1)))
                b = rng.choice((a, min(a + 1, n), min(a + 513, n), rng.randrange(a, n + 1)))
                width = rng.choice((0, 1, 255, 256, 512, 768, 769, 1537, 8193, b - a))
                payload = doc[a:b] if step % 13 == 0 else rng.randbytes(width)
                case.edit(a, b, payload)
            layout(case, module)
    for case in cases:
        case.release()


def main():
    if not __debug__:
        raise RuntimeError("enable assertions for these checks")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import engine
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        checkpoints(engine.make)
        interleaved(engine)
    finally:
        if was_enabled:
            gc.enable()
    print("PASS  full rescans, checkpoints, synchronization, interleaving and release")


if __name__ == "__main__":
    main()
