"""Independent fused application controls and tests of dynamic subscriptions."""

from math import inf
from random import Random
from weakref import ref

from experiment import Pipeline, samples


def fused(name, v):
    """Rescan the application directly. Count natural item visits, not callbacks."""
    if name == "layout":
        heights, bottom = [], []
        for i in range(144):
            available = v[0] - 12 - 4 * (i % 4)
            lines = min(3, (v[1 + i] + available - 1) // available)
            heights.append(44 + 18 * lines)
            if i % 3 == 2:
                bottom.append((bottom[-1] if bottom else 0) + max(heights[-3:]) + 8)
        return tuple(heights + bottom), 144

    if name == "captions":
        result, visits = [], 0
        for lane in range(12):
            label = 0
            for i in range(132 + lane, -1, -12):
                visits += 1
                start = v[1 + i]
                if start <= v[0] < start + v[145 + i]:
                    label = v[289 + i]
                    break
            result.append(label)
        return tuple(result), visits

    cartons, routes = [], [0] * 12
    for i in range(144):
        lot = 1 + i % 4
        divisor = (6 + i % 19) * lot
        count = lot * max(0, -((v[i + 1] - v[0]) // divisor))
        cartons.append(count)
        routes[i // 12] += count * (2 + i % 5)
    bins = [(volume + 79) // 80 for volume in routes]
    return tuple(cartons + bins + [sum(bins)]), 144


def applications():
    for name, (initial, steps, changes, outputs) in samples():
        raw = list(initial)
        graph = Pipeline(initial, steps)
        answer, cold = fused(name, raw)
        assert graph.apply({}, outputs) == answer
        work = 0
        for edit in changes:
            for p, x in edit.items():
                raw[p] = x
            answer, reads = fused(name, raw)
            assert graph.apply(edit, outputs) == answer
            work += reads
        print(name, "fused item visits", cold, "+", work)


def audit(g):
    if g.users is None:
        assert g.retained() == (0, 0)
        return
    assert not any(g.pending)
    count = 0
    for p, fan in enumerate(g.users):
        count += len(fan.exact) + len(fan.ranges)
        for q in fan.exact:
            assert q > p and g.deps[q][p] == ()
        for q, edge in fan.ranges.items():
            assert q > p and g.deps[q][p] == edge
            assert -edge[0] <= g.v[p] <= edge[1]
            if fan.heaps:
                for key, heap in zip(edge, fan.heaps):
                    assert key == inf or (key, q) in heap
        if fan.heaps:
            assert sum(map(len, fan.heaps)) <= 4 * len(fan.ranges) + 8
        elif fan.indexed:
            assert len(fan.ranges) <= 1
    assert count == g.retained()[0]


def traps():
    # A branch switch may preserve its output while changing future dependencies.
    g = Pipeline((0, 5, 5), (lambda r: r.get(1 + int(r.ge(0, 1))),
                            lambda r: 3 * r.get(3)))
    g.work.clear()
    assert g.apply({0: 1}, (4, 3, 4)) == (15, 5, 15)
    assert g.apply({1: 7}, ()) == () and g.work["calls"] == 1
    assert g.apply({2: 9}, (4,)) == (27,)
    audit(g)

    # Reconvergence must not publish a transient total or run the join twice.
    g = Pipeline((2, 3), (lambda r: 1 + r.get(0), lambda r: 1 + r.get(1),
                          lambda r: r.get(2) + r.get(3), lambda r: 2 * r.get(4)))
    g.work.clear()
    assert g.apply({1: 2, 0: 3}, (5, 4)) == (14, 7)
    assert g.work["calls"] == 3 and g.work["offers"] == 4
    assert g.apply({0: 9, 1: 1}, (5,)) == (24,)
    audit(g)

    # Reinstall the same guard repeatedly before crossing it in both directions.
    g = Pipeline((1, 0), (lambda r: int(r.ge(1, 7)) if r.get(0) else 0,
                          lambda r: int(r.ge(1, 1000))))
    for _ in range(5):
        g.apply({0: 0}, ())
        g.apply({0: 1}, ())
    g.work.clear()
    assert g.apply({1: 7}, (2, 3)) == (1, 0)
    assert g.work["offers"] > 1 and g.work["calls"] == 1
    for _ in range(50):
        g.apply({0: 0}, ())
        g.apply({0: 1}, ())
        audit(g)
    assert g.work["rebuilds"] and g.apply({1: 6}, (2,)) == (0,)

    # A singleton intersection and negative floor buckets at both edges.
    g = Pipeline((-4,), (lambda r: int(r.ge(0, -4) and not r.ge(0, -3)),
                         lambda r: r.bucket(0, 3, -4)))
    for x in (-5, -4, -3, -1, -7, -10**400, 10**400, -4):
        assert g.apply({0: x}, (1, 2)) == (int(x == -4), (x + 4) // 3)
        audit(g)

    # No callback, edge diff or queue entry when 256 guards all still hold.
    g = Pipeline((5,), [lambda r, i=i: int(r.ge(0, i + 100)) for i in range(256)])
    g.work.clear()
    assert g.apply({0: 6}, (1, 256, 1)) == (0, 0, 0)
    assert g.work["visits"] == 1
    assert not any(g.work[k] for k in ("calls", "edge_checks", "queued"))


def recovery():
    # Two dense updates drop tracking. Empty batches do not spend the backoff.
    steps = [lambda r, k=k: int(r.ge(0, k)) for k in range(20, 36)]
    g = Pipeline((0,), steps, "adaptive")
    assert g.apply({0: 99}, (16, 1, 16)) == (1, 1, 1)
    assert g.apply({0: 0}, (16,)) == (0,)
    assert g.retained() == (0, 0)
    for x in (1, 2, 3, 4):
        g.apply({}, ())
        g.apply({0: x - 1}, ())
        g.apply({0: x}, ())
        assert (g.users is None) == (x < 4)
    audit(g)
    g.work.clear()
    assert g.apply({0: 5}, (3,)) == (0,) and not g.work["calls"]
    assert g.apply({0: 20}, (1, 2)) == (1, 0) and g.work["calls"] == 1

    # Exact subscriptions move even if all source values and all answers agree.
    g = Pipeline((1,) + (5,) * 32, [lambda r: r.get(r.get(0))] * 12)
    for source in range(2, 33):
        assert g.apply({0: source}, (33, 44)) == (5, 5)
        assert not g.users[source - 1].exact
        audit(g)
    assert g.apply({1: 77, 32: 99}, (33, 44)) == (99, 99)


def mixed(a, b, c, d, width):
    def stage(r):
        lo = r.bucket(a, 3, -4)
        if not r.ge(b, lo):
            return r.bucket(c, width, lo)
        if r.ge(b, lo + 4):
            return (r.get(d) - r.get(c)) // 3
        return r.get(d) if r.ge(a, 0) else 0
    return stage


def random_dags():
    for seed in range(8):
        rng = Random(seed)
        initial = tuple(range(-3, 4))
        stages = [mixed(*rng.choices(range(q), k=4), rng.randint(1, 7)) for q in range(7, 31)]
        engines = [Pipeline(initial, stages, mode)
                   for mode in ("direct", "readers", "test", "indexed", "adaptive")]
        saved = []
        for _ in range(80):
            edits = {rng.randrange(7): rng.randrange(-12, 13) for _ in range(rng.randrange(10))}
            requests = tuple(rng.choices(range(31), k=rng.randrange(12)))
            expected = engines[0].apply(edits, requests)
            for g in engines[1:]:
                changes = dict(reversed(edits.items()))
                answer = g.apply(changes, requests)
                assert answer == expected and g.v == engines[0].v and changes == edits
                saved.append((answer, expected))
                changes.clear()
                audit(g)
        weak = ref(g)
        del g, engines
        assert weak() is None
        assert all(got == expected for got, expected in saved)


if __name__ == "__main__":
    applications()
    traps()
    recovery()
    random_dags()
    print("All independent application, interval and graph checks passed.")
