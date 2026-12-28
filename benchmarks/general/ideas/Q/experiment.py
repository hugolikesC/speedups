"""Online choice of forward scans or reverse indexes in integer pipelines."""

from collections import Counter
from typing import Callable, NamedTuple


class Stage(NamedTuple):
    width: int
    links: tuple[tuple[int, int, int], ...]  # source, destination, signed multiplier
    finish: Callable[[int, int], int]        # destination, total -> output


def buy_now(debt, direct, floor, price):
    """The present saving is unknown, but cannot exceed direct - floor."""
    return debt + direct - floor >= price


class _Routes:
    """One set of static links can serve many layers, each with its own values."""

    def __init__(self, links, n, policy):
        self.links = links
        self.n = n
        self.policy = policy
        self.stats = Counter(layouts=1)
        self.price = 2 * n + 4 * len(links)
        self.debt = 0
        self.index = None
        if policy == "eager":
            self._buy()

    def _buy(self):
        lists = [[] for _ in range(self.n)]
        for link in self.links:
            lists[link[0]].append(link)
        self.index = lists
        self.stats.update(indexes=1, buckets=self.n, postings=len(self.links))

    def _route(self, changed):
        """Return (use reverse lists, collect the missed saving)."""
        s = self.stats
        s["choices"] += 1
        k, e = len(changed), len(self.links)
        if k == self.n or k >= e:
            return False, False
        if self.index is None:
            if not buy_now(self.debt, 1 + e, 1 + k, self.price):
                return False, True
            self._buy()
        # A directory need not be used when most of the links are active.
        s["degrees"] += k
        active = sum(len(self.index[i]) for i in changed)
        return k + active < e, False

    def scatter(self, changed):
        s = self.stats
        e, k = len(self.links), len(changed)
        reverse, meter = (False, False) if self.policy == "direct" else self._route(changed)
        delta = {}
        active = 0
        if reverse:
            for i, diff in changed.items():
                for _, dest, weight in self.index[i]:
                    delta[dest] = delta.get(dest, 0) + diff * weight
                    active += 1
            s.update(list_reads=k, listed=active)
        else:
            for i, dest, weight in self.links:
                diff = changed.get(i)
                if diff is not None:
                    delta[dest] = delta.get(dest, 0) + diff * weight
                    active += 1
            s["scanned"] += e
        # The active count is instrumentation except when collecting rent.
        missed = max(0, e - k - active)
        if meter:
            self.debt += missed
            s["tallies"] += active
        s.update(waves=1, active=active, touched=len(delta), opportunity=missed)
        return delta


class _Layer:
    def __init__(self, spec, previous, routes):
        self.spec = spec
        self.routes = routes
        self.total = [0] * spec.width
        for src, dest, weight in spec.links:
            self.total[dest] += previous[src] * weight
        self.values = [spec.finish(i, x) for i, x in enumerate(self.total)]
        routes.stats.update(setup_links=len(spec.links), setup_nodes=spec.width)

    def apply(self, changed):
        delta = self.routes.scatter(changed)
        s = self.routes.stats
        out = {}
        for dest, diff in delta.items():
            if diff:
                self.total[dest] += diff
                value = self.spec.finish(dest, self.total[dest])
                s["calls"] += 1
                change = value - self.values[dest]
                if change:
                    self.values[dest] = value
                    out[dest] = change
        s["propagated"] += len(out)
        return out


class Pipeline:
    """Maintain an ordered final tuple. Edits map source offsets to new integers."""

    def __init__(self, source, stages, policy="online"):
        if policy not in ("direct", "eager", "online"):
            raise ValueError(policy)
        self.source = list(source)
        self.layers = []
        routes = {}
        previous = self.source
        for spec in stages:
            # Each route keeps a strong reference, so these IDs stay distinct.
            key = len(previous), id(spec.links)
            route = routes.get(key)
            if route is None:
                route = routes[key] = _Routes(spec.links, len(previous), policy)
            layer = _Layer(spec, previous, route)
            self.layers.append(layer)
            previous = layer.values
        self.routes = tuple(routes.values())
        self.last = tuple(previous)
        self.stats = Counter(source_slots=len(self.source), copied=len(self.last))

    def value(self):
        return self.last

    def apply(self, edits):
        changes = {}
        for i, v in edits.items():
            diff = v - self.source[i]
            if diff:
                changes[i] = diff
                self.source[i] = v
        self.stats.update(frames=1, supplied=len(edits), changed=len(changes))
        for layer in self.layers:
            if not changes:
                break
            changes = layer.apply(changes)
        if changes:
            self.last = tuple(self.layers[-1].values if self.layers else self.source)
            self.stats["copied"] += len(self.last)
        return self.last

    def report(self):
        """Compute the hindsight comparator only for reporting."""
        s = self.stats.copy()
        for routes in self.routes:
            m = routes.stats
            s.update(m)
            direct = m["waves"] * (1 + len(routes.links))
            s["optimal"] += direct - max(0, m["opportunity"] - routes.price)
        s["registry_reads"] = len(self.layers)
        s["registry_writes"] = len(self.routes)
        s["directory"] = 2 * s["buckets"] + 4 * s["postings"]
        s["routing"] = s["waves"] + s["scanned"] + s["list_reads"] + s["listed"]
        s["policy"] = s["choices"] + s["tallies"] + s["degrees"]
        s["charge"] = s["directory"] + s["routing"] + s["policy"]
        return s


