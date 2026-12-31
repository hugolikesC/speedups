"""Directed reachability with isolated vertices and repeated edges."""


def _pairs(n):
    return tuple((s, t) for s in range(n) for t in range(n))


def _chain(open_gate):
    # Even IDs form a chain. Odd IDs are isolated. Across the middle
    # there is always a reverse edge but only one version can go forward.
    def out(v):
        if v % 2:
            return ()
        if v == 2046:
            return (2044,) * 7 + ((2048,) if open_gate else ())
        onward = min(v + 2, 4094)
        return (onward,) * 7 + ((2046,) if v == 2048 else ())

    return tuple(out(v) for v in range(4095))


def _chain_queries():
    for i in range(39):
        a, b = 46 * i, 4094 - 42 * i
        yield a, b
        yield b, a
        yield a, 2046
        yield a, b - 1
        yield b, 4094
        yield a + 1, a + 1
    yield from (
        (2046, 2048), (2048, 2046), (2044, 2048),
        (2048, 2044), (2047, 2047), (2046, 2048),
    )


def _fan(parallel):
    # Each quartet contains a source, sink, ring vertex and isolate.
    # The hub and ring both reach the sinks, with no way back.
    feed = (4095,) * (2 if parallel else 1)
    sinks = tuple(range(1, 4000, 4)) * (12 if parallel else 1)

    def out(v):
        if v == 4095:
            return sinks
        if v >= 4000:
            return ()
        if v % 4 == 0:
            return feed
        if v % 4 == 2:
            return ((v + 4) % 4000, v - 1)
        return ()

    return tuple(out(v) for v in range(4096))


def _fan_queries():
    for i in range(40):
        source, sink = 92 * i, 3997 - 68 * i
        yield source, sink
        yield source, sink + 1
        yield source + 2, sink
        yield sink + 1, source + 2
        yield source, sink + 2
        yield 4095, sink + 1


def cases():
    """Yield small complete query grids followed by three controlled pairs."""
    for label, graph in (
        ("lone", ((),)),
        ("isolates", ((),) * 9),
        ("loops", ((0,) * 5, (), (2,) * 31, (), (4,) * 7)),
        ("last-exit", ((1,) * 37 + (2,), (1,), (3, 3), (), ())),
        ("back-link", ((1, 1), (0,), (3,) * 11 + (0,), (2,), ())),
        ("shared-sink", ((1, 2, 1, 2), (3, 3), (3,), (), ())),
    ):
        yield label, graph, _pairs(len(graph))

    ring = tuple(((i + 1) % 251, (i + 13) % 251) * 11 for i in range(251))
    graph = ring + ((),) * 258
    queries = tuple((i, 508 - i) for i in range(240))
    yield "isolated-targets", graph, queries
    yield "isolated-sources", graph, tuple((t, s) for s, t in queries)

    queries = tuple(_chain_queries())
    yield "gate-closed", _chain(False), queries
    yield "gate-open", _chain(True), queries

    queries = tuple(_fan_queries())
    yield "fan-simple", _fan(False), queries
    yield "fan-parallel", _fan(True), queries
