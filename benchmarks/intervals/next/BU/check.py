"""Differential and structural checks. Pass the reference interval.py path."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


MAX = 2**63 - 1


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def _denied(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __lt__ = __bool__ = __iter__ = __setattr__ = _denied


ZERO = Box((0, 0, 0))


class Fold:
    """Observe work. Returned values depend only on the callback inputs."""

    def __init__(self):
        self.reads = self.joins = 0

    def scan(self, piece, offset, state):
        assert type(piece) is tuple and piece
        self.reads += len(piece)
        total = moment = 0
        for j, item in enumerate(piece):
            steps, adjustment = item.value
            weight = (offset + j + 1) * (state + 2) + adjustment
            total += weight
            moment += j * weight
            state = steps[state]
        return state, Box((len(piece), total, moment))

    def join(self, a, b):
        self.joins += 1
        n, x, p = a.value
        m, y, q = b.value
        return Box((n + m, x + y, p + q + n * y))


def inspect_reply(reply):
    assert type(reply) is tuple and len(reply) == 2
    state, value = reply
    assert type(state) is int and type(value) is Box
    assert type(value.value) is tuple and all(type(v) is int for v in value.value)
    return state, value.value


def literal(data, positions, state):
    weights = []
    for pos in positions:
        steps, adjust = data[pos].value
        weights.append((state + 2) * (pos + 1) + adjust)
        state = steps[state]
    return state, (len(weights), sum(weights), sum(j * w for j, w in enumerate(weights)))


def engines(base, data, width, states):
    a, b = Fold(), Fold()
    reference = base(data, a.scan, a.join, ZERO, width=width, states=states)
    trial = make(base, data, b.scan, b.join, ZERO, width=width, states=states)
    return reference, trial, a, b


def random_trace(base, seed, n, width, states):
    draw = Random(seed).random

    def pick(k):
        return int(draw() * k)

    def item():
        return Box((tuple(pick(states) for _ in range(states)), pick(41) - 20))

    data = [item() for _ in range(n)]
    reference, trial, _, _ = engines(base, tuple(data), width, states)
    saved = []
    for t in range(210):
        op, state = pick(10), pick(states)
        if t in (0, 1, 2) or op < 4 or not n:
            a, b = sorted((pick(n + 1), pick(n + 1))) if t > 2 else (0, n)
            expect = literal(data, range(a, b), state)
            for instance in (trial, reference):
                reply = instance.query(a, b, state)
                assert inspect_reply(reply) == expect
                if a == b:
                    assert reply[1] is ZERO
            saved.append((trial.query(a, b, state), expect))
        elif op < 8:
            i, count = pick(n), pick(3 * states + 2)
            expect = literal(data, [i] * count, state)
            for instance in (trial, reference):
                reply = instance.repeat(i, count, state)
                assert inspect_reply(reply) == expect
                if not count:
                    assert reply[1] is ZERO
            saved.append((trial.repeat(i, count, state), expect))
        elif op == 8:
            edits = [(pick(n), item()) for _ in range(pick(6))]
            j = pick(n)
            edits.extend(((j, item()), (j, data[j]), (j, item())))
            for instance in (reference, trial):
                assert instance.replace(tuple(edits)) is None
                assert instance.replace(()) is None
            for pos, value in edits:
                data[pos] = value
        else:
            assert trial.clear() is None and reference.clear() is None
    return saved


def graph_checks(base):
    # Merge two tails into a cycle, interrupt arrivals at every distance.
    data = (Box(((1, 2, 3, 4, 2, 1, 5, 7), -3)),)
    a, b, _, _ = engines(base, data, 3, 8)
    for s in (0, 6, 3, 1, 4, 2, 7, 5):
        for n in (MAX, MAX - 37, 2**40, 0, *range(1, 24)):
            expected = inspect_reply(a.repeat(0, n, s))
            if n <= 24:
                assert expected == literal(data, [0] * n, s)
            assert inspect_reply(b.repeat(0, n, s)) == expected
    for engine in (a, b):
        assert engine.replace(((0, data[0]), (0, Box(((0,) * 8, 4))))) is None
    assert inspect_reply(a.repeat(0, MAX, 5)) == inspect_reply(b.repeat(0, MAX, 5))

    # None is a legal contribution and a legal identity.
    null = make(base, (None,), lambda p, o, s: (s, None), lambda a, b: None, None)
    assert null.repeat(0, MAX) == (0, None)
    assert null.query(0, 1) == (0, None)


def demonstrate(base):
    states = 37
    cycle = tuple((s + 1) % states for s in range(states))
    a, b, old, new = engines(base, (Box((cycle, -11)),), 4, states)
    for i in range(2 * states):
        n, s = MAX - 17 * (i % states), i % states
        assert inspect_reply(a.repeat(0, n, s)) == inspect_reply(b.repeat(0, n, s))
        if i + 1 in (1, states, 2 * states):
            print("cycle", i + 1, "requests, reads and joins, original",
                  old.reads, old.joins, "candidate", new.reads, new.joins)

    # A single lap with no reuse pays for every suffix to the anchor.
    cycle = tuple((s + 1) % 64 for s in range(64))
    a, b, old, new = engines(base, (Box((cycle, -11)),), 4, 64)
    assert inspect_reply(a.repeat(0, 64)) == inspect_reply(b.repeat(0, 64))
    print("one lap, reads and joins, original", old.reads, old.joins,
          "candidate", new.reads, new.joins)

    # Adverse round-robin pressure on the per-position caches.
    data = tuple(Box(((0,), -i)) for i in range(129))
    a, b, old, new = engines(base, data, 4, 1)
    for _ in range(2):
        for i in range(len(data)):
            assert inspect_reply(a.repeat(i, 1)) == inspect_reply(b.repeat(i, 1))
    print("rotation 258 requests, reads, original", old.reads, "candidate", new.reads)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    saved = []
    for seed in (1, 2):
        for args in ((0, 1, 1), (7, 32, 3), (25, 1, 1), (67, 5, 19), (91, 8, 7)):
            saved.extend(random_trace(base, seed, *args))
    graph_checks(base)
    demonstrate(base)
    assert all(inspect_reply(reply) == expected for reply, expected in saved)
    print("Passed with", len(saved), "retained answers")


if __name__ == "__main__":
    main(sys.argv[1])
