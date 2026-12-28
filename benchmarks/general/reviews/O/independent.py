"""Independent routing comparison for fixed, weighted integer pipelines."""

from collections import Counter
from itertools import chain, product
from math import isqrt
from random import Random
from typing import Callable, NamedTuple


class Stage(NamedTuple):
    width: int
    links: tuple[tuple[int, int, int], ...]
    finish: Callable[[int, int], int]


PROJECTED = {"trim": "scan", "project": "sparse", "hybrid": "balanced"}
MODES = ("scan", "dense", "online", "no_probe", "sparse", "capped", "balanced", *PROJECTED)


class Route:
    """One purchase decision per immutable layout and input width."""

    def __init__(self, n, links, mode, counts):
        self.n, self.links, self.mode, self.c = n, links, mode, counts
        self.price = 2 * n + 4 * len(links)
        self.debt = 0
        self.index = None
        self.sparse = mode == "sparse"
        if mode in ("dense", "sparse"):
            self.build()

    def build(self):
        if self.sparse:
            table = {}
            for edge in self.links:
                bucket = table.get(edge[0])
                if bucket is None:
                    bucket = table[edge[0]] = []
                bucket.append(edge)
            self.c["maps"] += 1
            self.c["sparse_buckets"] += len(table)
        else:
            table = [[] for _ in range(self.n)]
            for edge in self.links:
                table[edge[0]].append(edge)
            self.c["dense_buckets"] += self.n
        self.c["postings"] += len(self.links)
        self.index = table

    def route(self, changes):
        c = self.c
        e, k = len(self.links), len(changes)
        c["waves"] += 1
        indexed = meter = False
        if self.mode != "scan":
            c["choices"] += 1
            if k < min(self.n, e):
                if self.index is None and self.debt + e - k >= self.price:
                    self.build()
                if self.index is None:
                    meter = True
                elif self.mode in ("dense", "online"):
                    c["probes"] += k
                    degree = sum(len(self.index[i]) for i in changes)
                    indexed = k + degree < e
                else:
                    indexed = True

        delta = {}
        active = 0
        if indexed:
            for parent, difference in changes.items():
                bucket = self.index.get(parent, ()) if self.sparse else self.index[parent]
                for _, dest, weight in bucket:
                    delta[dest] = delta.get(dest, 0) + weight * difference
                    active += 1
            c["reads"] += k
            c["listed"] += active
        else:
            c["tests"] += e
            for parent, dest, weight in self.links:
                difference = changes.get(parent)
                if difference is not None:
                    delta[dest] = delta.get(dest, 0) + weight * difference
                    active += 1

        if meter:
            c["tallies"] += active
            rent = max(0, e - k - active)
            if self.mode in ("capped", "balanced") and rent and not self.debt:
                # One format decision, only after the first useful scan.
                c["format_tests"] += 1
                if self.mode == "balanced":
                    split = isqrt(32 * e * e) + 3
                    self.sparse = self.price > split
                    self.price = split if self.sparse else 4 * e + 4
                elif self.n > 2 * e:
                    self.sparse = True
                    self.price = 8 * e + 2
            self.debt += rent

        # Diagnostics only. An unmetered scan needs no active-link tally.
        if self.mode == "online" and self.index is not None and k < min(self.n, e):
            c["avoidable"] += min(k, e - active)
        c["active"] += active
        c["touched"] += len(delta)
        return delta


