"""Compare ordered immutable batches on changing transit maps. Python 3.10+."""
from collections import Counter
from itertools import repeat
from random import Random


def direct(build, version, sources):
    return tuple(map(build, sources, repeat(version)))


def _get(index, key, build, version):
    found = index.get(key)
    return build(key, version) if found is None else found


def prepare(build, version, sources, previous=None, *, mode="residual"):
    """Pure build(bytes, bytes) -> bytes. No order hints are supplied."""
    if previous is None or previous[0] is not build or previous[1] != version:
        return build, version, sources, direct(build, version, sources)
    old, values = previous[2], previous[3]
    if old is sources:
        return previous
    if mode in ("slots", "identity"):
        result = tuple(values[i] if i < len(old) and
                       (old[i] is x or (mode == "slots" and old[i] == x))
                       else build(x, version) for i, x in enumerate(sources))
    elif mode == "index" or len(old) != len(sources):
        index = dict(zip(old, values))
        result = tuple(_get(index, x, build, version) for x in sources)
    else:
        # Index only displaced old sources. Equal copies also go through the
        # dictionary, which checks their contents. Preserve every new position.
        holes = [i for i, x in enumerate(sources) if x is not old[i]]
        if not holes:
            result = values
        elif len(holes) == len(old):
            index = dict(zip(old, values))
            result = tuple(_get(index, x, build, version) for x in sources)
        else:
            index = {old[i]: values[i] for i in holes}
            items = list(values)
            for i in holes:
                items[i] = _get(index, sources[i], build, version)
            result = tuple(items)
    return build, version, sources, result


class Scope:
    """A competing memo kept for the entire short script, including old versions."""

    def __init__(self, build):
        self.build = build
        self.tables = {}

    def run(self, version, sources):
        table = self.tables.get(version)
        if table is None:
            table = self.tables[version] = {}

        def fetch(source):
            value = table.get(source)
            if value is None:
                value = table[source] = self.build(source, version)
            return value

        return tuple(map(fetch, sources))


def distances(graph, origin):
    """Minimum legs from one stop to all others on a three-departure network."""
    distance = bytearray(b"\xff") * (len(graph) // 3)
    start = origin[0]
    distance[start] = 0
    queue = [start]
    for u in queue:
        for v in graph[3 * u:3 * u + 3]:
            if distance[v] == 255:
                distance[v] = distance[u] + 1
                queue.append(v)
    return bytes(distance)


def families(seed):
    rng = Random(seed)

    def graph():
        # One circular service makes every stop reachable. Two express links
        # per stop vary between plans.
        return bytes((i + offset) % 40 for i in range(40)
                     for offset in (1, *rng.sample(range(2, 40), 2)))

    def plans():
        return tuple(graph() for _ in range(12))

    initial = plans()
    source = bytes([rng.randrange(40)])
    changed = bytes([(source[0] + 1) % 40])
    batches = [initial]
    for _ in range(3):
        pages = list(batches[-1])
        a, b, c, d, e = rng.sample(range(len(pages)), 5)
        pages[a], pages[b] = pages[b], pages[a]
        pages[c], pages[d] = pages[d], pages[c]
        # Revise one express stop without breaking the circular service.
        dest = rng.choice([v for v in range(39) if v not in pages[e][-3:]])
        pages[e] = pages[e][:-1] + bytes([dest])
        batches.append(tuple(pages))

    yield "moves", [(source, pages) for pages in batches]
    yield "copies", [(source, tuple(bytes(bytearray(p)) for p in pages))
                     for pages in batches]
    doubled = initial[:6] * 2
    yield "duplicates", [(source, row) for row in (initial, doubled) * 2]
    yield "origins", [(v, initial) for v in (source, changed) * 2]
    yield "turnover", [(source, plans()) for _ in range(4)]


def _verify(graph, origin, result):
    # Every edge gives a distance upper bound. A predecessor one step closer
    # for each non-origin proves there is a path of the claimed length.
    root = origin[0]
    assert len(result) == 40 and result[root] == 0
    reached = {root}
    for i, v in enumerate(graph):
        length = result[i // 3] + 1
        assert result[v] <= length
        if result[v] == length:
            reached.add(v)
    assert len(reached) == len(result)


def trial(jobs, mode):
    stats = Counter()

    def build(graph, origin):
        stats["calls"] += 1
        stats["arcs"] += len(graph)  # All stops reachable by construction.
        return distances(graph, origin)

    prior = None
    scope = Scope(build) if mode == "scope" else None
    saved = []
    for version, sources in jobs:
        if mode == "direct":
            result = direct(build, version, sources)
        elif mode == "scope":
            result = scope.run(version, sources)
            stats["checks"] += 1
            stats["gets"] += len(sources)
        else:
            fresh = prepare(build, version, sources, prior, mode=mode)
            result = fresh[3]
            # Charge the operations of prepare separately from this audit.
            stats["checks"] += prior is not None
            if prior is not None and prior[1] == version and prior[2] is not sources:
                old = prior[2]
                if mode in ("slots", "identity"):
                    stats["slots"] += len(sources)
                    if mode == "slots":
                        stats["eq_cap"] += sum(len(a) for a, b in zip(old, sources)
                                               if a is not b and len(a) == len(b))
                elif mode == "index" or len(old) != len(sources):
                    stats["gets"] += len(sources)
                    stats["puts"] += len(old)
                else:
                    h = sum(a is not b for a, b in zip(old, sources))
                    stats["slots"] += len(sources)
                    stats["holes"] += h
                    stats["gets"] += h
                    stats["puts"] += h
                    if 0 < h < len(sources):
                        stats["list_writes"] += len(sources) + h
            prior = fresh
        if not saved:
            stats["cold"] = stats["calls"]
        saved.append(result)
    if scope is not None:
        stats["puts"] = stats["calls"]
        stats["version_puts"] = len(scope.tables)
    return saved, stats


def check_small():
    from itertools import product

    def tag(x, version):
        return x + version if x else b""

    alphabet = (b"", b"r", b"b")
    rows = [p for n in range(4) for p in product(alphabet, repeat=n)]
    for old in rows:
        prev = prepare(tag, b"1", old)
        for row in rows:
            for version in (b"1", b"2"):
                result = prepare(tag, version, row, prev)
                assert result[3] == direct(tag, version, row)
                assert prev[3] == direct(tag, b"1", old)
    pair = (b"r", b"b")
    prev = prepare(tag, b"1", pair)
    assert prepare(lambda x, v: v + x, b"1", pair, prev)[3] == (b"1r", b"1b")
    print(len(rows) ** 2 * 2, "small transitions OK")


def main():
    columns = "cold calls arcs slots eq_cap gets puts holes list_writes checks version_puts".split()
    print("seed family method", *columns)
    for seed in (29, 83):
        for name, jobs in families(seed):
            for mode in ("direct", "slots", "identity", "index", "scope", "residual"):
                saved, stats = trial(jobs, mode)
                if mode == "direct":
                    expected = saved
                    for (origin, plans), row in zip(jobs, expected):
                        for graph, result in zip(plans, row):
                            _verify(graph, origin, result)
                assert saved == expected
                assert all(type(row) is tuple and len(row) == len(pages)
                           and all(type(x) is bytes for x in row)
                           for row, (_, pages) in zip(saved, jobs))
                print(seed, name, mode, *(stats[key] for key in columns))
    check_small()
    print("All ordered replies verified after the last job.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
