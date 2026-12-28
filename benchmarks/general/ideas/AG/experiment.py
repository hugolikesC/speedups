"""Reuse one pure job's output by validating its demand-ordered reads."""

from collections import Counter


def direct(build, version, resolve):
    return build(version, lambda role: resolve(role)[1])


class Last:
    """One serial lane. Roles, versions, payloads and results are plain bytes."""

    def __init__(self, build, budget=320, limit=4, pause=5):
        self.build, self.budget, self.limit = build, budget, limit
        self.pause = pause
        self.entry = None
        self.bad = self.skip = 0
        self.stats = Counter()

    def _equal(self, a, b):
        self.stats["checks"] += 1
        if len(a) != len(b):
            return False
        self.stats["comparison_bound"] += len(a)
        return a == b

    def apply(self, version, resolve):
        s = self.stats
        if self.skip:
            s["bypass"] += 1
            self.skip -= 1
            return direct(self.build, version, resolve)

        trace = None
        if self.entry is not None:
            prior, old, result = self.entry
            if self._equal(version, prior):
                for i, (role, (stamp, value)) in enumerate(old):
                    row = resolve(role)
                    if not (self._equal(row[0], stamp) and self._equal(row[1], value)):
                        # Matched values and the NEW first difference can all
                        # feed the restart. Never probe a stale suffix.
                        trace = old[:i]
                        trace.append((role, row))
                        break
                else:
                    s["hits"] += 1
                    self.bad = 0
                    return result
            s["drops"] += 1
            self.entry = None
            del old, result

        if trace is None:
            trace = []
        prefix = len(trace)
        s["log_slots"] += prefix
        size = len(version) + sum(len(k) + len(r) + len(v) for k, (r, v) in trace)
        pos = 0

        def read(role):
            nonlocal pos, size
            if pos < prefix:
                key, row = trace[pos]
                if not self._equal(key, role):
                    raise ValueError("build changed its read path on an identical prefix")
                pos += 1
                s["replayed"] += 1
                return row[1]
            row = resolve(role)
            if size <= self.budget:
                size += len(role) + len(row[0]) + len(row[1])
                if len(trace) >= self.limit:
                    size = self.budget + 1
                elif size <= self.budget:
                    trace.append((role, row))
                    s["log_slots"] += 1
            return row[1]

        answer = self.build(version, read)
        size += len(answer)
        self.bad = min(3, self.bad + 1)
        if size > self.budget or (self.pause and self.bad >= 3):
            s["declines"] += 1
            self.bad, self.skip = 0, self.pause
        else:
            self.entry = version, trace, answer
            s["stores"] += 1
            s["peak"] = max(s["peak"], size)
        return answer


# The second return field counts work for the demonstration only.
def palette(version, read):
    lo, hi = read(read(b'S'))
    lift = read(b'P')[0] + version[0]
    return bytes(min(255, (lo * (255-i) + hi * i) // 255 + lift)
                 for i in range(256)), 256


def wrap(version, read):
    words = read(read(b'S'))
    width = read(b'P')[0] + version[0]
    n = len(words)
    cost, end = [10**9] * n + [0], [0] * n
    tested = 0
    for i in range(n-1, -1, -1):
        space = width
        for j in range(i, n):
            tested += 1
            space -= words[j]
            if space < 0:
                break
            value = cost[j+1] + space * space
            if value < cost[i]:
                cost[i], end[i] = value, j+1
            space -= 1
    breaks = bytearray()
    i = 0
    while i < n:
        if end[i] <= i:
            raise ValueError("word exceeds line width")
        i = end[i]
        breaks.append(i)
    return bytes(breaks), tested


def routes(version, read):
    weights = read(read(b'S'))
    fee = read(b'P')[0] + version[0]
    d = [[0 if i == j else weights[12*i+j] + fee for j in range(12)]
         for i in range(12)]
    for k, via in enumerate(d):
        for row in d:
            first = row[k]
            for j in range(12):
                row[j] = min(row[j], first + via[j])
    return bytes(x for row in d for x in row), 12**3


def fixture(app, scenario):
    # Both paths see the same current catalog. No copy of it enters the cache.
    catalog = [(b'0', i.to_bytes(2, 'big')) for i in range(8192)]
    for t in range(48):
        e = t // 8 if scenario == 'runs' else 0
        version = bytes([int(e >= 4)])
        selected = b'A' if e < 3 else b'B'
        delta = int(e >= 1)
        stamp = bytes([int(e >= 2)])
        param = int(e >= 5) if scenario == 'runs' else t % 2
        if app is palette:
            data = bytes([5 + delta, 218])
        elif app is wrap:
            data = bytes(2 + (i * 3 + delta) % 8 for i in range(64))
            param += 27
        else:
            data = bytes(1 + (i * 37 + delta) % 97 for i in range(144))
        rows = {b'S': (b'0', selected), selected: (stamp, data),
                b'P': (b'0', bytes([param])),
                b'B' if selected == b'A' else b'A': (b'0', bytes([t]))}
        links = {}
        for j, role in enumerate((b'S', b'A', b'B', b'P')):
            address = ((t + j) * 2029) % len(catalog)
            links[role] = address
            catalog[address] = rows[role]
        yield version, links, catalog


def metered(app, tally):
    def build(version, read):
        answer, units = app(version, read)
        tally["calls"] += 1
        tally["units"] += units
        tally["made"] += len(answer)
        return answer
    return build


def demonstrate(app, scenario, **options):
    base, reuse = Counter(), Counter()
    build = metered(app, base)
    engine = Last(metered(app, reuse), **options)
    saved = []
    for version, links, catalog in fixture(app, scenario):
        visits = []

        def resolve(role):
            visits.append(role)
            return catalog[links[role]]

        expected = direct(build, version, resolve)
        path, visits = visits, []
        actual = engine.apply(version, resolve)
        assert visits == path and actual == expected
        if not saved:
            assert reuse["calls"] == 1 and len(visits) == 3
        base["reads"] += len(path)
        reuse["reads"] += len(visits)
        saved.append((expected, actual))
    s = engine.stats
    assert base["calls"] == reuse["calls"] + s["hits"] == 48
    if scenario == "runs":
        assert reuse["calls"] == 6 and s["hits"] == 42
    else:
        assert s["hits"] == 0
    print(app.__name__, scenario, options, dict(base), dict(reuse), dict(s))
    del engine
    assert all(expected == actual for expected, actual in saved)


if __name__ == "__main__":
    for program in (palette, wrap, routes):
        demonstrate(program, "runs")
    demonstrate(wrap, "churn")
    demonstrate(wrap, "churn", pause=0)
    demonstrate(wrap, "churn", budget=16)
