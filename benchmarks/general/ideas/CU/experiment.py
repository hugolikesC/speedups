"""Automatic reuse for consecutive pure maps over keyed snapshots."""

from collections import Counter


def direct(build, tasks, source):
    read = source.get
    return tuple(build(task, read) for task in tasks)


_PAGE = 8


def _changes(guard, get):
    dirty, witness = 0, None
    for key, (old, users) in guard.items():
        now = get(key)
        if now is not old:
            dirty |= users
            witness = key, now
    return dirty, witness


class LastMap:
    """Same call as direct. Keep one generation of answers and read guards."""

    def __init__(self):
        self.build = self.tasks = self.result = None
        self.guards = ()
        self.probes = {}

    def __call__(self, build, tasks, source):
        get = source.get
        same_code = self.build is build
        same_tasks = self.tasks is tasks
        dirty = None
        if same_code and same_tasks:
            if self.probes:
                # Witnesses can only *decline* caching. No answer survives here.
                now = {k: get(k) for k in self.probes}
                if all(v is not self.probes[k] for k, v in now.items()):
                    self.probes = now
                    return direct(build, tasks, source)
            else:
                dirty = tuple(_changes(g, get) for g in self.guards)
                count = sum(mask.bit_count() for mask, _ in dirty)
                if not count:
                    return self.result
                if count == len(tasks):
                    # Every output missed. Keep at most three failed keys.
                    self.probes = dict(dirty[p][1] for p in (0, len(dirty) // 2, -1))
                    self.guards, self.result = (), None
                    return direct(build, tasks, source)

        guards = []

        def produce():
            def read(key):
                entry = seen.get(key)
                value, users = (get(key), 0) if entry is None else entry
                seen[key] = value, users | bit
                return value

            for page, lo in enumerate(range(0, len(tasks), _PAGE)):
                hi = min(lo + _PAGE, len(tasks))
                mask = -1 if dirty is None else dirty[page][0]
                if not mask:
                    guards.append(self.guards[page])
                    for i in range(lo, hi):
                        yield self.result[i]
                    continue
                # Only clean users can carry dependencies into the new guard.
                if dirty is None:
                    seen = {}
                else:
                    seen = {k: (v, bits & ~mask)
                            for k, (v, bits) in self.guards[page].items()
                            if bits & ~mask}
                guards.append(seen)
                for i in range(lo, hi):
                    bit = 1 << (i - lo)
                    yield build(tasks[i], read) if bit & mask else self.result[i]

        result = tuple(produce())
        self.build, self.tasks = build, tasks
        self.guards, self.result, self.probes = guards, result, {}
        return result


# Three independent recipes. No invalidation logic or supplied version numbers.

def thumbnail(i, read):
    tile = read(i)
    # Average each 2x2 square in a 16x16 grayscale tile.
    return bytes((tile[p] + tile[p + 1] + tile[p + 16] + tile[p + 17]) // 4
                 for y in range(0, 256, 32) for p in range(y, y + 16, 2))


def postings(i, read):
    words = read(("draft", i))
    if words is None:
        words = read(i)
    positions = {}
    for j, word in enumerate(words):
        positions.setdefault(word, []).append(j)
    return tuple((word, tuple(js)) for word, js in positions.items())


def packing(i, read):
    offers = read(("supplier", read(i)))
    # Cheapest purchase for at least q units at every demand q from 0 to 48.
    costs = [0]
    for q in range(1, 49):
        costs.append(min(price + costs[max(0, q - size)] for size, price in offers))
    return tuple(costs)


def select(i, read):
    return read(i)


def _tile(i, t):
    return bytes((p * 7 + i * 11 + t) % 256 for p in range(256))


def _tokens(i, t):
    return tuple("w" + str((j * (i + 1) + t) % 19) for j in range(64))


def _offers(s, t):
    return ((1, 8 + s), (4, 26 + s), (9, 49 + t), (16, 85 + s))


def streams():
    jobs = tuple(range(96))
    tiles = {i: _tile(i, 0) for i in jobs}
    docs = {i: _tokens(i, 0) for i in jobs}
    orders = {i: i // 16 for i in jobs}
    orders.update({("supplier", s): _offers(s, 0) for s in range(6)})
    scattered = {i: (i, 0) for i in jobs}
    trap = scattered.copy()
    for t in range(12):
        if t:
            tiles["cursor"] = t
            if t % 3:
                i = (37 * t) % len(jobs)
                tiles[i] = _tile(i, t)
            # A draft hides the next base edit. Removing it reveals that edit.
            i = 19 * ((t - 1) // 3)
            if t % 3 == 1:
                docs["draft", i] = _tokens(i, t)
            elif t % 3 == 2:
                docs[i] = _tokens(i, t)
            else:
                del docs["draft", i]
            if t % 2:
                s = t % 6
                orders["supplier", s] = _offers(s, t)
            else:
                i = t * 7
                orders[i] = (orders[i] + 1) % 6
            for i in range(0, len(jobs), _PAGE):
                scattered[i] = (i, t)
            for i in jobs:
                if t == 1 or i % _PAGE == _PAGE - 1:
                    trap[i] = (i, t)
        yield {
            "image": (thumbnail, jobs, tiles.copy()),
            "index": (postings, jobs, docs.copy()),
            "packs": (packing, jobs, orders.copy()),
            "churn": (select, jobs, {i: (i, t) for i in jobs}),
            "clones": (select, jobs, {i: (i, 0) for i in jobs}),
            "scatter": (select, jobs, scattered.copy()),
            "trap": (select, jobs, trap.copy()),
        }


# Audit only. Neither implementation consults these counts.
class _Meter:
    def __init__(self, operation):
        self.calls = self.reads = self.fetches = 0
        self.operation = operation

    def get(self, key):
        self.fetches += 1
        return self.data.get(key)

    def __call__(self, task, get):
        self.calls += 1

        def read(key):
            self.reads += 1
            return get(key)

        return self.operation(task, read)


def compare(series):
    cache = LastMap()
    baseline, measured = _Meter(series[0][0]), _Meter(series[0][0])
    audit = Counter()
    for operation, tasks, data in series:
        assert operation is measured.operation
        baseline.data = measured.data = data
        expected = direct(baseline, tasks, baseline)
        old_guards, old_result = cache.guards, cache.result
        old_entries = sum(map(len, old_guards))
        calls, reads = measured.calls, measured.reads
        audit["version_tests"] += 2
        audit["checked_pages"] += len(old_guards)
        audit["probe_tests"] += len(cache.probes)
        audit["validations"] += old_entries + len(cache.probes)
        actual = cache(measured, tasks, measured)
        assert actual == expected and type(actual) is tuple
        if cache.probes:
            audit["bypass"] += 1
            audit["probe_writes"] += len(cache.probes)
            audit["direct_mode_reads"] += measured.reads - reads
        else:
            audit["guard_writes"] += measured.reads - reads
        if actual is old_result:
            audit["whole_hits"] += 1
        else:
            audit["slots"] += len(tasks)
            audit["copied"] += len(tasks) - (measured.calls - calls)
            audit["page_refs"] += len(cache.guards)
            added = 0
            for j, g in enumerate(cache.guards):
                if not old_guards or g is not old_guards[j]:
                    audit["new_guards"] += 1
                    audit["new_entries"] += len(g)
                    added += len(g)
                    if old_guards:
                        audit["prune_visits"] += len(old_guards[j])
            audit["peak_live"] = max(audit["peak_live"], old_entries + added)
        audit["peak_entries"] = max(audit["peak_entries"], sum(map(len, cache.guards)))
    assert baseline.reads == baseline.fetches
    audit.update(direct=baseline.calls, builds=measured.calls,
                 direct_reads=baseline.reads, reads=measured.reads,
                 fetches=measured.fetches)
    fresh = measured.fetches - audit["validations"] - audit["direct_mode_reads"]
    audit["carried"] = audit["new_entries"] - fresh
    assert 0 <= audit["carried"] <= audit["prune_visits"]
    return audit


def demo():
    data = list(streams())
    for name in data[0]:
        series = [step[name] for step in data]
        report = compare(series)
        print(name, " ".join(f"{key}={v}" for key, v in sorted(report.items())))


if __name__ == "__main__":
    demo()
