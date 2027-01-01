"""Check when a generator sees a parameter or a local index.

The enclosing function supplies the first iterable. Later iterables use
the current generator locals, even when a second target reuses a name.
Paired rectangles straddle 384 cells. The odd powers cancel on symmetric
ranges, and a changing stride can reach zero after a successful row.
"""


def grid(left, right, bottom, top):
    return sum((((x - y) ** 2) ** 3) ** 2
               for x in range(left, right) for y in range(bottom, top))


def shadow_grid(x, y, bottom, top):
    # Both parameters are read before either local of the same name binds.
    return sum((((x - y) ** 2) ** 3) ** 2
               for x in range(x, y) for y in range(bottom, top))


def product(i, columns):
    return sum((i + 1) * (j + 1) for i in range(i) for j in range(columns))


def centered(i, stop, step, origin):
    return sum(((i - origin) ** 3) ** 3 for i in range(i, stop, step))


def triangle(x, stop, base):
    return sum((x - y) ** 3 for x in range(x, stop) for y in range(base, x))


def reused(j, stop):
    # The inner range uses the outer j, then the charge uses the inner j.
    return sum(j ** 2 for j in range(j, stop) for j in range(j))


def varying_stride(step, limit, end):
    return sum((k - step) ** 2 for step in range(step, limit)
               for k in range(0, end, step))


def cases():
    p = 10**15 - 500
    even = (p, p + 16, p - 12, p + 12)
    odd = (-p, -p + 11, -p - 17, -p + 18)
    return [
        (grid, even, {}),
        (shadow_grid, even, {}),
        (grid, odd, {}),
        (shadow_grid, odd[:2], {"top": odd[3], "bottom": odd[2]}),
        (shadow_grid, (p, p + 21, -p, -p + 21), {}),
        (grid, (p, p + 386, -p, -p), {}),
        (centered, (p - 192, p + 193, 1, p), {}),
        (centered, (-p + 192, -p - 193, -1, -p), {}),
        (centered, (p - 191, p + 193, 1), {"origin": p}),
        (centered, (p, p, 0, p), {}),
        (triangle, (p, p + 30, p), {}),
        (triangle, (-p - 3, -p + 29, -p), {}),
        (reused, (0, 31), {}),
        (reused, (), {"stop": 41, "j": 25}),
        (product, (16, 24), {}),
        (product, (), {"columns": 35, "i": 11}),
        (varying_stride, (1, 5, 220), {}),
        (varying_stride, (-5, -1, -520), {}),
        (varying_stride, (-1, 2, -385), {}),
        (varying_stride, (0, 0, 17), {}),
    ]
