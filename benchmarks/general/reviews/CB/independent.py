"""Route quotes, bounded memoization and a paired retry during cooldown."""

from collections import OrderedDict
from types import SimpleNamespace
import sys


def roads():
    # Station j has incoming roads from up to three preceding stations.
    return tuple(tuple((j - h, 3*h + j % 5, 11 - 2*h + j % 3, 2*h - 1)
                       for h in range(1, min(j, 3) + 1))
                 for j in range(1, 18))


ROAD = roads()


def route(distance_rate, time_rate, toll):
    cost = [0]
    for incoming in ROAD:
        cost.append(min(cost[i] + km * distance_rate + minutes * time_rate
                        + gates * toll for i, km, minutes, gates in incoming))
    return cost[-1]


def quote(read):
    category = read(2)
    return route(read(3), read(4), read(5 + category))


def counters():
    fields = ("rows active outputs calls reads hits probes checks recorded edits "
              "shifts promotions evictions skipped oversize peak extra resumed")
    return SimpleNamespace(**dict.fromkeys(fields.split(), 0))


def evaluate(kernel, row, c, path=None):
    def get(i):
        c.reads += 1
        value = row[i]
        if path is not None and len(path) < 5:
            path.append((i, value))
            c.recorded += 1
        return value

    c.calls += 1
    return kernel(get)


class Projected:
    """Expert baseline. Resolve tariff fields once, even on a miss."""

    def __init__(self, c):
        self.c = c
        self.cache = OrderedDict()

    def __call__(self, row):
        c, cache = self.c, self.cache
        key = row[3], row[4], row[5 + row[2]]
        c.reads += 4
        c.probes += 1
        value = cache.get(key)
        if value is not None:
            c.hits += 1
            cache.move_to_end(key)
            c.edits += 1
            return value
        c.calls += 1
        value = route(*key)
        if len(cache) == 6:
            cache.popitem(last=False)
            c.evictions += 1
            c.edits += 1
        cache[key] = value
        c.edits += 1
        c.peak = max(c.peak, len(cache))
        return value


class Last:
    """Independent one-result trace cache with optional miss cooldown."""

    def __init__(self, kernel, c, guard):
        self.kernel, self.c, self.guard = kernel, c, guard
        self.item = None
        self.skip = self.misses = 0

    def __call__(self, row):
        c = self.c
        if self.skip:
            self.skip -= 1
            c.skipped += 1
            return evaluate(self.kernel, row, c)
        if self.item is not None:
            path, answer = self.item
            c.probes += 1
            for idx, val in path:
                c.checks += 1
                if row[idx] != val:
                    break
            else:
                self.misses = 0
                c.hits += 1
                return answer
        path = []
        value = evaluate(self.kernel, row, c, path)
        if len(path) <= 4:
            c.evictions += int(self.item is not None)
            self.item = path, value
            c.edits += 1
            c.peak = 1
        else:
            c.oversize += 1
        if self.guard:
            self.misses += 1
            if self.misses == 12:
                self.misses, self.skip = 0, 36
        return value


class Retry:
    """During cooldown allow two normal lookups in every twelve active rows."""

    def __init__(self, cache, c):
        self.cache, self.c = cache, c

    def __call__(self, row):
        cache, c = self.cache, self.c
        left = cache.skip
        if not left or (-left) % 12 >= 2:
            return cache(row)
        c.extra += 1
        old = c.hits
        cache.skip = 0
        answer = cache(row)
        if c.hits == old:
            cache.misses = 0
            cache.skip = left - 1
        else:
            c.resumed += 1
        return answer


def batches(fresh=12, repeat=36, family="burst"):
    serial = 0
    for turn in range(8):
        rows = []
        for i in range(fresh + repeat):
            if i % 6 == 0:
                rows.append(((0, serial, 0, 1, 1, 1, 1), ()))
                serial += 1
            group = turn % 2
            fee = 1 + turn * 100 + min(i, fresh)
            training = turn == 0 and i < 8
            if family == "hot" or (family == "mixed" and (training or i % 12 < 4)):
                k = i // 2 if training else i % 4
                group, fee = k % 2, 1 + k
            elif family in ("cold", "mixed"):
                group, fee = 0, 100 + turn * 100 + i
            prices = (10000 + serial, fee) if group else (fee, 10000 + serial)
            row = ((i + turn) % 11, serial, group, 19, 37) + prices
            rows.append((row, (2, 0, 2) if i % 2 == 0 else (1,)))
            serial += 1
        yield rows


