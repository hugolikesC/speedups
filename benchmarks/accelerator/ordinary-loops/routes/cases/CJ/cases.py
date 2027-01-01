"""Check pricing at quadratic crossings, tangencies and adjacent integer roots.

Weights distinguish the two ends of a threshold interval. Some calls need
ordinary Python behavior for noninteger inputs or an exceptional branch.
"""


def strict(n, left, right, cutoff=0):
    total = 120
    for i in range(n):
        gap = (i - left) * (i - right)
        price = 13 if gap < cutoff else -4
        total += price * (i + 1)**2
    return total


def band(n, scale, center, limit):
    total = -17
    for i in range(n):
        offset = scale * i - center
        if offset**2 <= limit:
            price = 5 + i
        else:
            price = -3
        total -= (i + 1)**2 * price
    return total


def exact(n, a, b, c, bonus=7):
    total = 0
    for i in range(n):
        price = bonus if a * i**2 + c == b * i else 0
        total += price * (i + 1)
    return total


def peak(n, span, cutoff):
    total = 0
    for i in range(n):
        price = 9 if i * (span - i) > cutoff else 2
        total += price * (i + 1)
    return total


def parallel(n, shift, slope, base):
    total = 11
    for i in range(n):
        price = 8 if (i + shift)**2 >= i**2 + slope * i + base else 3
        total += price
    return total


def adjustment(n, left, right, units):
    total = 0
    for i in range(n):
        price = 5 if (i - left) * (i - right) != 0 else 60 // units
        total += price
    return total


def annulus(n, center, limit):
    total = 0
    for i in range(n):
        price = 7 if 0 < (i - center)**2 <= limit else -4
        total += price
    return total


def cases():
    scale = 10**9 + 7
    return [
        (strict, (0, None, None), {}),
        (strict, (1, 0, 0), {"cutoff": 1}),
        (strict, (513, 0, 512), {}),
        (strict, (513, 127, 383), {"cutoff": -255}),
        (strict, (513, 383, 127), {"cutoff": -254}),
        (strict, (513, 204, 205), {}),
        (strict, (513, 204, 206), {}),
        (strict, (513, 250-scale, 250+scale), {"cutoff": 1-scale**2}),
        (strict, (513, 99.5, 200.5), {}),
        (strict, (4, None, 2), {}),
        (strict, (7.0, 2, 4), {}),
        (band, (511, 1, 255, 0), {}),
        (band, (511, 2, 505, 0), {}),
        (band, (511, -2, -505, 1), {}),
        (band, (511, 1, 511, 1), {}),
        (band, (511, 0, 0, -1), {}),
        (band, (511, scale, scale*257 + 1, 0), {}),
        (band, (511, scale, scale*257 + 1, (scale-1)**2), {}),
        (exact, (601, 1, 600, 113*487), {}),
        (exact, (601, -1, -600, -113*487), {"bonus": -3}),
        (exact, (601, 1, 600, 300**2), {"bonus": 1.5}),
        (exact, (601, 0, 3, 45), {"bonus": True}),
        (exact, (601, 0, 0, 0), {}),
        (exact, (601, 1, 0, 1), {"bonus": None}),
        (exact, (601, 1, 600, 0), {}),
        (exact, (601, 1, 600, 0), {"bonus": None}),
        (peak, (641, 640, 320**2 - 1), {}),
        (peak, (641, 640, 320**2), {}),
        (peak, (642, 641, 320*321 - 1), {}),
        (parallel, (512, scale, 2*scale, scale**2), {}),
        (parallel, (512, scale, 2*scale + 1, scale**2 - 255), {}),
        (parallel, (512, scale, 2*scale - 1, scale**2 + 255), {}),
        (adjustment, (500, 500, 900, 0), {}),
        (adjustment, (500, 499, 900, 0), {}),
        (adjustment, (500, 10, 450, 2), {}),
        (annulus, (511, 255, 16), {}),
        (annulus, (511, 255, 0), {}),
    ]
