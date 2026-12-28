"""Independent full evaluations and a finite check of the online bound."""

from itertools import product
from random import Random

from experiment import Pipeline, Stage, buy_now, compare, examples


def oracle(values, stages):
    """Gather by destination, without a delta map or cached intermediate rows."""
    values = tuple(values)
    rows = [values]
    for stage in stages:
        values = tuple(
            stage.finish(j, sum(values[i] * w for i, t, w in stage.links if t == j))
            for j in range(stage.width)
        )
        rows.append(values)
    return rows


def run(source, stages, changes):
    engines = [Pipeline(source, stages, mode) for mode in ("online", "direct", "eager")]
    raw = list(source)
    previous = oracle(raw, stages)
    alternatives = {}
    saved = []
    for frame in ({}, *changes):
        for i, x in frame.items():
            raw[i] = x
        current = oracle(raw, stages)
        expected = current[-1]
        # Recover the clairvoyant bill solely from consecutive full rows.
        for spec, before, after in zip(stages, previous, current):
            dirty = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
            if not dirty:
                continue
            n, e = len(before), len(spec.links)
            affected = sum(i in dirty for i, _, _ in spec.links)
            bill = alternatives.setdefault((n, id(spec.links)), [0, 2*n + 4*e])
            bill[0] += 1 + e
            bill[1] += 1 + min(e, len(dirty) + affected)
        previous = current
        edits = frame.copy()
        for engine in engines:
            got = engine.apply(edits)
            assert edits == frame and got == expected == engine.value()
            assert type(got) is tuple and all(type(x) is int for x in got)
            saved.append((got, expected))
        edits.clear()
        engines.reverse()
    for got, expected in saved:
        assert got == expected
    reports = [engine.report() for engine in engines]
    optimum = sum(min(bill) for bill in alternatives.values())
    assert all(s["optimal"] == optimum for s in reports)
    for field in ("waves", "active", "touched", "calls", "propagated", "optimal", "copied"):
        assert len({s[field] for s in reports}) == 1
    for engine in engines:
        for layout in engine.routes:
            if layout.policy != "online":
                continue
            s = layout.stats
            direct = s["waves"] * (len(layout.links) + 1)
            layout_optimum = direct - max(0, s["opportunity"] - layout.price)
            charge = sum(s[k] for k in ("waves", "scanned", "listed", "list_reads",
                                          "choices", "tallies", "degrees"))
            charge += s["indexes"] * layout.price
            assert charge <= 2 * layout_optimum
            assert s["indexes"] in (0, 1)


def stress(seed):
    rng = Random(seed)
    for _ in range(24):
        n = rng.randrange(1, 11)
        source = tuple(rng.randrange(-20, 20) for _ in range(n))
        width = n
        layers = []
        for _layer in range(rng.randrange(1, 7)):
            target = rng.randrange(1, 12)
            edges = tuple((rng.randrange(width), rng.randrange(target), rng.randrange(-4, 5))
                          for _ in range(rng.randrange(40)))
            layers.append(Stage(target, edges, lambda i, x: (x + i) % 11 - 5))
            width = target
        changes = [{rng.randrange(n): rng.randrange(-20, 20)
                    for _ in range(rng.randrange(n+1))} for _ in range(32)]
        run(source, layers, changes)


def bound():
    # Each triple is direct cost, indexed cost and a known common lower bound.
    kinds = ((1, 2, 1), (4, 1, 0), (5, 4, 3), (5, 8, 2), (9, 1, 1), (8, 3, 2))
    trials = 0
    for trace in product(kinds, repeat=4):
        for price in range(1, 13):
            debt = paid = 0
            bought = False
            for d, p, floor in trace:
                common = min(d, p)
                if not bought and buy_now(debt, d, floor, price):
                    paid += price
                    bought = True
                if bought:
                    paid += common + floor  # Worst allowed hot decision charge.
                else:
                    paid += d + common      # Worst allowed pre-purchase charge.
                    debt += d - common
            # Enumerate all purchase positions and never buying.
            optimum = min(sum(d for d, p, f in trace[:i])
                          + (price if i < len(trace) else 0)
                          + sum(min(d, p) for d, p, f in trace[i:])
                          for i in range(len(trace)+1))
            assert paid <= 2 * optimum
            trials += 1
    print(trials, "online cost traces passed")


def corners():
    run((), (), [{}])
    run((3, 4), (), [{0: -2}])
    links = ((0, 0, 1), (0, 0, -1), (1, 0, 1), (1, 1, -2))
    alias = Stage(3, links, lambda i, x: x)
    run((10**40, -5), (alias, alias, alias), [{1: i} for i in range(30)])
    engine = Pipeline((2, 4), (alias, alias, alias))
    assert len(engine.routes) == 2  # Shared links, two input widths.
    copy = Stage(3, tuple(list(links)), alias.finish)
    assert len(Pipeline((2, 4, 6), (alias, copy)).routes) == 2
    run((3, 4), (Stage(0, (), lambda i, x: x),), [{1: 7}])

    # Omitting the floor buys an index on a final dense edit and violates 2x.
    n = 11
    spec = Stage(n, tuple((i, i, 1) for i in range(n)), lambda i, x: x)
    frames = [{0: x} for x in range(1, 7)] + [dict.fromkeys(range(10), 30)]
    direct, _, online = compare((0,) * n, (spec,), frames)
    assert online["indexes"] == 0 and online["charge"] == 107
    assert 6 * (n-2) + (n+1) >= 6*n
    unguarded = 6 * (n+3) + 6*n + (n+1) + n
    assert unguarded == 173 and 2 * direct["charge"] == 168

    # A purchased directory can be bypassed, then used again.
    links = tuple((i, i, 1) for i in range(20))
    stages = (Stage(20, links, lambda i, x: x),)
    frames = [{0: x} for x in range(1, 10)]
    frames += [dict.fromkeys(range(20), 10), dict.fromkeys(range(12), 11), {0: -2}]
    _, _, online = compare((0,) * 20, stages, frames)
    assert online["indexes"] == 1
    assert online["scanned"] == 8 * 20 and online["listed"] == 4


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks need assertions")
    bound()
    corners()
    for seed in (1, 2):
        stress(seed)
    for name, source, stages, frames in examples():
        direct, eager, adaptive = compare(source, stages, frames)
        assert adaptive["charge"] <= 2 * min(direct["charge"], eager["charge"])
    print("Pipeline examples, cancellations, snapshots and randomized traces passed.")