def recompute(source, stages):
    """Static baseline with no delta maintenance."""
    values = source
    for stage in stages:
        totals = [0] * stage.width
        for i, j, w in stage.links:
            totals[j] += w * values[i]
        values = [stage.finish(i, x) for i, x in enumerate(totals)]
    return tuple(values)


def _identity(i, total):
    return total


def _sporadic(values, modulus):
    # One source changes every fourth request. All snapshots must be returned.
    current = list(values)
    for tick in range(40):
        i = (37 * tick + 11) % len(current)
        current[i] = (current[i] + 1 + (modulus // 3)) % modulus
        yield {i: current[i]}
        yield {}
        yield {i: current[i]}
        yield {}


def _outages():
    # A single nonredundant outage, then separate failures in healthy pools.
    for site in [0] + [i for i in range(1, 21) if i % 16]:
        for state in (1, 0):
            yield {site: state}
            yield {}
            yield {site: state}
            yield {}


def examples():
    # Products share subassemblies. Every third tier orders packs of four.
    n = 256
    source = tuple((i * 11) % 29 for i in range(n))
    stages = []
    for tier in range(12):
        parts = tuple((i, (i + offset) % n, weight)
                      for offset, weight in ((0, 1 + tier % 2), (1 + tier // 2, 1))
                      for i in range(n))
        finish = (lambda i, q: (q + 3) // 4) if tier % 3 == 2 else _identity
        stages.append(Stage(n, parts, finish))
    yield "parts", source, tuple(stages), tuple(_sporadic(source, 31))

    # Most services use a three-way quorum. Some depend on one critical link.
    source = tuple(int(i % 13 == 0) for i in range(n))
    stages = []
    for gap in range(1, 11):
        links = tuple(((j + offset) % n, j, 1) for j in range(n)
                      for offset in ((-gap, 0, gap) if j % 16 else (0,)))
        stages.append(Stage(n, links, lambda i, q: int(q >= 2) if i % 16 else q))
    yield "quorum", source, tuple(stages), tuple(_sporadic(source, 2))
    yield "isolated", (0,) * n, tuple(stages), tuple(_outages())

    # Integer image blur in two directions, followed by an edge map.
    w = 20
    source = tuple((x * 23 + y * 47) % 256 for y in range(w) for x in range(w))
    axes = []
    for stride in (1, w):
        links = []
        for i in range(w*w):
            coord = (i // stride) % w
            low = i - stride if coord else i
            high = i + stride if coord < w - 1 else i
            links.extend(((low, i, 1), (i, i, 2), (high, i, 1)))
        axes.append(Stage(w*w, tuple(links), lambda i, x: (x + 2) // 4))
    gradient = tuple((src, i, weight) for i in range(w*w)
                     for src, weight in ((i, 1), (i-1 if i % w else i, -1)))
    stages = tuple(axes) * 4 + (Stage(w*w, gradient, lambda i, x: abs(x)),)
    yield "image", source, stages, tuple(_sporadic(source, 256))

    # Controls for short horizons, dense updates and a single high-degree parent.
    source = (0,) * n
    diagonal = Stage(n, tuple((i, i, 1) for i in range(n)), _identity)
    yield "last-wave", source, (diagonal,), tuple({0: v} for v in range(1, 8))
    yield "dense", source, (diagonal,) * 6, tuple(dict.fromkeys(range(n), v) for v in range(1, 9))
    hub = Stage(n, tuple((0, i, 1) for i in range(n)), _identity)
    yield "hub", source, (hub,), tuple({0: v} for v in range(1, 9))


def compare(source, stages, frames):
    engines = [Pipeline(source, stages, mode) for mode in ("direct", "eager", "online")]
    raw = list(source)
    target = recompute(raw, stages)
    rebuilds = 1
    assert all(e.value() == target for e in engines)
    for changes in frames:
        different = False
        for i, value in changes.items():
            different |= raw[i] != value
            raw[i] = value
        if different:
            target = recompute(raw, stages)
            rebuilds += 1
        for engine in engines:
            result = engine.apply(changes)
            assert result == target == engine.value()
    direct, eager, online = (engine.report() for engine in engines)
    for report in (direct, eager, online):
        report["reference_links"] = rebuilds * report["setup_links"]
        report["reference_calls"] = rebuilds * report["setup_nodes"]
    assert direct["optimal"] == eager["optimal"] == online["optimal"]
    assert online["charge"] <= 2 * online["optimal"]
    return direct, eager, online


def main():
    import json
    import sys

    if not __debug__:
        raise RuntimeError("Run without -O to check all answers")
    if sys.argv[1:] not in ([], ["--details"]):
        raise SystemExit("Usage: python3 -B experiment.py [--details]")
    results = {}
    for name, source, stages, frames in examples():
        direct, eager, online = compare(source, stages, frames)
        results[name] = dict(direct=direct, eager=eager, online=online)
    if sys.argv[1:]:
        print(json.dumps(results, sort_keys=True, indent=2))
        return
    print("trace         direct    eager   online  hindsight   indexes/layouts")
    for name, result in results.items():
        online = result["online"]
        print(f"{name:12s}{result['direct']['charge']:8d} {result['eager']['charge']:8d}"
              f" {online['charge']:8d} {online['optimal']:10d}"
              f"   {online['indexes']:3d}/{online['layouts']}")


if __name__ == "__main__":
    main()