def stream(initial, stages, frames, mode="no_probe", report=None):
    """Yield initial and then one answer per mapping. Fill an empty dict on exhaustion."""
    if mode not in MODES:
        raise ValueError(mode)
    project = mode in PROJECTED and bool(stages)
    routing = PROJECTED.get(mode, mode)
    c = Counter(registry_reads=len(stages))
    source = {} if project else list(initial)
    layouts, layers = {}, []
    previous = initial if project else source
    for stage in stages:
        key = len(previous), id(stage.links)
        route = layouts.get(key)
        if route is None:
            route = layouts[key] = Route(len(previous), stage.links, routing, c)
        totals = [0] * stage.width
        if project and not layers:
            # Collect only live keys during the first layer's normal pass.
            for i, j, weight in stage.links:
                value = previous[i]
                source[i] = value
                totals[j] += weight * value
        else:
            for i, j, weight in stage.links:
                totals[j] += weight * previous[i]
        previous = [stage.finish(j, x) for j, x in enumerate(totals)]
        layers.append((route, stage.finish, totals, previous))
        c["setup_links"] += len(stage.links)
        c["setup_nodes"] += stage.width

    del initial
    c["source_slots"] = len(source)
    c["source_setup"] = 2 + 2 * len(source) + (len(stages[0].links) if project else 0)
    last = tuple(previous)
    c["copied"] = len(previous)
    yield last
    for patch in frames:
        c["supplied"] += len(patch)
        changes = {}
        for i, value in patch.items():
            old = source.get(i) if project else source[i]
            if old is None:
                continue
            difference = value - old
            if difference:
                changes[i] = difference
                source[i] = value
        c["changed"] += len(changes)
        for route, finish, totals, outputs in layers:
            if not changes:
                break
            delta = route.route(changes)
            changes = {}
            for j, difference in delta.items():
                if difference:
                    totals[j] += difference
                    c["calls"] += 1
                    value = finish(j, totals[j])
                    if value != outputs[j]:
                        changes[j] = value - outputs[j]
                        outputs[j] = value
            c["propagated"] += len(changes)
        if changes:
            last = tuple(previous)
            c["copied"] += len(previous)
        yield last

    c["registry_writes"] = c["layouts"] = len(layouts)
    c["build"] = (2 * c["dense_buckets"] + 4 * c["sparse_buckets"]
                  + 4 * c["postings"] + 2 * c["maps"])
    c["route"] = c["waves"] + c["tests"] + c["reads"] + c["listed"]
    c["policy"] = c["choices"] + c["probes"] + c["tallies"] + c["format_tests"]
    c["charge"] = c["build"] + c["route"] + c["policy"]
    c["with_source"] = c["charge"] + c["source_setup"] + c["supplied"] + c["changed"]
    if report is not None:
        report.update(c)


def run(initial, stages, frames, mode):
    """Collect the entire stream, including repeated answers."""
    report = {}
    replies = list(stream(initial, stages, frames, mode, report))
    return replies, Counter(report)


def oracle(initial, stages, frames, project=False):
    """Rebuild all rows and reconstruct both hindsight bills independently."""
    source = list(initial)
    live = {i for i, _, _ in stages[0].links} if project and stages else None
    before, answers, bills = [], [], {}
    for tick, patch in enumerate(chain(({},), frames)):
        changed = {i for i in patch if source[i] != patch[i]}
        if live is not None:
            changed.intersection_update(live)
        for i, x in patch.items():
            source[i] = x
        row, after = source, []
        for depth, stage in enumerate(stages):
            links = stage.links
            if changed:
                n, e = len(row), len(links)
                key = n, id(links)
                if key not in bills:
                    occupied = len({i for i, _, _ in links})
                    bills[key] = [0, 0, 2 * n + 4 * e, 2 + 4 * e + 4 * occupied]
                bill = bills[key]
                active = sum(i in changed for i, _, _ in links)
                bill[0] += 1 + e
                bill[1] += 1 + min(e, len(changed) + active)
            incoming = [[] for _ in range(stage.width)]
            for i, j, w in links:
                incoming[j].append(row[i] * w)
            row = tuple(stage.finish(j, sum(group)) for j, group in enumerate(incoming))
            after.append(row)
            if tick:
                changed = {j for j, v in enumerate(row) if before[depth][j] != v}
        answers.append(tuple(row))
        before = after
    dense = sum(min(scan, hot + b) for scan, hot, b, _ in bills.values())
    mixed = sum(min(scan, hot + min(b, s)) for scan, hot, b, s in bills.values())
    return answers, dense, mixed


