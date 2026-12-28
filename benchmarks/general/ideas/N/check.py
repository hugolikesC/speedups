"""Independent dense columns, callback counts and adversarial paths."""

from itertools import product
from operator import lt, le, gt, ge, eq, ne
from random import Random

from experiment import example, run


def _oracle(source, nodes, sinks):
    columns = [tuple(source)]
    states, costs = [], []
    for rule, state, parents in nodes:
        values = []
        total = 0
        for t in range(len(source)):
            state, value, cost = rule(state, *(columns[p][t] for p in parents))
            values.append(value)
            total += cost
        states.append(state)
        costs.append(total)
        columns.append(values)
    rows = tuple(tuple(columns[p][t] for p in sinks) for t in range(len(source)))
    return tuple(states), tuple(costs), rows


def _verify(source, nodes, sinks):
    expected = _oracle(source, nodes, sinks)
    calls = [0, 0]

    # Transparent test instrumentation. The rules never see these counters.
    def track(rule):
        def wrapped(state, *xs):
            calls[type(state) is not int] += 1
            return rule(state, *xs)
        return wrapped

    wrapped = tuple((track(rule), s, parents) for rule, s, parents in nodes)
    work = {}
    for method in ("direct", "memo", "fixed", "force", "jump"):
        calls[:] = [0, 0]
        actual, w = run(source, wrapped, sinks, method)
        assert type(actual) is tuple and actual == expected, (method, actual, expected)
        for row in (*actual[:2], *actual[2]):
            assert type(row) is tuple and all(type(x) is int for x in row)
        assert calls == [w.scalar, w.probes]
        assert w.scalar + w.fixed + w.jumped + w.hits == len(source)*len(nodes)
        assert w.outputs == len(source)*len(sinks)
        assert w.dense <= w.scalar + w.hits and w.short <= w.probes
        assert w.keys <= min(256*len(nodes), w.scalar)
        if method not in ("direct", "memo") and not w.declined:
            assert w.spans + w.merged == w.reads + w.scalar - w.dense
            assert w.peak <= w.spans
        work[method] = w
    return expected, work


def _applications():
    for name in ("dispatch", "lighting", "pagination", "sweep", "shuffled",
                 "oscillation", "noisy-head", "noisy-ends"):
        source, graph, sinks = example(name)
        (states, costs, rows), work = _verify(source, graph, sinks)
        if len(sinks) == 1:
            backlog = exposure = 0
            for incoming, (outgoing,) in zip(source, rows):
                backlog += 8*incoming - outgoing
                exposure += backlog
            assert sum(states) == backlog and sum(costs) == exposure
        elif name == "pagination":
            for i in range(8):
                closed = rows[-1][i] - 1
                assert closed == costs[2*i + 1]
                used, waste = states[2*i], costs[2*i]
                assert sum(source) == (94 + 9*i)*closed + used - waste
            assert all(max(row[:-1]) == row[-1] for row in rows)
        else:
            assert all(sum(row[:-1]) == row[-1] for row in rows)
            assert all(0 <= x <= 16383 for row in rows for x in row[:-1])
            assert sum(row[-1] for row in rows) == sum(costs[int(name == "oscillation"):])
        if name == "oscillation":
            assert work["jump"].dense == len(source)*(len(graph)-1)
            assert work["jump"].frontier == len(source)
        if name == "noisy-ends":
            assert work["jump"].declined and work["force"].jumped > 0


def _crossings():
    for op, speed, slope in product((lt, le, gt, ge, eq, ne), (-2, 0, 3), (-4, 0, 2)):
        def rule(s, x):
            y = 2*s - x if op(s, x) else 7 - 3*x
            if 0 < x and s:
                y = -y
            return s + speed, y, s - 5*x

        for off in (0, 1):
            start = 17 + 29*(speed - slope) + off
            _verify(tuple(start + t*slope for t in range(81)), ((rule, 17, (0,)),), (1, 0))

    # A changing first difference defeats the proposed state trajectory.
    integrate = ((lambda s, x: (s + x, s, x - s), 0, (0,)),)
    _, work = _verify(tuple(range(97)), integrate, (1,))
    assert work["jump"].jumped == 0 and work["jump"].short > 0


def _graphs():
    def bank(s, x):
        return min(9, max(-9, s + x)), x - s, 3*s - x

    def select(s, x, y):
        return (s + 2, x, -y) if x >= y else (0, y, s)

    def free(s):
        return s - 3, s, -s

    def mix(s, x, y, z):
        return x, x - 2*y + z, x - s

    graph = ((bank, -1, (0,)), (free, 3, ()), (select, 4, (2, 1)),
             (mix, -2, (1, 3, 1)), (bank, 9, (0,)))
    for n in range(6):
        for src in product((-1, 0, 1), repeat=n):
            _verify(src, graph, (4, 0, 3, 4))
    for n in (7, 8, 9, 47, 48, 49, 97):
        src = (10**40,) * n
        _verify(src, graph, ())
        _verify(src, (), (0, 0))
        _verify(src, ((free, 0, ()),), (1,))

    # Resume the tick loop with two live columns and a duplicate sink.
    toggle = (lambda s, x: (x - s, x - s, s), 0, (0,))
    hybrid = (toggle, (select, 1, (0, 1)), (mix, 2, (2, 1, 0)))
    _, work = _verify((1,)*128, hybrid, (1, 3, 0, 1))
    assert work["jump"].frontier == 256 and work["jump"].dense == 256
    autonomous = ((lambda s: (1 - s, s, -s), 0, ()), (bank, 5, (1,)))
    _, work = _verify((7,)*128, autonomous, (1, 2))
    assert work["jump"].reads == 0 and work["jump"].frontier == 128

    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(50):
            nodes = []
            for i in range(rng.randint(2, 10)):
                fn, arity = rng.choice(((bank, 1), (select, 2), (free, 0), (mix, 3)))
                parents = tuple(rng.randrange(i + 1) for _ in range(arity))
                nodes.append((fn, rng.randint(-9, 9), parents))
            sinks = tuple(rng.randrange(len(nodes) + 1) for _ in range(rng.randrange(6)))
            src = []
            for _ in range(4):
                v, d = rng.randint(-10, 10), rng.randint(-2, 2)
                src.extend(v + d*k for k in range(rng.randint(2, 43)))
            _verify(tuple(src), tuple(nodes), sinks)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    _applications()
    _crossings()
    _graphs()
    print("All application, signed guard, arbitrary graph and call-accounting checks passed.")
