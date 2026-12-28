"""Ordered warehouse occupancy queries with bounded intermediate reuse."""

from collections import OrderedDict, Counter
from dataclasses import dataclass
from itertools import product
from random import Random


H = 96


@dataclass
class Work:
    builds: int = 0
    points: int = 0
    visits: int = 0
    adds: int = 0
    comparisons: int = 0
    maps: int = 0
    links: int = 0
    commits: int = 0
    resets: int = 0
    sizes: int = 0
    tests: int = 0


class Memo:
    """Use LRU, two segments, or two segments with page aging.

    Set heads=0 for eager evaluation. A positive bound defers cold groups.
    Derive and emit must be pure. Keys determine all derivation dependencies.
    """

    def __init__(self, capacity, policy, heads=0, limit=256):
        assert capacity >= 2 and policy in ('lru', 'seg', 'age')
        assert heads >= 0 and limit > 0
        self.k, self.policy, self.b, self.limit = capacity, policy, heads, limit
        self.hot, self.queue = OrderedDict(), OrderedDict()
        self.stale = 0
        self.c = Work()

    def apply(self, rows, derive, emit, one=None):
        ABSENT, WAIT = object(), object()
        c, hot, queue = self.c, self.hot, self.queue
        split = self.policy != 'lru'
        protected_use = False
        out = [None] * len(rows)
        victims, heads = {}, {}
        cap = self.b if hot or queue else min(self.k, self.b)
        stop = self.limit

        def commit():
            c.commits += 1
            c.maps += len(victims) + 2 * len(heads)
            victims.clear()
            for key, i in heads.items():
                dest = None
                if split:
                    c.maps += 1
                if split and key in hot:
                    dest = hot
                else:
                    c.maps += 1
                    if key in queue:
                        dest = queue
                # An evicted singleton has neither another consumer nor a slot.
                if one is not None and dest is None:
                    c.tests += 1
                    if out[i] is None:
                        out[i] = one(key, rows[i][1])
                        continue
                value = derive(key)
                if dest is not None:
                    dest[key] = value
                    c.maps += 1
                while i is not None:
                    prev = out[i]
                    out[i] = emit(value, rows[i][1])
                    i = prev
                del value
            heads.clear()

        for i, (key, arg) in enumerate(rows):
            if self.b and i == stop:
                if heads:
                    commit()
                    cap = self.b
                stop += self.limit
            value = ABSENT
            if split:
                value = hot.get(key, ABSENT)
                c.maps += 1
            if value is not ABSENT:
                hot.move_to_end(key)
                c.maps += 1
                protected_use = True
            else:
                # A probation hit promotes, even for an unfinished chain.
                value = queue.pop(key, ABSENT) if split else queue.get(key, ABSENT)
                c.maps += 1
                if value is not ABSENT:
                    if split:
                        protected_use = True
                        if len(hot) == self.k - 1:
                            demoted, item = hot.popitem(last=False)
                            queue[demoted] = item
                            del item
                            c.maps += 2
                        hot[key] = value
                    else:
                        queue.move_to_end(key)
                    c.maps += 1
                else:
                    if self.b:
                        value = victims.pop(key, WAIT)
                        c.maps += 1
                        if value is WAIT and len(heads) == cap:
                            c.maps += 1
                            if key not in heads:
                                commit()
                                cap = self.b
                    if len(queue) + len(hot) == self.k:
                        evicted, item = queue.popitem(last=False)
                        c.maps += 1
                        if self.b and item is not WAIT:
                            victims[evicted] = item
                            c.maps += 1
                        del item
                    if not self.b:
                        value = derive(key)
                    queue[key] = value
                    c.maps += 1
            if value is WAIT:
                out[i] = heads.get(key)
                heads[key] = i
                c.maps += 2
                c.links += 1
            else:
                out[i] = emit(value, arg)
        if heads:
            commit()
        # Drop inactive protection after two nonempty, entirely missed pages.
        if rows and self.policy == 'age':
            self.stale = 0 if protected_use or not hot else self.stale + 1
            if self.stale == 2:
                c.maps += len(hot)
                c.resets += 1
                hot.clear()
                self.stale = 0
        return out


def generate(seed):
    rng = Random(seed)

    def pick(n):
        return int(n * rng.random())

    def mix(seq):
        a = list(seq)
        for i in range(len(a) - 1, 0, -1):
            j = pick(i + 1)
            a[i], a[j] = a[j], a[i]
        return a

    def interval():
        a = pick(H)
        return a, a + 1 + pick(H - a)

    # Busy depots, regional depots and a long tail of temporary sites.
    sizes = [384 + pick(128) for _ in range(7)]
    sizes += [64 + pick(48) for _ in range(10)]
    sizes += [2 + pick(6) for _ in range(180)]
    data = tuple(tuple(interval() for _ in range(n)) for n in sizes)
    warm = [k for k in mix(range(7)) for _ in range(2)]
    scans = [mix(range(17 + p * 36, 53 + p * 36)) for p in range(5)]
    reports = [warm] + [scan + mix(range(7)) + mix(range(7, 17)) * 5
                        for scan in scans]
    shift = [warm] + [mix(range(7, 15)) for _ in range(9)]
    pause = [warm, scans[0], scans[1], mix(range(7)), scans[2], scans[3],
             mix(range(7))]
    fresh = [sum(scans, [])]
    for name, pages in (('report', reports), ('shift', shift),
                        ('pause', pause), ('fresh', fresh)):
        rows = [[(k, (p, j, pick(H))) for j, k in enumerate(keys)]
                for p, keys in enumerate(pages)]
        yield name, data, rows