def decoy():
    # Warm four prices. Two equal jobs within an otherwise cold scan
    # trigger premature restart and can evict the next protected price.
    warm = (1, 1, 2, 2, 3, 3, 4, 4)
    scan = tuple(range(10, 22)) + (22, 22) + tuple(range(23, 57))
    fees = warm + scan + (1,) * 12
    return [[((i % 11, i, 0, 19, 37, fee, 10000 + i), (1, 0, 1))
             for i, fee in enumerate(fees)]]


def emit(batch, fn, c):
    out = []
    for row, ports in batch:
        c.rows += 1
        if ports:
            c.active += 1
            answer = fn(row)
            for p in ports:
                out.append((row[0], p, answer + (p + 1) * row[1]))
                c.outputs += 1
    return out


def run(groups, target, verbose=True):
    # Independent per-port oracle. Active serials, unused tariffs and slots vary.
    expected = [[(r[0], p, route(r[3], r[4], r[6] if r[2] else r[5])
                  + (p + 1) * r[1]) for r, ports in rows for p in ports]
                for rows in groups]
    engines = {"fused": lambda c: lambda r: evaluate(quote, r, c),
               "key": Projected, "last": lambda c: Last(quote, c, False),
               "guard1": lambda c: Last(quote, c, True),
               "retry1": lambda c: Retry(Last(quote, c, True), c)}
    if target:
        engines.update(lru=lambda c: target.Reuse(quote, c, lru=True),
                       guard6=lambda c: target.Reuse(quote, c),
                       retry6=lambda c: Retry(target.Reuse(quote, c), c))
    stats = {}
    for name, build in engines.items():
        stats[name] = c = counters()
        fn = build(c)
        render = target.emit if name in ("guard6", "retry6", "lru") else emit
        saved = []
        for batch, wanted in zip(groups, expected):
            reply = render(batch, fn, c)
            assert reply == wanted
            saved.append(reply)
        del fn
        assert saved == expected
        assert c.calls + c.hits == c.active and c.peak <= 6
        assert c.outputs == sum(map(len, expected))
        assert c.reads == 4 * (c.active if name == "key" else c.calls)
        if verbose:
            print(name, *vars(c).values())
    return stats


def controls(target):
    def branch(read):
        mode = read(2)
        if mode == 0:
            return read(0)
        if mode == 1:
            j = read(3)
            return read(j) + read(j)
        return sum(read(i) for i in range(3, 7))

    for kernel in (branch, lambda read: 0):
        for factory in ([lambda f, c: Last(f, c, True)] +
                        ([target.Reuse] if target else [])):
            c = counters()
            fn = Retry(factory(kernel, c), c)
            for i in range(240):
                row = (i % 5, i, (i // 20) % 3, 4 + i % 3, 5, 6, i)
                assert fn(row) == kernel(row.__getitem__)


def main(target=None):
    assert sum(map(len, ROAD)) == 48
    controls(target)
    print("method", *vars(counters()))
    for family in ("hot", "mixed", "burst", "cold"):
        print(family)
        counts = run(list(batches(family=family)), target)
        if family == "burst":
            for cap in ("1", "6") if target else ("1",):
                assert counts["guard" + cap].calls == 384
                assert counts["retry" + cap].calls == 104
    print("decoy")
    run(decoy(), target)
    print("fresh repeat active guard1 retry1", "guard6 retry6" if target else "")
    for fresh in (11, 12, 13):
        for repeat in (35, 36, 37):
            s = run(list(batches(fresh, repeat)), target, False)
            names = ("guard1", "retry1") + (("guard6", "retry6") if target else ())
            print(fresh, repeat, s["fused"].active, *(s[k].calls for k in names))
    print("All replies and controls passed.")


if __name__ == "__main__":
    if "--compare" in sys.argv:
        import experiment
        main(experiment)
    else:
        main()