def verify(initial, stages, frames):
    expected, dense, mixed = oracle(initial, stages, frames)
    projected, _, projected_best = oracle(initial, stages, frames, project=True)
    assert projected == expected
    reports = {}
    common = ("setup_links", "setup_nodes", "supplied", "active", "touched",
              "calls", "propagated", "copied")

    def feed():
        nonlocal submitted
        for frame in frames:
            patch = frame.copy()
            submitted += 1
            yield patch
            assert patch == frame
            patch.clear()

    for mode in MODES:
        submitted = 0
        saved, report = [], {}
        for tick, row in enumerate(stream(initial, stages, feed(), mode, report)):
            assert submitted == tick and row == expected[tick], mode
            saved.append(row)
        c = Counter(report)
        assert len(saved) == 1 + len(frames)
        assert all(type(row) is tuple and all(type(v) is int for v in row) for row in saved)
        assert saved == expected, mode
        reports[mode] = c
        assert all(c[f] == reports["scan"][f] for f in common)
        for field in ("source_slots", "changed", "waves"):
            if mode in PROJECTED:
                assert c[field] <= reports["scan"][field]
            else:
                assert c[field] == reports["scan"][field]
    old = reports["online"]
    assert old["charge"] - reports["no_probe"]["charge"] == old["avoidable"]
    assert old["charge"] <= 2 * dense
    assert reports["capped"]["charge"] <= 2 * dense
    assert reports["capped"]["charge"] <= 4 * mixed
    for key, best in (("balanced", mixed), ("hybrid", projected_best)):
        excess = max(0, reports[key]["charge"] - best)
        assert excess * excess <= 2 * best * best
    reports["hybrid"]["projected_best"] = projected_best
    return reports, dense, mixed


