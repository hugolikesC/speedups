"""Independent list-based LRU, position checks and public iterator tests."""
from functools import lru_cache
from itertools import product
from random import Random

from candidate import _Cache, run


def require(ok, why):
    if not ok:
        raise AssertionError(why)


VALUES = {"a": None, "b": 0, "c": b"", "d": ""}


def value(key):
    return VALUES.get(key, key)


def same(actual, expected):
    require(type(actual) is list and len(actual) == len(expected), "output shape")
    require(all(type(a) is type(b) and a == b for a, b in zip(actual, expected)), "output value")


class Observed(_Cache):
    __slots__ = ("events",)

    def __getitem__(self, key):
        self.events.append((key, key not in self))
        result = super().__getitem__(key)
        require(key in self and len(self) <= self.limit, "admission or capacity")
        return result


def examine(k, batches):
    evaluations = []

    def evaluate(key):
        require(key not in cache and len(cache) < k, "no free slot on miss")
        evaluations.append(key)
        return value(key)

    cache = Observed(evaluate, k)
    order = []  # independent ordinary LRU, oldest first
    for batch in batches:
        snapshot = batch.copy()
        expected = []
        for i, key in enumerate(batch):
            if i % k == 0:
                initial = order.copy()
                prefix = set()
            cold = key not in initial and key not in prefix
            if key in initial and key not in prefix:
                newer = set(initial[initial.index(key) + 1:])
                require((key not in order) == (len(newer | prefix) >= k), "saved miss criterion")
            prefix.add(key)
            expected.append((key, cold))
            if key in order:
                require(not cold, "additional miss")
                order.remove(key)
            elif len(order) == k:
                order.pop(0)
            order.append(key)

        cache.events = []
        evaluations.clear()
        same(cache(batch), [value(key) for key in snapshot])
        require(batch == snapshot, "input mutation")
        require(cache.events == expected, "service order or unexpected miss")
        require(evaluations == [key for key, miss in expected if miss], "evaluation sequence")
        require(list(reversed(cache.order)) == order and set(cache) == set(order), "boundary")
        require(all(v is None for v in cache.order.values()), "metadata retained a result")
    cache.evaluate = value  # release the test closure


def lifecycle():
    shared, old = [], []
    batches = [list("abc"), [], list("bdb"), list("dbca"), ["", "λ", "λ"]]
    current = -1

    def source():
        for i, items in enumerate(batches):
            require(i == current, "read ahead")
            shared[:] = items
            yield shared

    iterator = run(value, source(), 3)
    require(iter(iterator) is iterator, "one-pass iterator")
    for current, items in enumerate(batches):
        reply = next(iterator)
        same(reply, [value(key) for key in items])
        require(shared == items and reply is not shared, "borrowed input")
        require(all(prev == ["edited"] and prev is not reply for prev in old), "list reuse")
        old.append(reply)
        reply[:] = ["edited"]
        shared[:] = ["changed"]
    require(next(iterator, None) is None, "extra batch")
    one = run(lambda key: 1, [["x"], ["x"]], 1)
    two = run(lambda key: 2, [["x"]], 1)
    require((next(one), next(two), next(one)) == ([1], [2], [1]), "cross-run reuse")


def work(k, batches):
    ref = lru_cache(maxsize=k)(value)
    expected = [list(map(ref, batch)) for batch in batches]
    misses = []

    def evaluate(key):
        misses.append(key)
        return value(key)

    got = list(run(evaluate, iter(batches), k))
    require(len(got) == len(expected), "batch count")
    for answer, base in zip(got, expected):
        same(answer, base)
    return ref.cache_info().misses, len(misses)


def main():
    lifecycle()
    count = 0
    for k in (1, 2, 3):
        for size in range(k + 1):
            initial = list("abc"[:size])
            for n in range(6):
                for word in product("abcd", repeat=n):
                    examine(k, [initial, list(word)])
                    count += 1
    rng = Random(271828)
    for k in (2, 16, 64):
        keys = [f"id-{i}" for i in range(3*k)]
        batches = [keys[:k], rng.choices(keys[:k], k=9*k)]
        batches.extend(rng.choices(keys, k=n) for n in (0, 1, k-1, k, k+1, 2*k, 5*k+7))
        examine(k, batches)
        pattern = [keys[:k], [keys[k]] + keys[:k-1]]
        require(work(k, pattern) == (2*k, k+1), "one new ID before warm IDs")
        require(work(k, [keys[:k], keys[:k]*4]) == (k, k), "hot working set")
        require(work(k, [keys]) == (3*k, 3*k), "no reuse")
    require(work(2, [list("abcda")]) == (5, 5), "window cutoff")
    print(f"OK. {count} short cases, larger windows, iterator reuse and exact miss counts.")


if __name__ == "__main__":
    main()
