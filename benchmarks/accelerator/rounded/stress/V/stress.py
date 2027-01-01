"""Slopes with numerator m*d - 1 give y = m*x + floor((b-x)/d)."""


def _squares(k):
    return k * (k + 1) * (2 * k + 1) // 6


def _blocks(m, d, count):
    # For b = -1, write x = j*d - s with j from 1 to count and s from
    # 1 to d. Then y = m*x - j and x*y*(y-m*x) = j^2*x - m*j*x^2.
    s1 = d * (d + 1) // 2
    s2 = _squares(d)
    j1 = count * (count + 1) // 2
    j2 = _squares(count)
    j3 = j1 * j1
    first = d * d * j3 - s1 * j2
    second = d**3 * j3 - 2 * d * s1 * j2 + s2 * j1
    return first - m * second


def cases():
    # Five adjustments of -1 followed by four of -2, including y(0) = -1.
    m = 10**14
    opening = (9, 5 * m - 1, -1, 5, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))

    # In x^2*(y-m*x), each exact multiple still belongs to the prior block.
    m2 = 10**6
    ties = (256, 127 * m2 - 1, 0, 127, (0, 0, 0, 0, 0, 0, -m2, 1, 0, 0))
    stepped = _squares(127) - 2 * _squares(254) - 3 * 255**2

    # Only the final x incurs a decrement. All other y^2*(y-m*x) vanish.
    n = 10**12
    tail = (n, 1000 * n - 1, n - 2, n, (0, 0, 0, 0, 0, 0, 0, 0, -1000, 1))
    final_y = 1000 * (n - 1) - 1

    d = 999999937
    count = 1000000
    blocks = (count * d, m2 * d - 1, -1, d, (0, 0, 0, 0, 0, 0, 0, -m2, 1, 0))
    return (
        ("opening", opening, 36 * m - 13),
        ("ties", ties, stepped),
        ("tail", tail, -final_y**2),
        ("blocks", blocks, _blocks(m2, d, count)),
    )