def museum():
    """Edit a recording archive while monitoring durations of four tours."""
    clips = [12_000 + (i * 179) % 11_000 for i in range(16_384)]
    clips[0] = 4000
    links = []
    for stop in range(12):
        first = 1 + 6 * stop
        clips[first:first + 6] = [13_000 + 100 * stop, 15_000 - 100 * stop,
                                  16_000, 19_000, 17_000, 17_000]
        # Play the shared introduction and repeat the final instruction.
        links.extend((i, stop, 1) for i in (0, *range(first, first + 6), first + 5))
    groups = (range(12), range(0, 12, 2), (1, 4, 5, 8, 10), (9, 10, 11))
    visits = tuple((stop, tour, 1) for tour, group in enumerate(groups) for stop in group)
    stages = (Stage(12, tuple(links), lambda _, ms: ms + 2000),
              Stage(4, visits, lambda _, ms: (ms + 59_999) // 60_000))
    frames = []
    for t in range(16):
        a = 1 + 6 * ((5 * t) % 12)
        offset = 31 * (t + 1)
        frames.extend(({0: 4001}, {0: 4000}, {100 + t: 9000 + t},
                       {a: clips[a] + offset, a + 1: clips[a + 1] - offset},
                       {a: clips[a], a + 1: clips[a + 1]},
                       {a + 5: clips[a + 5] + 40_500}, {a + 5: clips[a + 5]},
                       {} if t % 2 else {0: 4000}))
    return tuple(clips), stages, tuple(frames)


def scalar(_, total):
    return total


def panel(m, waves):
    # One scalar aggregate over m selected channels out of m squared.
    links = tuple((i, 0, 1) for i in reversed(range(m)))
    return (0,) * (m * m), (Stage(1, links, scalar),), tuple({t: 1} for t in range(waves))


def bulk():
    # One used parent and 127 unused parents change in each import.
    links = tuple((2 * i, (i + j) % 4, j + 1) for i in range(128) for j in (0, 1))
    frames = tuple(dict.fromkeys((2 * t, *range(1, 255, 2)), t + 1) for t in range(96))
    return (0,) * 256, (Stage(4, links, scalar),), frames


def cliff(m, extra):
    links = tuple((0, i, 1) for i in range(m))
    return (0,) * (2 * m + extra), (Stage(m, links, scalar),), tuple({1: i} for i in range(1, 10))


def cases():
    yield "museum", museum()
    yield "panel", panel(128, 128)
    yield "stop-early", panel(128, 9)
    yield "stop-six", panel(128, 6)
    yield "bulk", bulk()
    yield "cliff-dense", cliff(128, 0)
    yield "cliff-sparse", cliff(128, 1)
    links = tuple((j, j, 1) for j in range(128))
    frames = tuple(dict.fromkeys(range(128), t) for t in range(1, 17))
    yield "full-sweep", ((0,) * 128, (Stage(128, links, scalar),), frames)


def checks():
    """Exercise shared layouts, nonlinear outputs, empty reports and purchase edges."""
    yield (), (), ({},)
    yield (3, -1), (), ({1: 2}, {1: -1}, {0: 3}, {})
    yield (2, 4), (Stage(0, (), scalar),), ({1: 5}, {1: -2})
    links = ((0, 0, 3), (1, 1, -4), (0, 0, -3), (1, 2, 0), (1, 0, 1))
    same = Stage(3, links, scalar)
    other = Stage(3, links, lambda j, x: (x + j) // 11)
    equal = Stage(3, tuple(list(links)), scalar)
    yield (2**90, -1), (same, other, same, equal), tuple({1: i} for i in range(40))

    # A cheap cancellation in scan order can require wide intermediate integers
    # in postings order. Change both signs together after warming up the index.
    wide = ((0, 0, 1 << 400), (1, 0, -(1 << 400))) + ((0, 0, 1),) * 16 + ((2, 0, 1),) * 16
    yield (0,) * 4, (Stage(1, wide, scalar),), tuple({3: i} for i in range(1, 7)) + (
        {0: 1, 1: 1}, {1: -2, 0: -2}, {0: 0, 1: 0})

    rng = Random(17)
    for _ in range(32):
        n = rng.randrange(1, 11)
        start = tuple(rng.randrange(-5, 6) for _ in range(n))
        stages = []
        for _ in range(rng.randrange(1, 5)):
            size = rng.randrange(1, 9)
            edges = tuple((rng.randrange(n), rng.randrange(size), rng.randrange(-3, 4))
                          for _ in range(rng.randrange(29)))
            stages.append(Stage(size, edges, lambda i, x: (i - x) % 7))
            n = size
        updates = tuple({i: rng.randrange(-6, 7) for i in range(len(start)) if rng.randrange(3) == 0}
                        for _ in range(18))
        yield start, tuple(stages), updates

    # Enumerate 4^3 continuations near both format boundaries. Prefix misses
    # each earn 15 units. Include hubs, full bypasses and unused parents.
    fanout = tuple((i, 0, 1) for i in (0,) * 8 + (1,) * 4 + (2, 3, 4, 5))
    for width, misses in ((14, 4), (15, 6), (32, 8), (33, 8)):
        history = tuple({10: t} for t in range(1, misses + 1))
        for suffix in product(((7,), (0,), tuple(range(6)), tuple(range(16))), repeat=3):
            frames = history + tuple(dict.fromkeys(keys[:width], 100 + t)
                                     for t, keys in enumerate(suffix))
            yield (0,) * width, (Stage(1, fanout, scalar),), frames


def main():
    import json
    import sys

    if not __debug__:
        raise RuntimeError("Checks require assertions")
    if sys.argv[1:] not in ([], ["--details"]):
        raise SystemExit("Usage: python3 -B independent.py [--details]")
    details = {}
    for name, inputs in cases():
        reports, dense, mixed = verify(*inputs)
        details[name] = dict(reports, best_dense=dense, best_either=mixed)
    snapshots, _ = run(*museum(), "capped")
    assert snapshots[:3] == [(24, 12, 10, 6), (25, 13, 11, 7), (24, 12, 10, 6)]
    assert snapshots[2:6] == [snapshots[2]] * 4
    assert details["stop-six"]["balanced"]["charge"] > 2 * details["stop-six"]["best_dense"]
    for count, case in enumerate(checks(), 1):
        verify(*case)
    for m in (11, 17, 64, 128):
        reports, _, _ = verify(*panel(m, m))
        assert reports["online"]["charge"] == m * (m + 3)
        assert reports["sparse"]["charge"] == 12 * m + 2
        assert reports["online"]["with_source"] == 3 * m * m + 5 * m + 2
        assert reports["trim"]["with_source"] == m * m + 6 * m + 2
        assert reports["project"]["with_source"] == 17 * m + 4
        for extra in (0, 1):
            reports, _, mixed = verify(*cliff(m, extra))
            assert mixed == 4 * m + 24
            assert reports["capped"]["charge"] == (16 * m + 20, 12 * m + 26)[extra]
    if sys.argv[1:]:
        print(json.dumps(details, sort_keys=True, indent=2))
        return
    print("trace".ljust(12), *(key.rjust(9) for key in (*MODES, "best-d", "best-any")))
    for name, result in details.items():
        charges = [result[key]["charge"] for key in MODES]
        charges.extend((result["best_dense"], result["best_either"]))
        print(name.ljust(12), *(f"{v:9d}" for v in charges))
    print("\nRouting plus source setup, reads and writes")
    print("trace".ljust(12), *(key.rjust(9) for key in MODES))
    for name, result in details.items():
        print(name.ljust(12), *(f"{result[key]['with_source']:9d}" for key in MODES))
    print(f"All ordered snapshots passed, including {count} additional traces and 12 formula checks.")


if __name__ == "__main__":
    main()
