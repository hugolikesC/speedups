"""Exact signed grid sums with coordinates close to either limit.

Opposite intervals cancel the twelfth powers and the linear terms, leaving
one debit per cell. Translating the two axes independently should preserve
the skew sum. Its fifth power of the centered product changes sign on
reflection. The determinant below reduces to x - y before taking powers.
An actual thirteenth power tests the degree limit. An invalid inner step
raises only if the outer loop enters the grid.
"""


def opposed(left, right, bottom, top):
    return sum(((x ** 2) ** 3) ** 2 - ((y ** 2) ** 3) ** 2 + x + y - 1
               for x in range(left, right)
               for y in range(bottom, top))


def skew(left, right, bottom, top, cx, cy):
    result = 3
    for x in range(left, right):
        for y in range(bottom, top):
            product = x * y - cx * y - cy * x + cx * cy
            difference = (x - cx) ** 2 - (y - cy) ** 2
            result -= product ** 3 * product ** 2 * difference
    return result


def determinant(left, right, dx, bottom, top, dy):
    result = 0
    for x in range(left, right, dx):
        for y in range(bottom, top, dy):
            gap = x * (y + 1) - (x + 1) * y
            result += (gap ** 3) ** 3 * gap ** 2 + gap + 1
    return result


def thirteenth(left, right, bottom, top, shift):
    result = 0
    for x in range(left, right):
        for y in range(bottom, top):
            gap = x + y - shift
            sixth = (gap ** 3) ** 2
            result += sixth ** 2 * gap
    return result


def cases():
    limit = 10**15
    a = limit - 1000
    b = -limit + 1000
    return [
        (opposed, (limit - 1, limit, 1 - limit, 2 - limit), {}),
        (opposed, (a, a + 19, -a - 18, 1 - a), {}),
        (opposed, (b, b + 20, -b - 19, 1 - b), {}),
        (opposed, (a, a + 37, -a - 36, 1 - a), {}),
        (skew, (a, a + 21, b, b + 21, a, b), {}),
        (skew, (a + 2, a + 23, b + 2, b + 22, a, b), {}),
        (skew, (b + 2, b + 23, a + 2, a + 22), {"cx": b, "cy": a}),
        (skew, (a - 8, a + 9, b + 2, b + 30, a, b), {}),
        (skew, (a + 1, a + 2, b, b + 384, a, b), {}),
        (skew, (a + 1, a + 2, b, b + 385, a, b), {}),
        (determinant, (a + 60, a - 3, -3, a, a + 63, 3), {}),
        (determinant, (b + 60, b - 3, -3, b + 1, b + 64, 3), {}),
        (determinant, (b, b + 63, 3, b + 59, b - 4, -3), {}),
        (determinant, (a, a, 1, b, b + 20, 0), {}),
        (determinant, (a, a + 1, 1, b, b + 20, 0), {}),
        (thirteenth, (a, a + 21, b - 20, b + 1, 0), {}),
        (thirteenth, (a, a + 21, b - 20, b + 1, 1), {}),
    ]
