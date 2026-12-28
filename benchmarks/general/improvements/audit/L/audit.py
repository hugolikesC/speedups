"""Full report checks and a residual carton grid experiment."""

from bisect import bisect_right
from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
import sys


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _report(kind, groups, rows, x):
    totals = [0] * groups
    for g, *rule in rows:
        if kind == "restock":
            stock, limit, pack, cost = rule
            full, left = divmod(max(0, min(x, limit) - stock), pack)
            value = (full + int(left != 0)) * cost
        elif kind == "cards":
            advance, inset, cap, pitch, frame = rule
            # Find the first line count that fits, stopping at the cap.
            lo, hi = 1, cap
            while lo < hi:
                mid = (lo + hi) // 2
                if (x - inset) * mid >= advance:
                    hi = mid
                else:
                    lo = mid + 1
            value = frame + pitch * lo
        elif kind == "load":
            start, end, watts = rule
            value = watts * (int(x >= start) - int(x >= end))
        elif kind == "kits":
            units, normal, first, bulk, second, volume = rule
            value = units * normal
            if x >= -(-first // units):
                value += units * (bulk - normal)
            if x >= -(-second // units):
                value += units * (volume - bulk)
        else:
            raise ValueError(kind)
        totals[g] += value
    return tuple(totals)


def _grid_demo(groups, rows, points):
    """Use short-rule rank and long-rule grid cell as a joint memo key."""
    cuts = []
    origin = stride = 0
    for _, stock, limit, pack, cost in rows:
        if stock >= limit or cost == 0:
            continue
        if limit - stock <= 2*pack:
            cuts.extend(range(stock+1, limit+1, pack))
        else:
            if not stride:
                origin = stock
            stride = gcd(stride, pack, stock-origin)
    cuts.sort()

    memo = {}
    answers = []
    for x in points:
        rank = bisect_right(cuts, x)
        cell = (x-origin-1)//stride if stride else 0
        key = rank, cell
        if key not in memo:
            memo[key] = _report("restock", groups, rows, x)
        answers.append(memo[key])
    return tuple(answers), stride, len(memo)


def _depot_rows(shift):
    rows = []
    for g in range(32):
        stock = 24*(40 + g % 8) + 11
        rows.append((g, stock, stock+48, 24, 90+g))
        for j in range(5):
            stock = 24*((g + 5*j) % 25)
            limit = stock + 80*24*(j+1)
            if g == 31 and j == 4:
                stock += shift
            rows.append((g, stock, limit, 24*(j+1), 200+7*g+j))
    return tuple(rows)


def _examples():
    for kind in ("restock", "cards", "load", "kits"):
        yield "no rows", (kind, 3, (), (8, 4, 7, 0, 8, 2))
    # Small packs, partially filled final cartons and both sides of cuts.
    for stock in range(5):
        for limit in range(stock, 10):
            for pack in range(1, 6):
                rows = ((0, stock, limit, pack, 7), (2, 1, 8, 3, 19),
                        (2, 2, 5, 1, 0))
                xs = tuple(range(11, -1, -1)) + (stock, stock+1, limit)
                yield "cartons", ("restock", 4, rows, xs)
    # A common large stride forces scaling. Test on both sides of the
    # packed sum limit and on both sides of the predecode threshold.
    u, s = 1 << 120, 1 << 75
    xs = tuple(u + i*s + j for i in range(8) for j in (-1, 0, 1))
    for cost in ((1 << 32)-6, (1 << 32)-5, (1 << 32)-4, (1 << 32)+1, 1 << 95):
        rows = ((31, u, u+4*s+1, 2*s, 1), (0, u+s, u+6*s+1, 3*s, 1),
                (31, u+2*s, u+2*s+1, s, cost))
        for length in (0, 1, 5, 6, 24, 28, 48):
            yield "scaled", ("restock", 32, rows, (xs+xs[::-1])[:length])
    for advance in range(1, 33):
        for cap in (1, 2, 3, 6, 12, 13, 14, 1 << 85):
            rows = ((1, advance, 4, cap, 7, 11), (1, 6, 4, 3, 10, 3),
                    (0, 1 << 120, 3, 1 << 70, 5, 0))
            for n in (6, 42):
                yield "layout", ("cards", 3, rows, tuple(range(n-1, -1, -1)))
    for units in range(1, 7):
        for first in range(1, 8):
            for second in range(first+1, 11):
                rows = ((2, units, 20, first, 15, second, 10),
                        (0, 5, 100, 2, 88, 4, 77))
                yield "tiers", ("kits", 3, rows, (9, 2, 12, 3, 1, 7, 8, 2))
    for groups in (1, 4, 129):
        for end in (3, 1 << 90):
            rows = tuple((i % groups, 0, end, 3+i) for i in range(35))
            rows += tuple((i % groups, end, end+2, 5+i) for i in range(37))
            points = (end+2, end-1, 0, end, 1, end, end+1)
            for length in (5, 7, 56):
                yield "tied cuts", ("load", groups, rows, (points*8)[:length])

    sweep = tuple(range(961, 1153))
    seeks = tuple(961 + 24*j + i for i in range(24) for j in range(8))
    aligned = _depot_rows(0)
    yield "packed", ("restock", 32, aligned, sweep)
    yield "extra depot", ("restock", 33, aligned, sweep)
    yield "interleaved", ("restock", 33, aligned, seeks)
    yield "one loose unit", ("restock", 33, _depot_rows(1), seeks)


def _verify(where, actual, expected):
    if (type(actual) is not tuple or actual != expected
            or any(type(row) is not tuple or any(type(x) is not int for x in row)
                   for row in actual)):
        raise AssertionError((where, "expected", expected, "received", actual))


def main(original_path, candidate_path):
    original = _load("trusted_trial", original_path)
    candidate = _load("trusted_candidate", candidate_path)
    cases = dict.fromkeys(("load", "cards", "kits", "restock"), 0)
    requests = 0
    saved = []
    packed = {}
    for number, (tag, payload) in enumerate(_examples(), 1):
        kind, groups, rows, points = payload
        cases[kind] += 1
        requests += len(points)
        expected = tuple(_report(kind, groups, rows, x) for x in points)
        for call in (original.direct, candidate.improved):
            result = call(payload)
            where = (number, tag, call.__name__)
            _verify(where, result, expected)
            saved.append((where, result, expected))
        if kind == "restock":
            demo, stride, misses = _grid_demo(groups, rows, points)
            _verify((number, tag, "grid"), demo, expected)
            if tag == "packed":
                packed = dict(zip(points, expected))
                assert packed[961] != packed[972] and packed[984] != packed[985]
            if tag in ("extra depot", "interleaved"):
                _verify(tag, expected, tuple(packed[x] + (0,) for x in points))
            if tag in ("packed", "extra depot", "interleaved", "one loose unit"):
                print(tag, "stride", stride, "keys", misses,
                      "distinct vectors", len(set(expected)),
                      "demo row visits", misses*len(rows))
    for where, result, expected in saved:
        _verify(("retained", where), result, expected)
    print("PASS", cases, "positions per implementation", requests,
          "saved batches", len(saved))


if __name__ == "__main__":
    main(*sys.argv[1:])
