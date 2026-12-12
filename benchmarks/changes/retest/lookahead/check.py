"""Independent finite checks for PanelMap. Uses only the standard library."""
from functools import lru_cache
from itertools import permutations, product
from random import Random

from lookahead import PanelMap, run


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class Watch(list):
    """Record the call count change at each served position, including duplicates."""

    def __init__(self, ids, count):
        super().__init__(ids)
        self.count = count
        self.misses = []

    def __iter__(self):
        for q in super().__iter__():
            before = self.count()
            yield q
            diff = self.count() - before
            require(diff in (0, 1), "invalid position charge")
            self.misses.append(diff)


def value(q, read):
    return read(q)


def scalar(initial, ids, k, mru=False):
    order, misses = list(initial), []
    for q in ids:
        absent = q not in order
        misses.append(int(absent))
        if not absent:
            order.remove(q)
        elif len(order) == k:
            order.pop(-1 if mru else 0)
        order.append(q)
    return tuple(order), misses


@lru_cache(None)
def optimum(cache, ids, k):
    """Enumerate all legal compulsory evictions without next-use logic."""
    if not ids:
        return 0
    q, rest = ids[0], ids[1:]
    if q in cache:
        return optimum(cache, rest, k)
    if len(cache) < k:
        return 1 + optimum(cache | {q}, rest, k)
    return 1 + min(optimum((cache - {v}) | {q}, rest, k) for v in cache)


def exhaustive():
    tested = strict = 0
    for k in (1, 2, 3):
        for size in range(k + 1):
            for start in permutations("abc", size):
                for n in range(7):
                    for ids in product("abc", repeat=n):
                        m = PanelMap(value, dict(a=1, b=2, c=3), max_entries=k)
                        m(list(start))
                        requests = Watch(ids, lambda: m.evaluations)
                        result = m(requests)
                        end, lru = scalar(start, ids, k)
                        best = optimum(frozenset(start), ids, k)
                        require(result == [ord(q) - 96 for q in ids], "answers")
                        require(m.residents == end, "LRU boundary")
                        require(len(requests.misses) == n and
                                all(p <= l for p, l in zip(requests.misses, lru)), "lost hit")
                        require(sum(requests.misses) == best, "suboptimal frame")
                        strict += best < sum(lru)
                        tested += 1
    print(tested, "optimal frames checked,", strict, "strict reductions")


def route(q, read):
    if q == "!":
        return False
    if q == "?":
        flag = read("") is not None
        return int(flag) if read("mode") is None else flag
    name = read("@" + q)
    target = name if type(name) is str else q
    read(target)
    data = read(target)
    return read(data) if type(data) is str else data


def edited():
    # A scalar oracle scans every current dependency set on each edit.
    # No reverse links and no access to the implementation's cache values.
    rng = Random(1030951)
    labels = ["!", "?", "", "x", "y", "z", "ñ", "e\u0301", "w", "m", "q"]
    keys = labels + ["@" + k for k in labels] + ["mode"]
    values = [None, None, 0, 1, -1, b"", b"1", "1", 2**80] + labels
    count = 0
    for policy in ("panel", "mru"):
        for k in (1, 2, 4, 8, 16):
            state = {"x": 1, "y": 1, "@z": "x"}
            m = PanelMap(route, state, max_entries=k, policy=policy)
            stored = {}
            ids = []
            for _ in range(256):
                delta = {key: rng.choice(values)
                         for key in rng.sample(keys, rng.choice([0, 1, 1, 3, 14]))}
                if rng.randrange(3) == 0:
                    ids = rng.choices(labels, k=rng.choice([0, 1, 3, 12, 24, 80]))
                for key, new in delta.items():
                    if state.get(key) != new:
                        for q in list(stored):
                            if key in stored[q]:
                                del stored[q]
                    if new is None:
                        state.pop(key, None)
                    else:
                        state[key] = new
                m.update(delta)
                require(m.residents == tuple(stored), "invalidated wrong IDs")
                order, misses = scalar(stored, ids, k, policy == "mru")
                watched = Watch(ids, lambda: m.evaluations)
                result = m(watched)
                require(m.residents == order, "wrong recency or occupancy")
                require(len(watched.misses) == len(ids) and len(result) == len(ids), "length")
                if policy == "panel":
                    require(all(p <= l for p, l in zip(watched.misses, misses)), "lost LRU hit")
                else:
                    require(watched.misses == misses, "wrong MRU")
                stored = {q: stored.get(q, set()) for q in order}
                for q, actual in zip(ids, result):
                    fields = set()

                    def read(key):
                        fields.add(key)
                        return state.get(key)

                    expected = route(q, read)
                    require(type(expected) is type(actual) and expected == actual, "wrong value")
                    if q in stored:
                        stored[q] = fields
                count += 1
    print(count, "edited frames checked")


def boundaries():
    def cost(policy, words):
        m = PanelMap(value, {}, max_entries=2, policy=policy)
        list(m.stream(({}, list(word)) for word in words))
        return m.evaluations

    require(cost("panel", ["ab", "c", "a"]) == 4, "cross-frame loss")
    require(cost("mru", ["ab", "c", "a"]) == 3, "MRU gain")
    require(cost("panel", ["abca"]) == 3, "single-frame gain")
    require(cost("panel", ["ab", "c", "b"]) == 3, "LRU gain")
    require(cost("mru", ["ab", "c", "b"]) == 4, "MRU loss")

    requests, pulls = [], []

    def source():
        for i, ids in enumerate(("abca", "", "aa", "cbc")):
            pulls.append(i)
            requests[:] = ids
            yield {"a": i}, requests

    it = run(value, {}, source(), max_entries=2)
    for i, expected in enumerate(([0, None, None, 0], [], [2, 2], [None, None, None])):
        actual = next(it)
        require(len(pulls) == i + 1 and actual == expected, "frame consumption")
        actual.clear()
    require(next(it, None) is None, "extra output")


if __name__ == "__main__":
    exhaustive()
    edited()
    boundaries()
    print("Panel boundaries and wins in both directions checked")