def project(profile, arg):
    p, j, t = arg
    return p, j, profile[t]


def run(name, data, pages):
    pinned = {}
    if name in ('direct', 'group', 'pin'):
        c = Work()
    else:
        policy = 'seg' if name == 'd-one' else name.removeprefix('d-')
        engine = Memo(8, policy, 12 if name.startswith('d-') else 0)
        c = engine.c

    def profile(k):
        intervals = data[k]
        c.builds += 1
        c.visits += len(intervals)
        c.adds += 2 * len(intervals) + H
        diff = [0] * (H + 1)
        for a, b in intervals:
            diff[a] += 1
            diff[b] -= 1
        active = 0
        for t in range(H):
            active += diff[t]
            diff[t] = active
        return tuple(diff)

    def point(k, arg):
        p, j, t = arg
        intervals = data[k]
        c.points += 1
        c.visits += len(intervals)
        c.comparisons += len(intervals)
        active = 0
        for a, b in intervals:
            if a <= t:
                c.comparisons += 1
                if t < b:
                    active += 1
        c.adds += active
        return p, j, active

    def grouped(rows):
        # One scratch position per distinct key. Skip building singletons.
        out = [None] * len(rows)
        heads = {}

        def flush():
            c.commits += 1
            c.maps += 2 * len(heads)
            c.tests += len(heads)
            for key, i in heads.items():
                if out[i] is None:
                    out[i] = point(key, rows[i][1])
                else:
                    value = profile(key)
                    while i is not None:
                        prev = out[i]
                        out[i] = project(value, rows[i][1])
                        i = prev
                    del value
            heads.clear()

        for i, (key, arg) in enumerate(rows):
            if name == 'pin':
                value = pinned.get(key)
                c.maps += 1
                if value is None and len(pinned) < 8:
                    c.sizes += 1
                    if len(data[key]) >= H:
                        value = pinned[key] = profile(key)
                        c.maps += 1
                if value is not None:
                    out[i] = project(value, arg)
                    continue
                if len(heads) == 12:
                    c.maps += 1
                    if key not in heads:
                        flush()
            out[i] = heads.get(key)
            heads[key] = i
            c.links += 1
            c.maps += 2
        if heads:
            flush()
        return out

    saved = []
    for rows in pages:
        if name == 'direct':
            saved.append([point(k, arg) for k, arg in rows])
        elif name in ('group', 'pin'):
            saved.append(grouped(rows))
        else:
            saved.append(engine.apply(rows, profile, project,
                                      point if name == 'd-one' else None))
    return saved, c


def exhaustive():
    trials = 0
    for keys in product(range(3), repeat=6):
        for policy in ('lru', 'seg', 'age'):
            for b, limit in ((1, 4), (2, 3), (3, 8)):
                eager = Memo(2, policy)
                delayed = Memo(2, policy, b, limit)
                saved = []
                for p, part in enumerate((keys[:2], keys[2:3], (), keys[3:])):
                    rows = [(k, (p, j, 0)) for j, k in enumerate(part)]
                    counts = [Counter(), Counter()]
                    answers = []
                    for idx, engine in enumerate((eager, delayed)):
                        def build(k):
                            counts[idx][k] += 1
                            return (k + 100,)
                        answers.append(engine.apply(rows, build, project))
                    expected = [(p, j, k + 100) for j, k in enumerate(part)]
                    assert answers == [expected, expected]
                    assert all(counts[1][k] <= counts[0][k] for k in counts[1])
                    assert eager.queue == delayed.queue and eager.hot == delayed.hot
                    assert eager.stale == delayed.stale
                    saved.append((answers, expected))
                assert all(a == [e, e] for a, e in saved)
                trials += 1
    return trials


def main():
    print('seed family method rows builds singles intervals adds compares maps links commits resets sizes tests')
    for seed in (303, 701):
        for family, data, pages in generate(seed):
            snapshot = tuple(map(tuple, pages))
            if family == 'report':
                print('setup', seed, len(data), sum(map(len, data)))
            expected = [[(p, j, sum(a <= t < b for a, b in data[k]))
                         for k, (p, j, t) in rows] for rows in pages]
            for name in ('direct', 'group', 'pin', 'lru', 'seg', 'age',
                         'd-lru', 'd-seg', 'd-age', 'd-one'):
                saved, c = run(name, data, pages)
                assert saved == expected and tuple(map(tuple, pages)) == snapshot
                print(seed, family, name, sum(map(len, pages)), c.builds, c.points,
                      c.visits, c.adds, c.comparisons, c.maps, c.links, c.commits,
                      c.resets, c.sizes, c.tests)
    print('exhaustive cases', exhaustive())


if __name__ == '__main__':
    main()
