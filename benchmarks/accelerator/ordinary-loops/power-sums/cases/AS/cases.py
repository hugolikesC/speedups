"""Probe signed weights immediately below, at and above one million.

Use the same weights on squares and cubes. A symmetric grid leaves a
residual of one unit of weight or none at all. The last pair of charges
straddles the degree limit without changing the input range.
"""


def squares(n, weight):
    return sum(weight * i**2 for i in range(n))


def cubes(start, stop, weight):
    result = 11
    for i in range(start, stop, -2):
        result += weight * i**3
    return result


def reflected_grid(side, left, right):
    result = 0
    for x in range(side):
        for y in range(side):
            result += left * x**2 * y**3 + right * x**3 * y**2
    return result


def degree_twelve(n, weight):
    result = 0
    for i in range(n):
        sixth = (i**2)**3
        result -= weight * sixth**2
    return result


def degree_thirteen(n, weight):
    result = 0
    for i in range(n):
        sixth = (i**2)**3
        result -= weight * sixth**2 * i
    return result


def cases():
    rows = []
    for magnitude in (999_999, 1_000_000, 1_000_001):
        for weight in (magnitude, -magnitude):
            rows.append((squares, (385, weight), {}))
            # Opposite cubes cancel except for the first term, 386 cubed.
            rows.append((cubes, (386, -385), {"weight": weight}))
        rows.append((reflected_grid, (20, magnitude, -1_000_000), {}))
    rows.extend([
        (squares, (0, -1_000_001), {}),
        (squares, (384, 1_000_000), {}),
        (cubes, (10**15, 10**15 - 1, -999_999), {}),
        (degree_twelve, (401, -1_000_001), {}),
        (degree_thirteen, (401, -1_000_001), {}),
    ])
    return rows
