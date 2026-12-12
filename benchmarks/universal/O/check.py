"""Cross-check the generated batches without an accelerator or external data."""

from fractions import Fraction
from itertools import combinations, product
from sys import argv

if __package__:
    from .cases import cases
else:
    from cases import cases


def stock(points):
    # All point-pair orientations include the hull edges. Use every point
    # to compute the two spans, without constructing a convex hull.
    def area(p, q):
        u, v = p[0] - q[0], p[1] - q[1]
        a = [u*x + v*y for x, y in points]
        b = [v*x - u*y for x, y in points]
        return Fraction((max(a) - min(a)) * (max(b) - min(b)), u*u + v*v)

    result = min(area(p, q) for p, q in combinations(points, 2))
    return result.numerator, result.denominator


SIDES = ((-1, 0), (1, 0), (0, 1), (0, -1))
AROUND = SIDES + tuple(product((-1, 1), repeat=2))


def components(cells, neighbours):
    remaining = set(cells)
    count = 0
    while remaining:
        count += 1
        todo = [remaining.pop()]
        while todo:
            x, y = todo.pop()
            for dx, dy in neighbours:
                q = x + dx, y + dy
                if q in remaining:
                    remaining.remove(q)
                    todo.append(q)
    return count


def shore(tile):
    raw = tile[1]
    land = {(x, y) for x, y in product(range(16), repeat=2)
            if raw[2*y + x//8] & (1 << (x % 8))}
    if not land:
        return None
    perimeter = sum((x + dx, y + dy) not in land
                    for x, y in land for dx, dy in SIDES)
    # A border of water makes every external water region part of one sea.
    water = set(product(range(-1, 17), repeat=2)) - land
    holes = components(water, AROUND) - 1
    return len(land), perimeter, components(land, SIDES) - holes


def boxes(box):
    left, top, right, bottom = box
    assert 0 <= left < right <= 8192 and 0 <= top < bottom <= 8192
    return len(range(left, right)) * len(range(top, bottom))


def fresh(a, b):
    assert type(a) is type(b) and a == b
    if type(a) in (tuple, list, bytes):
        assert a is not b
        if type(a) is not bytes:
            for x, y in zip(a, b):
                fresh(x, y)


def check(seed):
    reference = {"o-stock": stock, "o-shore": shore, "o-boxes": boxes}
    for name, fn, make_items, project in cases(seed):
        oracle = reference.pop(name)
        items, again = make_items(), make_items()
        assert type(items) is list
        fresh(items, again)
        direct = [fn(x) for x in items]
        cache, reused = {}, []
        for item in again:
            key = item if project is None else project(item)
            if key not in cache:
                cache[key] = fn(item)
                assert cache[key] == oracle(item)
            reused.append(cache[key])
        assert direct == reused and items == again == make_items()
        print(name, len(items), "items,", len(cache), "distinct keys")
    assert not reference


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check(int(argv[1]) if len(argv) > 1 else 0)
