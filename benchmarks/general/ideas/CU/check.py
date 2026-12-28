"""Differential checks for version transitions, guards and direct fallback."""

from itertools import product

from experiment import LastMap, compare, direct, select, streams


def routed(task, read):
    key = read(("route", task))
    return (key, read(key), read(key)) if key is not None else ()


def check_paths():
    # Repeated targets, two readers of one key, a partial last page, and
    # exhaustive combinations of missing keys, rerouting, and payload edits.
    tasks = (0, 1, 0, 2, 1, 2, 2, 2, 0, 1)
    old = []
    data = {}
    cache = LastMap()
    for x, y, left, right in product((None, "a", "b"), repeat=4):
        data.clear()
        for k, v in ((("route", 0), x), (("route", 1), y),
                     ("a", left), ("b", right)):
            if v is not None:
                data[k] = v
        expected = direct(routed, tasks, data)
        result = cache(routed, tasks, data)
        assert result == expected
        old.append((result, expected))
        # Independently reconstruct the exact reader set of every live key.
        for page, guard in enumerate(cache.guards):
            masks = {}
            for j, i in enumerate(tasks[page * 8:page * 8 + 8]):
                route = ("route", i)
                keys = (route, data[route]) if route in data else (route,)
                for k in keys:
                    masks[k] = masks.get(k, 0) | (1 << j)
            assert masks == {k: bits for k, (_, bits) in guard.items()}
            assert all(data.get(k) is value for k, (value, _) in guard.items())
    del cache
    assert all(a == b for a, b in old)


def check_versions():
    cache = LastMap()
    other = LastMap()
    tasks = (0, 1, 2, 0)
    data = {0: (3,), 1: (7,), 2: (5,)}

    def variant(i, read):
        return ("v2", read(i))

    a = cache(select, tasks, data)
    assert cache(select, tasks, data.copy()) is a
    b = other(variant, tasks, data)
    assert b == direct(variant, tasks, data)
    assert cache(variant, tasks, data) == b
    assert cache(select, tasks, data) == a
    for order in (tasks[::-1], (), (), (2,), tasks):
        assert cache(select, order, data) == direct(select, order, data)
    assert other(variant, tasks, data) is b
    data[0] = (9,)
    assert cache(select, tasks, data) == ((9,), (7,), (5,), (9,))
    data[0] = a[0]
    assert cache(select, tasks, data) == a
    data[0] = tuple([3])
    refreshed = cache(select, tasks, data)
    assert refreshed == a and refreshed[0] is data[0] and refreshed[0] is not a[0]
    assert a == ((3,), (7,), (5,), (3,)) and b[0] == ("v2", (3,))


def check_bypass():
    cache = LastMap()
    tasks = tuple(range(19))

    def global_value(i, read):
        return read("all"), i

    source = {}
    for i in range(4):
        source["all"] = (i,)
        assert cache(global_value, tasks, source) == direct(global_value, tasks, source)
        if i:
            assert len(cache.probes) == 1 and cache.result is None and not cache.guards
    restored = cache(global_value, tasks, source)
    assert restored == direct(global_value, tasks, source)
    assert not cache.probes and cache(global_value, tasks, source) is restored
    source.clear()
    assert cache(global_value, tasks, source) == direct(global_value, tasks, source)
    assert cache.probes
    assert cache(select, tasks, source) == (None,) * len(tasks)
    assert not cache.probes


def check_streams():
    data = list(streams())
    for name in data[0]:
        series = [step[name] for step in data]
        cold = compare(series[:1])
        total = compare(series)
        assert cold["builds"] == cold["direct"] == 96
        assert cold["guard_writes"] == cold["direct_reads"]
        assert total["direct"] == 12 * 96
        assert total["slots"] == total["builds"] + total["copied"]
        assert total["slots"] + 96 * total["whole_hits"] == total["direct"]
        if name in ("churn", "clones", "trap"):
            assert total["bypass"] == 11 and total["builds"] == total["direct"]
        elif name == "scatter":
            assert total["builds"] == 96 + 11 * 12


if __name__ == "__main__":
    check_paths()
    check_versions()
    check_bypass()
    check_streams()
    print("OK")
