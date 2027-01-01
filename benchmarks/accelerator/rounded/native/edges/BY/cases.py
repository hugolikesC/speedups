"""Isolate the first and second position moments of signed floor heights."""


def cases():
    limit = 10**15
    charge = 10**6
    cut = 1 << 20
    # With slope -1/d and intercept (d-1)/d, only x=d has height -1.
    # One charge reaches the register limit in each of these last columns.
    linear = 1 << 43
    square = 1 << 22
    probes = (
        (1, limit, -limit, 1, charge, -charge),
        (8, 1024, -4096, 1, -charge, charge),
        (8, 1024, -4097, 1, -charge, charge),
        (19, -13, 52, 26, 1, -1),
        (37, -5, 35, 13, -97, 113),
        (cut, 0, -1, limit, charge, charge),
        (cut + 1, limit - 1, -limit, limit, -charge, -charge),
        (linear + 1, -1, linear - 1, linear, 1 << 19, -charge),
        (square + 1, -1, square - 1, square, -charge, 1 << 18),
        (limit, -limit, limit, 1, -charge, charge),
        (limit, -618033988749895, 1 - limit, limit, charge, -charge),
        (limit, 618033988749895, -limit, limit - 1, -charge, charge),
    )
    return tuple(
        (n, a, b, d, (0, 0, 0, 0, xy, 0, 0, xxy, 0, 0))
        for n, a, b, d, first, second in probes
        for xy, xxy in ((first, 0), (0, second))
    )
