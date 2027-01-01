"""Differential checks and callback counts. Pass the trusted interval.py path."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from candidate import _certify, _lookup, make


class Box:
    """Unhashable, immutable data and contributions with no comparisons."""

    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __setattr__ = __delattr__ = __bool__ = __repr__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = forbidden


def first_peak(piece, offset, state):
    # Ties retain the first event. Its absolute offset is observable.
    winner = max(range(len(piece)), key=lambda i: piece[i].payload)
    return state, Box((piece[winner].payload, offset + winner))


def prefer(a, b):
    if a.payload is None:
        return b
    if b.payload is None or a.payload[0] >= b.payload[0]:
        return a
    return b


def transform(states):
    # Compose ordered affine maps of a small integer dial.
    def scan(piece, offset, state):
        a, b = 1, 0
        for pos, token in enumerate(piece, offset):
            x = token.payload
            scale = 2 + (x + state) % 7
            a, b = a * scale % 251, (b * scale + pos - state) % 251
            state = (3 * state + x + pos) % states
        return state, Box((a, b))

    def join(left, right):
        a, b = left.payload
        c, d = right.payload
        return Box((a * c % 251, (b * c + d) % 251))

    return scan, join, Box((1, 0))


def unpack(result):
    assert type(result) is tuple and len(result) == 2
    q, answer = result
    assert type(q) is int and type(answer) is Box
    data = answer.payload
    assert data is None or (type(data) is tuple and all(type(x) is int for x in data))
    return q, data


class Count:
    def __init__(self, methods):
        self.visit, self.combine, self.unit = methods
        self.calls = self.positions = self.joins = 0

    def scan(self, piece, offset, state):
        assert type(piece) is tuple and piece
        self.calls += 1
        self.positions += len(piece)
        return self.visit(piece, offset, state)

    def join(self, a, b):
        self.joins += 1
        return self.combine(a, b)

    def totals(self):
        return self.calls, self.positions, self.joins


class Replay:
    def __init__(self, base, items, methods, width, states=1):
        self.data = list(items)
        self.scan, self.join, self.unit = methods
        self.states = states
        self.counts = Count(methods), Count(methods)
        a, b = self.counts
        self.views = (base(items, a.scan, a.join, a.unit, width=width, states=states),
                      make(base, items, b.scan, b.join, b.unit, width=width, states=states))
        self.saved = []

    def repeat_oracle(self, index, count, q):
        # Independent dense state tables composed from the low bits upward.
        total = self.unit
        row = [self.scan((self.data[index],), index, s) for s in range(self.states)]
        while count:
            if count & 1:
                q, part = row[q]
                total = self.join(total, part)
            count >>= 1
            if count:
                row = [(row[r][0], self.join(x, row[r][1])) for r, x in row]
        return q, total

    def call(self, op, *args):
        if op == "replace":
            for i, item in args[0]:
                self.data[i] = item
        if op in ("replace", "clear"):
            for view in self.views:
                result = getattr(view, op)(*args)
                assert result is None
            return
        if op == "query":
            lo, hi, q = args
            empty = lo == hi
            want = (q, self.unit) if empty else self.scan(tuple(self.data[lo:hi]), lo, q)
        else:
            empty = args[1] == 0
            want = self.repeat_oracle(*args)
        expected = unpack(want)
        for view in self.views:
            got = getattr(view, op)(*args)
            assert unpack(got) == expected
            if empty:
                assert got[1] is self.unit
            self.saved.append((got, expected))

    def finish(self):
        assert all(unpack(got) == expected for got, expected in self.saved)
        return len(self.saved) // 2


def windows(base, methods, label):
    rng = Random(1)
    data = tuple(Box(rng.randrange(7)) for _ in range(64))
    run = Replay(base, data, methods, 32)
    for start in range(32):
        for length in range(1, 33):
            run.call("query", start, start + length, 0)
    print(label, "reference and candidate (scans, positions, joins)",
          *(meter.totals() for meter in run.counts))
    for lo in range(32, 64):
        for hi in range(lo, 65):
            run.call("query", lo, hi, 0)
    run.call("replace", ((40, Box(99)), (40, Box(100))))
    run.call("query", 18, 50, 0)
    run.call("query", 33, 61, 0)
    run.call("clear")
    run.call("query", 12, 44, 0)
    return run.finish()


def mixed(base, methods, states, width):
    rng = Random(2)
    n = 107
    data = tuple(Box(rng.randrange(-8, 9)) for _ in range(n))
    run = Replay(base, data, methods, width, states)
    call = run.call
    for pair in ((0, n), (1, n - 2), (4, n), (2, n - 1), (n, n)):
        call("query", *pair, states - 1)
    for count in (0, 1, 7, 128, 2**63 - 1, 2**63 - 1):
        call("repeat", 19, count, states - 1)
    call("replace", ())
    call("replace", ((19, Box(-3)), (19, Box(17)), (n - 1, data[0])))
    call("repeat", 19, 2**63 - 1, states - 1)
    call("query", 0, n, 0)
    for step in range(130):
        if step in (51, 73):
            call("clear")
        elif step % 8 == 0:
            edits = tuple((rng.randrange(n), Box(rng.randrange(-5, 6)))
                          for _ in range(rng.randrange(12)))
            call("replace", edits)
        elif step % 4 == 1:
            call("repeat", rng.randrange(n), rng.randrange(300), rng.randrange(states))
        else:
            lo = rng.randrange(n + 1)
            call("query", lo, rng.randrange(lo, n + 1), rng.randrange(states))
    return run.finish()


def propagation(base, choice):
    items = tuple(Box(i) for i in range(512))
    edits = Replay(base, items, choice, 16)
    distant = Replay(base, items, transform(1), 16)
    for i in range(1, 34):
        edits.call("replace", ((0, Box(-i)),))
        edits.call("query", 0, len(items), 0)
        distant.call("replace", ((500, Box(i)),))
        distant.call("query", 4, 18, 0)
    print("Sparse edits", *(m.totals() for m in edits.counts))
    print("Distant edits", *(m.totals() for m in distant.counts))
    fixed = Replay(base, items, choice, 16)
    fixed.call("repeat", 13, 2**63 - 1, 0)
    print("Stable repetition", *(m.totals() for m in fixed.counts))

    # Keeping the same selected contribution does not imply a fixed state.
    def rotate(piece, offset, state):
        return first_peak(piece, offset, (state + len(piece)) % 3)

    changing = Replay(base, items, (rotate, prefer, Box(None)), 16, 3)
    for length in (2, 4, 5, 11, 1 << 60, 2**63 - 1):
        changing.call("repeat", 17, length, 1)
    return edits.finish() + distant.finish() + fixed.finish() + changing.finish()


def finite_tables():
    # Enumerate associative tables on three labels with fixed identity 0.
    values = [Box(i) for i in range(3)]
    laws = windows_checked = 0
    for a, b, c, d in product(range(3), repeat=4):
        m = ((0, 1, 2), (1, a, b), (2, c, d))
        if any(m[m[i][j]][k] != m[i][m[j][k]] for i, j, k in product(range(3), repeat=3)):
            continue
        laws += 1

        def join(x, y):
            return values[m[x.payload][y.payload]]

        for word in product(range(3), repeat=5):
            proof = _certify(((0, values[i]) for i in word), join)
            if proof is None:
                continue
            for lo in range(5):
                result = 0
                for end in range(lo, 5):
                    result = m[result][word[end]]
                    assert _lookup(proof, lo, end + 1)[1] is values[result]
                    windows_checked += 1
    print(laws, "associative tables and", windows_checked, "certified subranges checked")


def main(path):
    spec = spec_from_file_location("reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    choice = first_peak, prefer, Box(None)
    count = windows(base, choice, "Ordered selection")
    count += windows(base, transform(1), "Fresh affine products")
    count += propagation(base, choice)
    for width in (1, 16, 128):
        count += mixed(base, choice, 1, width)
        count += mixed(base, transform(1), 1, width)
        count += mixed(base, transform(5), 5, width)
    empty = Replay(base, (), choice, 4)
    empty.call("query", 0, 0, 0)
    empty.call("clear")
    count += empty.finish()
    print(count, "queries and repetitions verified for each evaluator")
    finite_tables()


if __name__ == "__main__":
    main(sys.argv[1])
