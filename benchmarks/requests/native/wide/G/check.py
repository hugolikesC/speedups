"""Self-test the audit against plain recursion and deliberately faulty variants."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def _scalar(v):
    if type(v) is int:
        if abs(v) > 10**18:
            raise ValueError
    elif v is not None and type(v) is not str and type(v) is not bytes:
        raise TypeError


def _index(i, n):
    if type(i) is not int:
        raise TypeError
    if i < 0 or i >= n:
        raise IndexError


class Direct:
    """Checked recursive control. Even siblings recompute their shared children."""

    limit = 24

    def __init__(self, initial, count, compute):
        if type(initial) is not tuple or type(count) is not int or not callable(compute):
            raise TypeError
        if count < 0:
            raise ValueError
        for v in initial:
            _scalar(v)
        self.data, self.count, self.compute = list(initial), count, compute
        self.busy = False

    def clear(self):
        if self.busy:
            raise RuntimeError

    def read(self, i):
        _index(i, len(self.data))
        return self.data[i]

    def edge(self, p, q):
        if p >= q:
            raise ValueError

    def visit(self, q, depth):
        if depth > self.limit:
            raise ValueError

        def ask(p):
            _index(p, self.count)
            self.edge(p, q)
            return self.visit(p, depth+1)

        value = self.compute(q, self.read, ask)
        _scalar(value)
        return value

    def apply(self, edits, requests):
        if self.busy:
            raise RuntimeError
        if type(edits) is not dict or type(requests) is not tuple:
            raise TypeError
        for i, v in edits.items():
            _index(i, len(self.data))
            _scalar(v)
        for q in requests:
            _index(q, self.count)
        for i, v in edits.items():
            self.data[i] = v
        self.busy = True
        try:
            return tuple(self.visit(q, 1) for q in requests)
        finally:
            self.busy = False


def _broken(apply):
    return type("Fault", (Direct,), {"apply": apply})


def _structure(a):
    # Independently weight all 2,048 leaves, including negative contributions.
    inputs = [0] * 16384
    plain = weighted = 0
    for i in range(2048):
        value = (17*i + 3) % 19 - 9
        inputs[i if i < 1024 else i + 14336] = value
        plain += value
        weighted += value << (i ^ 1024).bit_count()
    trees = a._Page(inputs, len(inputs), a._trees)
    if trees.visit(16383) != (2*plain + weighted, 13) or len(trees.memo) != 6144:
        raise AssertionError("shared reductions")
    weave = a._Page([0]*16200, 16200, a._Weave())
    for root in range(16192, 16200):
        if weave.visit(root)[1] != 24:
            raise AssertionError("shared root height")
    if sorted(h for _, h in weave.memo.values()) != [1+i//8 for i in range(192)]:
        raise AssertionError("shared levels")
    for gate in (0, 1):
        data = [0] * 16385
        data[65] = gate
        path = a._Page(data, 16385, a._path)
        heights = tuple(path.visit(i)[1] for i in a.NODES[:25])
        if heights != (1,) + tuple(range(1, 23)) + ((23, 24) if gate else (1, 2)):
            raise AssertionError("gate heights")


def _faults(a):
    # Each fault is exercised against just the relevant group.
    shared = []

    def singleton(initial, count, compute):
        if not shared:
            shared.append(Direct(initial, count, compute))
        return shared[0]

    yield a._switches, singleton, "factory reused an engine"

    def skip(s, edits, requests):
        return Direct.apply(s, edits, requests) if requests else ()

    yield a._switches, _broken(skip), "switch frame 9 answer"

    def undo_equal(s, edits, requests):
        old = s.data.copy()
        before = Direct.apply(s, {}, requests)
        after = Direct.apply(s, edits, requests)
        if requests and all(type(x) is type(y) and x == y for x, y in zip(before, after)):
            s.data = old
        return after

    yield a._switches, _broken(undo_equal), "switch frame 3 answer"

    def forget(s, edits, requests):
        if not hasattr(s, "saved"):
            s.saved, s.frame = {}, 0
        s.frame += 1
        actual = Direct.apply(s, edits, requests)
        result = []
        for q, value in zip(requests, actual):
            time, previous = s.saved.get(q, (s.frame, None))
            result.append(previous if s.frame - time > 12 else value)
            s.saved[q] = s.frame, value
        return tuple(result)

    yield a._switches, _broken(forget), "switch frame 25 answer"

    def mutate(s, edits, requests):
        results = Direct.apply(s, edits, requests)
        edits.clear()
        return results

    yield a._switches, _broken(mutate), "changed edits"
    yield a._switches, _broken(lambda s, e, r: Direct.apply(s, e, tuple(sorted(r)))), "switch frame 3 answer"
    yield a._switches, _broken(lambda s, e, r: Direct.apply(s, e, tuple(dict.fromkeys(r)))), "wrong result count"
    yield a._switches, _broken(lambda s, e, r: list(Direct.apply(s, e, r))), "expected a plain tuple"
    yield a._collisions, _broken(lambda s, e, r: tuple(map(bool, Direct.apply(s, e, r)))), "expected 0, got False"

    class Reset(Direct):
        def clear(self):
            self.data[:] = [0] * len(self.data)

    yield a._switches, Reset, "sibling frame 2 answer"

    def cancel(s, edits, requests):
        active = {}
        for i, v in edits.items():
            bit = i % 1024
            if bit in active:
                del active[bit]
            else:
                active[bit] = i, v
        return Direct.apply(s, dict(active.values()), requests)

    yield a._collisions, _broken(cancel), "fold frame 50 answer"

    class Alias(Direct):
        def read(self, i):
            return super().read(i % 1024)

    yield a._collisions, Alias, "fold frame 3 answer"
    yield a._spans, Alias, "span 1025 frame"

    class Shallow(Direct):
        def apply(self, edits, requests):
            if not hasattr(self, "saved"):
                self.saved = {}
            for i in edits:
                self.saved.pop(i, None)
            return super().apply(edits, requests)

        def visit(self, q, depth):
            if q not in self.saved:
                self.saved[q] = super().visit(q, depth)
            return self.saved[q]

    yield a._shared, Shallow, "weave frame 3 answer"

    class SmallFan(Direct):
        def __init__(self, *args):
            super().__init__(*args)
            self.children = {}

        def visit(self, q, depth):
            self.children[q] = 0
            return super().visit(q, depth)

        def edge(self, p, q):
            super().edge(p, q)
            self.children[q] += 1
            if self.children[q] > 1024:
                raise ValueError

    yield a._occupancy, SmallFan, "trees frame 3 raised ValueError"

    class Blind(Direct):
        def apply(self, edits, requests):
            self.memo = {}
            return super().apply(edits, requests)

        def visit(self, q, depth):
            if q not in self.memo:
                self.memo[q] = super().visit(q, depth)
            return self.memo[q]

    yield a._depth, Blind, "height compute_errors 4 missing ValueError"
    yield a._depth, type("Short", (Direct,), {"limit": 23}), "height frame 1 raised ValueError"
    yield a._depth, type("Long", (Direct,), {"limit": 25}), "height compute_errors 0 missing ValueError"

    class NeverShrink(Direct):
        def __init__(self, *args):
            super().__init__(*args)
            self.path, self.heights = [], {}

        def visit(self, q, depth):
            if depth - 1 + self.heights.get(q, 1) > self.limit:
                raise ValueError
            self.path.append(q)
            for i, p in enumerate(self.path):
                self.heights[p] = max(depth-i, self.heights.get(p, 0))
            try:
                return super().visit(q, depth)
            finally:
                self.path.pop()

    yield a._depth, NeverShrink, "height frame 2 raised ValueError"

    class Unordered(Direct):
        def edge(self, p, q):
            if p == q:
                raise ValueError

    yield a._checked, Unordered, "checked compute_errors 5 missing ValueError"

    def early(s, edits, requests):
        if type(edits) is dict:
            for i, v in edits.items():
                _index(i, len(s.data))
                _scalar(v)
                s.data[i] = v
        return Direct.apply(s, edits, requests)

    yield a._checked, _broken(early), "checked frame 4 answer"

    def mutate_bad(s, edits, requests):
        try:
            return Direct.apply(s, edits, requests)
        except TypeError:
            edits.clear()
            raise

    yield a._checked, _broken(mutate_bad), "changed edits"

    def rollback(s, edits, requests):
        before = s.data.copy()
        try:
            return Direct.apply(s, edits, requests)
        except Exception:
            s.data = before
            raise

    yield a._checked, _broken(rollback), "checked frame 40 answer"
    yield a._checked, type("Reenter", (Direct,), {"clear": lambda s: None}), "missing RuntimeError"

    held = []

    def leak(initial, count, compute):
        held.append(compute)
        return Direct(initial, count, compute)

    yield a._lifetimes, leak, "retained callable"

    if a._refcounted():
        def save_batch(s, edits, requests):
            if not hasattr(s, "first"):
                s.first = edits, requests
            return Direct.apply(s, edits, requests)

        yield a._lifetimes, _broken(save_batch), "retained a prior caller frame"


def main():
    spec = spec_from_file_location("wide_audit", Path(__file__).with_name("audit.py"))
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    _structure(audit)
    counts = audit.exercise(Direct)
    expected = dict(frames=1070, empty=497, answers=2812, max_depth=24, clears=50,
                    construction_errors=10, batch_errors=21, compute_errors=41,
                    lifetime_checks=2)
    if counts != expected or any(type(n) is not int for n in counts.values()):
        raise AssertionError(f"unexpected counts {counts}")
    detected = 0
    for group, make, why in _faults(audit):
        try:
            run = audit._Run(make)
            group(run)
            run.finish()
        except AssertionError as exc:
            if why not in str(exc):
                raise AssertionError(f"expected {why!r}, got {exc!r}") from exc
            detected += 1
        else:
            raise AssertionError(f"undetected fault {why!r}")
    print("PASS", counts, f"{detected} faulty variants rejected")


if __name__ == "__main__":
    main()
