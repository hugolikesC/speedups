"""Independent, deterministic checks for nested query engines. No study inputs."""

VALUES = (None, 0, 1, -1, 10**18, -10**18, "", b"", "x", b"x", b"\0\xff",
          "\ud800", "\U00010000", "\ud800\udc00", "é", "e\u0301")


def same(x, y):
    return type(x) is type(y) and x == y


class Switch:
    __hash__ = None

    def __call__(self, q, read, ask):
        if q <= 2:
            return read(q)
        if q == 3:
            return ask(1 + ask(0))
        if q == 4:
            item = ask(3)
            if item is None:
                return read(3)
            return ask(1 if type(item) is bytes else 2)
        if q == 5:
            return ask(4) if read(4) else ask(3)
        return ask(5) if same(ask(3), ask(4)) else ask(3)


def tag(x):
    if x is None:
        return 0
    if type(x) is int:
        return x
    return len(x) + (1 if type(x) is bytes else 2)


class Ladder:
    """Every nested call descends at least one level. Zero controls use every level."""
    __slots__ = ("width", "count")
    __hash__ = None

    def __init__(self, width, depth):
        self.width = width
        self.count = width * depth

    def __call__(self, q, read, ask):
        w = self.width
        if q < w:
            return read(q)
        lane = q % w
        prev = q - lane - w
        mode = (tag(read(q)) + tag(ask(lane))) % 6
        if mode == 0:
            return ask(q - w)
        if mode == 1:
            return read(self.count + q)
        if mode == 2:
            return ask(prev + (lane + 1) % w)
        if mode == 3:
            child = ask(q - w)
            return read(self.count + q) if type(child) is bytes else child
        if mode == 4:
            return read(self.count + prev + (lane + tag(ask(lane))) % w)
        return ask((lane + tag(read(q)) + tag(ask(lane))) % (q - lane))


def switches():
    from itertools import product
    # Switching between equal outputs must still change the live dependency.
    yield {}, (3, 3)
    yield {0: 1}, (3,)
    yield {2: b"x"}, (3, 5, 4, 3)
    yield {0: 0, 1: "x", 2: None, 4: 1}, ()
    yield {}, (6, 2, 3, 4, 5, 6)
    states = tuple(product((0, 1), (None, b"x", "x"), (None, b"x", "x")))
    for step, (a, b) in enumerate(product(states, repeat=2)):
        yield dict(enumerate(a)), (() if step % 3 == 0 else (6, 3, 4))
        edits = {i: v for i, v in enumerate(b) if not same(a[i], v)}
        edits[3] = VALUES[step % len(VALUES)]
        edits[4] = step % 2
        yield edits, (6, 5, 0, 4, 3, 1, 2, 6)


def ladder_frames(w, n, seed):
    from random import Random

    rng = Random(seed)
    top, low = n - 1, 2 * w - 1
    yield {}, (top, top - 1, top)
    yield {top: 1, n + top: 0}, (top,)
    yield {low: 1, n + low: b"x"}, ()
    for k in range(37):
        yield {n + low: VALUES[k % len(VALUES)], 2 * n: k}, (() if k % 2 else (0, 0))
    yield {top: 0}, (top, low, top)
    yield {low: 0}, (top,)
    yield {w - 1: 6, top: 0, n + low: None}, (top, top - 1, low, top)

    for k in range(90):
        edits = {}
        for _ in range((0, 1, 2, 5, w)[k % 5]):
            edits[rng.randrange(2 * n + 1)] = rng.choice(VALUES)
        if k % 4 == 0:
            edits[rng.randrange(w)] = rng.randrange(6)
            edits[top] = rng.randrange(6)
            edits[low] = rng.randrange(6)
        queries = (top, rng.randrange(n), low, rng.randrange(n), top)
        yield edits, (() if k % 6 == 0 else queries)
    yield {}, tuple(reversed(range(n)))


def constant(q, read, ask):
    return None if q == 0 else ask(q - 1)


def moving(q, read, ask):
    # Any particular descent stops after at most 23 positive questions.
    # The union of observed dependencies can contain a much longer chain.
    if q == 0:
        return read(0)
    if q == 1 or q % 23 == ask(0):
        return read(q)
    return ask(q - 1)


def moving_frames():
    yield {0: 0, 46: 1}, (68, 45, 68)
    for k in range(46):
        phase = (k * 5) % 23
        yield {0: phase}, (68, 46, 45, 23, 22, 0, 68)
        yield {phase + 46: VALUES[k % len(VALUES)], phase + 23: -k}, ()
        yield {1: k}, (45, 68, 22, 68)
    yield {0: 0}, tuple(reversed(range(69)))


