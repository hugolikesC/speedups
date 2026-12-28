"""Run python3 -B check.py from any directory."""

import gc
from pathlib import Path
from random import Random
import sys
from weakref import ref


class Callback:
    __slots__ = ("_call", "__weakref__")
    __hash__ = None

    def __init__(self, fn):
        self._call = fn

    def __call__(self, /, *args):
        return self._call(*args)


def callbacks(transitions, costs):
    rows = tuple(tuple(zip(t, c)) for t, c in zip(transitions, costs))
    n = len(rows)

    def step(data, state, /):
        if type(data) is not bytes or type(state) is not int or not 0 <= state < n:
            raise AssertionError("invalid step arguments")
        score = 0
        for byte in data:
            state, delta = rows[state][byte]
            score += delta
        return state, score

    def scan(data, /):
        return tuple(step(data, s) for s in range(n))

    def merge(left, right, /):
        return tuple((right[s][0], total + right[s][1]) for s, total in left)

    return Callback(scan), Callback(merge), Callback(step)


def verify(actual, expected):
    if (type(actual) is not tuple or len(actual) != 2
            or any(type(x) is not int for x in actual) or actual != expected):
        raise AssertionError(f"expected {expected!r}, got {actual!r}")


class Stream:
    def __init__(self, make, data, n, rng):
        self.data = data
        if n == 16:
            # Permutations keep different incoming states distinct over long suffixes.
            self.transitions = tuple(zip(*(rng.sample(range(n), n) for _ in range(256))))
        else:
            self.transitions = tuple(tuple(rng.randrange(n) for _ in range(256))
                                     for _ in range(n))
        lo, hi = -(1 << 31), (1 << 31) - 1
        self.costs = tuple((lo, *(rng.randint(lo, hi) for _ in range(254)), hi)
                           for _ in range(n))
        ops = callbacks(self.transitions, self.costs)
        self.refs = tuple(map(ref, ops))
        self.engine = make(data, *ops, n)
        self.saved = []
        self.check(self.engine.value())

    def check(self, answer):
        state = score = 0
        for b in self.data:
            score += self.costs[state][b]
            state = self.transitions[state][b]
        expected = state, score
        verify(answer, expected)
        verify(self.engine.value(), expected)
        self.saved.append((answer, expected))

    def edit(self, start, stop, insert):
        self.data = self.data[:start] + insert + self.data[stop:]
        self.check(self.engine.replace(start, stop, insert))


def exercise(make):
    a, b = Random(1), Random(2)
    initial = a.randbytes(40961)
    first = Stream(make, initial, 1, a)
    second = Stream(make, initial, 16, b)
    third = Stream(make, b"", 5, b)
    for i in range(64):
        for stream, rng in ((first, a), (second, b)):
            p = 16384 + i % 8 - 4 if i % 16 < 8 else rng.randrange(len(initial))
            stream.edit(p, p + 1, bytes([stream.data[p] ^ 255]))
        n = len(third.data)
        start = b.randint(0, n)
        stop = start if i % 3 else b.randint(start, n)
        third.edit(start, stop, b.randbytes(b.choice((0, 1, 63, 257, 1025))))

    for stream in (first, second, third):
        stream.edit(0, 0, b"")
        stream.edit(0, len(stream.data), bytes(8193))
        stream.edit(1, 8192, b"\xff")
        stream.edit(1, 1, a.randbytes(65536))
        stream.edit(0, 1, b"\x00\xff")
        stream.edit(len(stream.data), len(stream.data), b"\xff")
        stream.edit(0, len(stream.data), b"\xff" * 16385)
        stream.edit(0, len(stream.data), b"")
    return [(s.refs, s.saved) for s in (first, second, third)]


def transfers(make):
    # A selector sets the entry state. A reset synchronizes the exits but
    # charges a different amount for every entry. Costs use the source state.
    transitions = tuple(tuple((b - 240 if b >= 240 else 0 if b == 4 else s)
                              for b in range(256)) for s in range(16))
    costs = tuple((0, s, -s, 0, -3 * s, 7) + (0,) * 250 for s in range(16))
    scan, merge, step = callbacks(transitions, costs)
    events = []

    def scanned(data, /):
        events.append(("scan", len(data)))
        return scan(data)

    def merged(left, right, /):
        events.append(("merge",))
        return merge(left, right)

    def stepped(data, state, /):
        events.append(("step", len(data)))
        return step(data, state)

    pad = bytes(1023)
    raw = b"\xf0" + pad + b"\4" + pad + b"\5" + pad
    editor = make(raw, scanned, merged, stepped, 16)
    verify(editor.value(), (0, 7))
    events.clear()
    verify(editor.replace(0, 1, b"\xff"), (0, -38))
    if events != [("step", 1024), ("scan", 16)]:
        raise AssertionError(events)
    events.clear()
    verify(editor.replace(1024, 1024, b"\1"), (0, -23))
    if events != [("scan", 1), ("merge",)]:
        raise AssertionError(events)

    # Two adjacent equal pages share a transfer table. In this example
    # their distinct entry states stay distinct all the way to the end.
    raw = b"\xf0" + pad + (b"\1" + pad) * 2
    events.clear()
    editor = make(raw, scanned, merged, stepped, 16)
    for state in range(1, 16):
        verify(editor.replace(0, 1, bytes([240 + state])), (state, 2 * state))
    if (events.count(("step", 1024)) != 17 or events.count(("step", 1008)) != 15
            or events.count(("scan", 16)) != 1 or len(events) != 33):
        raise AssertionError(events)
    events.clear()
    verify(editor.replace(len(raw), len(raw), b"\xf1"), (1, 30))
    if events != [("scan", 1), ("merge",)]:
        raise AssertionError(events)
    events.clear()
    verify(editor.replace(0, len(raw) + 1, bytes(8192)), (0, 0))
    if events != [("step", 8192)]:
        raise AssertionError(events)

    # Populate off-path rows, change a marker invisible from state zero,
    # then make the previously cached state 15 relevant again.
    gap = bytes(8193)
    raw = b"\xf0" + gap + b"\1" + gap + b"\4" + gap + b"\5"
    editor = make(raw, scan, merge, step, 16)
    for state in range(16):
        verify(editor.replace(0, 1, bytes([240 + state])), (0, 7 - 2 * state))
    verify(editor.replace(0, 1, b"\xf0"), (0, 7))
    p = 1 + len(gap)
    verify(editor.replace(p, p + 1, b"\2"), (0, 7))
    verify(editor.replace(0, 1, b"\xff"), (0, -53))
    verify(editor.replace(0, len(raw), b""), (0, 0))


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from engine import make

    enabled = gc.isenabled()
    gc.disable()
    try:
        transfers(make)
        for refs, saved in exercise(make):
            if sys.implementation.name == "cpython" and any(r() is not None for r in refs):
                raise AssertionError("callback retained after engine destruction")
            for answer, expected in saved:
                verify(answer, expected)
    finally:
        if enabled:
            gc.enable()
    print("Splices, alternate states, callback counts, saved answers and release passed.")


if __name__ == "__main__":
    main()
