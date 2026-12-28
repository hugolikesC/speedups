"""Check exact outputs, memory accounting and the per-node trace bound."""

from itertools import product
from random import Random

from experiment import Graph, Pipeline, scenarios


def application(name, raw):
    """Closed-form checks independent of graph construction."""
    if name in ("thrash", "late-reuse", "late-fold"):
        return ((raw[0] % 2 if name == "late-fold" else raw[0]) + 12,)
    pairs = []
    if name == "stock":
        for x in raw:
            demand = missed = fee = 0
            for weight, extra in zip(range(11, 3, -1), (2, 3, 2, 4, 3, 1, 2, 3)):
                demand += extra
                shortfall = max(0, demand - x // 12)
                fee += (shortfall - missed) * weight
                missed = shortfall
            pairs.append((max(0, x // 12 - demand), fee))
    elif name == "layout":
        for px in raw[:-1]:
            width = max(1, (min(px, raw[-1]) - 24) // 8)
            chars = (37, 83, 117, 49, 209, 71, 29, 34)
            line = (26, 16, 16, 20, 16, 16, 18, 20)
            height = 64 + sum(-(-c // width) * h for c, h in zip(chars, line))
            pairs.append((height, int(height > 500)))
    else:
        assert name == "palette"
        colors, lum = [], []
        for x in raw:
            position = (2 * (x // 4) * 510 + 63) // 126
            r, g, b = [(2 * max(0, 255 - abs(p - position)) ** 2 + 255) // 510
                       for p in (510, 255, 0)]
            colors.append(65536 * r + 256 * g + b)
            lum.append((r * 77 + g * 150 + b * 29) // 256)
        across = sum(abs(lum[i] - lum[i+1]) for i in range(47) if i % 8 < 7)
        down = sum(abs(a - b) for a, b in zip(lum, lum[8:]))
        return (across + down, *colors)
    return (sum(y for _, y in pairs),) + tuple(v for pair in pairs for v in pair)


def audit(g, frames, budget, limit=64, name=None):
    dirty = Pipeline(g, "dirty", audit=True)
    engines = [Pipeline(g, mode, cap, limit, audit=True)
               for mode, cap in (("regions", budget), ("regions", 0),
                                 ("open", budget), ("stages", budget))]
    # Each observed callback must match a strictly later dirty invocation
    # than the previous one charged to that same node.
    charged = [{} for _ in engines]
    last_change, last_args = {}, {}
    raw = [None] * g.sources
    for t, edits in enumerate(frames):
        assert len({a for a, _ in edits}) == len(edits)
        for a, value in edits:
            raw[a] = value
        full, changed = raw.copy(), {}
        for i, (op, deps) in enumerate(g.steps, g.sources):
            args = tuple(full[k] for k in deps)
            if args != last_args.get(i):
                last_args[i] = changed[i] = args
                last_change[i] = t
            full.append(g.ops[op](*args))
        expected = tuple(full[k] for k in g.outputs)
        if name:
            assert expected == application(name, raw)
        assert dirty.update(edits) == expected
        assert len(dirty.trace) == len(changed) and dict(dirty.trace) == changed
        for engine, previous in zip(engines, charged):
            result = engine.update(edits)
            assert result == expected and all(type(x) is int for x in result)
            for i, args in engine.trace:
                assert last_args[i] == args and last_change[i] > previous.get(i, -1)
                previous[i] = last_change[i]
            c = engine.cache
            assert c.used == sum(2 + len(k) + len(v) for k, v in c.table.items())
            assert 0 <= c.used <= c.peak <= c.budget
            assert not engine.queue and not any(engine.waiting)


def stale():
    g = Graph(2)
    identity = g.register(lambda x: x)
    parity = g.register(lambda x: x % 2)
    inc = g.register(lambda x: x + 1)
    for i in (0, 1):
        v = g.node(parity, g.node(identity, i))
        g.outputs += (g.node(inc, g.node(inc, v)),)
    frames = [((0, 0), (1, 1)), ((0, 1),), ((0, 3),)]
    audit(g, frames, 5)
    for mode, expected in (("dirty", [8, 4, 2]), ("regions", [8, 1, 4])):
        engine, counts = Pipeline(g, mode, 5), []
        for edits in frames:
            engine.update(edits)
            counts.append(engine.work["call"])
        assert counts == expected
    # Reversions, simultaneous edits, equal values and hash collisions.
    for pairs in product(((-1, -2), (-2, -1), (0, 0), (0, 1)), repeat=3):
        audit(g, [tuple(enumerate(pair)) for pair in pairs], 5)


def mixed_roots():
    # Different entry operations, shared internal shape, different exit order.
    g = Graph(3)
    roots = [g.node(g.register(abs), 0),
             g.node(g.register(lambda a, b: a + b), 1, 2)]
    neg = g.register(lambda a: -a)
    square = g.register(lambda a: a * a)
    diff = g.register(lambda a, b: a - b)
    x = [g.node(neg, r) for r in roots]
    y = [g.node(square, r) for r in roots]
    z = [g.node(diff, a, b) for a, b in zip(x, y)]
    g.outputs = (x[0], z[1], z[0], x[1], z[0], 0)
    frames = [((2, 3), (1, 2), (0, -5)), ((0, 4), (2, 2)), ((0, -5),)]
    audit(g, frames, 12)
    p = Pipeline(g, budget=12)
    assert p.update(frames[0]) == (-5, -30, -30, -5, -30, -5)
    assert p.work["hit"] == 1 and p.work["call"] == 5


def irregular():
    rng = Random(2)
    for run in range(48):
        g = Graph(5)
        ops = [g.register(f) for f in (abs, lambda x: x % 4, lambda x: 3 - x,
                                       lambda x, y: x - y, max)]
        tips = set()
        for i in range(5, 60):
            op = rng.choice(ops)
            inputs = tuple(rng.randrange(i) for _ in range(1 if op < 3 else 2))
            tips.difference_update(inputs)
            tips.add(g.node(op, *inputs))
        g.outputs = (0, *sorted(tips), 5, 0, 5)
        frames = [tuple((i, rng.randrange(-4, 5)) for i in range(5))]
        for _ in range(18):
            frames.append(tuple((i, rng.randrange(-4, 5))
                                for i in rng.sample(range(5), rng.randrange(6))))
        audit(g, frames, run % 21, (1, 2, 4, 7, 16, 64)[run % 6])


def long_chain():
    g = Graph(2)
    negate = g.register(lambda x: -x)
    for i in (0, 1):
        v = i
        for _ in range(135):
            v = g.node(negate, v)
        g.outputs += (v, v)
    frames = [((1, -2), (0, -1)), (), ((1, -1), (0, -2)), ((1, 2**63 - 1),)]
    for cap in (0, 4, 5, 10, 19):
        audit(g, frames, cap)


def main():
    for name, g, frames, budget in scenarios():
        audit(g, frames, budget, name=name)
    stale()
    mixed_roots()
    irregular()
    long_chain()
    print("All output, trace, eviction and budget checks passed.")


if __name__ == "__main__":
    main()