def samples():
    yield "empty", (), 0, Switch(), [({}, ()), ({}, ())]
    yield "switch", (0, None, None, "fallback", 0), 7, Switch(), list(switches())
    yield "constant", (), 24, constant, [({}, ()), ({}, (23, 23, 0)), ({}, (12, 3))]
    yield "moving", (0,) + (None,) * 68, 69, moving, list(moving_frames())
    for depth in (3, 4, 6, 9, 12, 16, 19, 23, 24):
        w = 2 + depth % 5
        program = Ladder(w, depth)
        n = program.count
        start = (0,) * n + (None,) * (n + 1)
        yield f"depth-{depth}", start, n, program, list(ladder_frames(w, n, 1903 + depth))


class Plain:
    """No memo or dependency tracking. Recursively evaluate every occurrence."""
    def __init__(self, compute, read):
        self.compute, self.read = compute, read

    def ask(self, q):
        return self.compute(q, self.read, self.ask)


def compare(where, answer, expected):
    if type(answer) is not tuple or len(answer) != len(expected):
        raise AssertionError((where, "expected a plain tuple of length", len(expected)))
    for i, (actual, wanted) in enumerate(zip(answer, expected)):
        if not same(actual, wanted):
            raise AssertionError((where, "answer slot", i, "expected", wanted, "got", actual))


def check(make):
    """Check two interleaved engines per case. Return frame and answer counts."""
    calls = answers = 0
    for label, initial, count, compute, frames in samples():
        engines = [make(initial, count, compute) for _ in range(2)]
        states = [list(initial), list(initial)]
        views = [Plain(compute, state.__getitem__) for state in states]
        held, edits = [], {}
        for step, pair in enumerate(zip(frames, reversed(frames))):
            for j, (changes, requests) in enumerate(pair):
                where = label, j, step
                for slot, value in changes.items():
                    states[j][slot] = value
                expected = tuple(views[j].ask(q) for q in requests)
                edits.clear()
                edits.update(changes)
                answer = engines[j].apply(edits, requests)
                if len(edits) != len(changes) or any(
                        k is not a or v is not b
                        for (k, v), (a, b) in zip(edits.items(), changes.items())):
                    raise AssertionError((where, "mutated edits"))
                edits.clear()  # Reuse the same mapping across both engines.
                compare(where, answer, expected)
                held.append((where, answer, expected))
                calls += 1
                answers += len(requests)
        del engines
        for saved in held:
            compare(*saved)
    return calls, answers


class FrameMemo:
    def __init__(self, initial, count, compute):
        self.slots, self.compute = list(initial), compute
        self.memo = {}

    def apply(self, edits, requests):
        for k, value in edits.items():
            self.slots[k] = value
        self.memo.clear()
        return tuple(self.ask(q) for q in requests)

    def ask(self, q):
        if q not in self.memo:
            self.memo[q] = self.compute(q, self.slots.__getitem__, self.ask)
        return self.memo[q]


class Stale(FrameMemo):
    """Deliberate error. Keep obsolete input reads when a recomputation ties."""
    def __init__(self, *args):
        super().__init__(*args)
        self.dirty = set()

    def apply(self, edits, requests):
        for k, value in edits.items():
            self.slots[k] = value
        for q, (_, deps) in self.memo.items():
            if not deps.isdisjoint(edits):
                self.dirty.add(q)
        for q in requests:
            if q not in self.memo or q in self.dirty:
                deps = set()

                def read(i):
                    deps.add(i)
                    return self.slots[i]

                value = Plain(self.compute, read).ask(q)
                if q not in self.memo or not same(self.memo[q][0], value):
                    self.memo[q] = value, deps
                self.dirty.discard(q)
        return tuple(self.memo[q][0] for q in requests)


def main():
    import argparse
    import importlib.util
    from pathlib import Path
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", help="trusted Python file defining make")
    path = parser.parse_args().path
    if path is None:
        make = FrameMemo
        try:
            check(Stale)
        except AssertionError as error:
            if error.args[0][0] != ("switch", 0, 2):
                raise
            print("Detected the stale branch on frame 2.")
        else:
            raise AssertionError("the defective engine passed")
    else:
        spec = importlib.util.spec_from_file_location("_review_target", path.resolve(strict=True))
        if path.suffix != ".py" or spec is None or spec.loader is None:
            parser.error("supply a trusted .py file")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        make = module.make
    frames, answers = check(make)
    print(f"Verified {frames:,} frames and {answers:,} ordered scalar answers.")


if __name__ == "__main__":
    main()
