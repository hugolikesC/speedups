"""Exact stress cases for nested ranges with empty prefixes."""

from math import comb


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))
    cap = 10**15

    # A range of size one forces x = 0, so even a huge y cannot admit z.
    pinned = ((1,), (cap, 8), (0, 8, 0), (cap, 6, 0, 0))
    pinned_value = ("*", ("+", y, 1), ("+", w, 1))

    # For x > y > z > w > v the summand is -120 C(v+5,5).
    # In a ten-element subset of range(n+5) let v+5 be the sixth
    # element. The four larger elements are w+5, z+5, y+5, x+5.
    tail = ((0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    weight = -1
    for shift in range(1, 6):
        weight = ("*", weight, ("+", v, shift))
    n = cap - 17

    # For each y the sum of z - 4y over 0 <= z < 8y is -4y.
    # With t = x+1, summing over y = 0,...,t gives -2(t^3+t^2).
    m = 10**12 + 37
    reset_value = ("*", ("-", z, ("*", 4, y)), ("+", x, 1))
    squares = m * (m + 1) * (2 * m + 1) // 6
    cubes = (m * (m + 1) // 2) ** 2

    # Three prefixes admit z = 0 and one admits z = 1 as well.
    # With T(a) = a(a+1)/2 the sum is 3 T(cap) - 3 T(cap+8).
    joint_value = ("*", ("+", w, 1), ("-", 1, ("*", 4, z)))

    return (
        ("empty-root", ((0,), (cap, 8), (cap, 7, 8),
                        (cap, 8, 0, 8), (cap, 8, 8, 8, 8)), -1_000_000, 0),
        ("empty-second", ((cap,), (0, 0), (cap, 8, 2)), ("+", x, 1), 0),
        ("pinned-source", pinned, pinned_value, 0),
        ("chain-short", ((4,),) + tail, weight, 0),
        ("chain-single", ((5,),) + tail, weight, -120),
        ("chain-large", ((n,),) + tail, weight, -120 * comb(n + 5, 10)),
        ("reset-per-parent", ((m,), (2, 1), (0, 0, 8)), reset_value,
         -2 * (squares + cubes)),
        ("joint-zero", ((2,), (2, 0), (0, 1, 1), (cap, 0, 0, 8)),
         joint_value, -24 * cap - 108),
    )
