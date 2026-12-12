"""Check fresh inputs, independent answers and two ordinary execution strategies."""
import sys
from calendar import monthrange
from statistics import median
from time import perf_counter_ns

if __package__:
    from .cases import cases, _CARTONS
else:
    from cases import cases, _CARTONS


def label(title):
    prefix, number = title.split(" #")
    assert title.isascii() and len(number) == 5
    if len(prefix) <= 13:
        return title
    return f"{prefix:.11}...#{number}"


def visit(row):
    _, year, month, weekday, nth = row
    first, length = monthrange(year, month)
    days = [n for n in range(1, length + 1) if (first + n - 1) % 7 == weekday]
    if len(days) >= nth:
        return f"{year:04d}-{month:02d}-{days[nth-1]:02d}"
    return None


def quote(order):
    # Enumerate carton counts, checking whether a balanced split fits.
    x, y, z, grams, units = order
    feasible = []
    for index, spec in enumerate(_CARTONS):
        a, b, c, payload, cents = spec
        grids = []
        for i, j, k in ((x, y, z), (y, z, x), (z, x, y)):
            grids.append((a // i) * (b // j) * (c // k))
            grids.append((a // i) * (b // k) * (c // j))
        for count in range(1, units + 1):
            each = (units - 1) // count + 1
            if each * grams <= payload and any(fit >= each for fit in grids):
                feasible.append((count * cents, count, index))
                break
    return min(feasible, default=None)


def storage(batch, seen):
    """Conservatively count even repeated numbers. Check fresh allocated objects."""
    stack, size = [batch], 0
    while stack:
        x = stack.pop()
        size += sys.getsizeof(x)
        if type(x) is int:
            continue
        assert type(x) in (str, list, tuple) and id(x) not in seen
        seen.add(id(x))
        if type(x) is not str:
            stack.extend(x)
    return size


def reuse(fn, batch, key):
    cache, values = {}, []
    for item in batch:
        k = item if key is None else key(item)
        if k not in cache:
            cache[k] = fn(item)
        values.append(cache[k])
    return values, len(cache)


def check(seed):
    oracles = {"m-tabs": label, "m-visits": visit, "m-cartons": quote}
    rows = list(cases(seed))
    assert len(rows) == 3 and {row[0] for row in rows} == set(oracles)
    print("case        items   keys   bytes <=    direct us    reuse us")
    for name, fn, make, key in rows:
        original, other = make(), make()
        assert type(original) is type(other) is list and original == other
        seen = set()
        size = max(storage(original, seen), storage(other, seen))
        assert size < (16 << 20)
        expected = [oracles[name](x) for x in original]
        distinct = len({x if key is None else key(x) for x in other})
        if name == "m-tabs":
            assert len(original) == distinct == 24
            assert sum(len(t) == 20 for t in original) == 4
            assert sum(len(t) > 20 for t in original) == 12
        elif name == "m-visits":
            assert len(original) == 960 and distinct == 240 and None in expected
        else:
            assert len(original) == 256 and 1 < distinct <= 192 and None not in expected

        times = [[], []]
        for i in range(5):
            for keyed in (i % 2, 1 - i % 2):
                items = make()
                start = perf_counter_ns()
                if keyed:
                    got, calls = reuse(fn, items, key)
                else:
                    got, calls = [fn(x) for x in items], len(items)
                times[keyed].append((perf_counter_ns() - start) / 1000)
                assert items == original and got == expected
                assert calls == (distinct if keyed else len(original))
                del got
        print(f"{name:<11}{len(original):6}{distinct:7}{size:11}"
              f"{median(times[0]):13.2f}{median(times[1]):12.2f}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks are active.")
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
