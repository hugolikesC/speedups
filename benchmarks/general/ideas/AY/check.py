"""Independent outputs, callback counts and cache bounds."""

from struct import unpack

from experiment import Direct, Prefix, Whole, examples, traces


def reference(app, raw, n):
    if app == "layout":
        return tuple(len(raw[:j].expandtabs(8)) for j in range(1, n + 1))
    if app == "raster":
        start, end, width = unpack("<iii", raw)
        return tuple((2 * ((width - x) * start + x * end) + width) // (2 * width)
                     for x in range(n))
    level, capacity, *week = map(int, raw.decode().split(","))
    result = []
    for delta in week * ((n + 6) // 7):
        level = max(0, min(level + delta, capacity))
        result.append(level)
    return tuple(result[:n])


def replay(app, prepare, step, requests, method, **options):
    plans = steps = 0

    def setup(raw):
        nonlocal plans
        plans += 1
        return prepare(raw)

    def emit(plan, i, last):
        nonlocal steps
        steps += 1
        return step(plan, i, last)

    engine = method(setup, emit, **options)
    saved = []
    for raw, n in requests:
        actual = engine(raw, n)
        expected = reference(app, raw, n)
        assert type(actual) is tuple and actual == expected
        assert (plans, steps) == (engine.work.plans, engine.work.steps)
        saved.append((actual, expected))
        if isinstance(engine, Prefix):
            q = engine.entries
            assert 0 <= engine.hot <= min(engine.protected, len(q))
            assert len(q) <= engine.capacity
            assert len({id(e.raw) for e in q}) == len(q)
            for e in q:
                assert len(e.raw) <= engine.byte_limit
                assert len(e.short) < len(e.longest) <= engine.limit
                assert e.short == e.longest[:len(e.short)]
                assert e.longest == reference(app, e.raw, len(e.longest))
    del engine
    assert all(actual == expected for actual, expected in saved)


def main():
    for app, make, prepare, step in examples():
        for _, requests in traces(make):
            for method in (Direct, Whole, Prefix):
                replay(app, prepare, step, requests, method)
        pool = [make(i) for i in range(7)]
        requests = [(pool[(j * j + j // 3) % 7], (j * 19) % 105) for j in range(200)]
        for cap, protected in ((1, 0), (2, 1), (4, 0), (5, 4)):
            replay(app, prepare, step, requests, Prefix, capacity=cap, protected=protected)
        replay(app, prepare, step, requests, Prefix, byte_limit=1)
        # Five active inputs fit despite a nominal two-slot trial reserve.
        cache = Prefix(prepare, step)
        for n in (6, 8, 6, 8):
            for raw in pool[:5]:
                assert cache(raw, n) == reference(app, raw, n)
        assert (cache.work.plans, cache.work.steps, cache.work.refs) == (5, 40, 70)
    print("OK")


if __name__ == "__main__":
    main()
