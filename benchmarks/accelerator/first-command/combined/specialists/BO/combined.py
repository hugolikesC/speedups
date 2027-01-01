"""Exact totals for protective film and shipment costs on stepped shelving."""

from math import gcd, isqrt


def solve_curve(data):
    n, (_, copies, (_, _, faces)) = data
    # The test polynomial is panel area minus bench area. It starts
    # negative and increases strictly. Equality still needs only one face.
    _, _, a, b, c, _, _ = faces
    single = min(n, 1 + (isqrt(b * b - 4 * a * c) - b) // (2 * a))

    # Height is proportional to x+1, so area is (x+1)*(a*x + b-a).
    # Summing the first k areas gives k*(k+1)*(3*(b-a)+2*a*(k-1))/6.
    base = 3 * (b - a)
    all_bays = n * (n + 1) * (base + 2 * a * (n - 1))
    one_face = single * (single + 1) * (base + 2 * a * (single - 1))
    return copies * (2 * all_bays - one_face) // 6


def solve_rounded(data):
    n, panels, _, capacity, costs = data
    # The only charges are sleeves per kit and whole or partial crates.
    sleeves = costs[0] * n * (n + 1) // 2
    common = gcd(panels, capacity)
    p, d = panels // common, capacity // common
    blocks, tail = divmod(n, d)

    # Shipment i needs ceil(p*i/d) crates. In the first block of d,
    # i and d-i sum to p+1 crates for 0<i<d, and shipment d needs p.
    # Each subsequent block adds p crates per shipment.
    crates = blocks * (blocks * p * d + p + d - 1) // 2

    # In the tail, floor(j*d/p) shipments need no more than j extra
    # crates. Subtract those missing layers, at most nine iterations.
    layers = (p * tail + d - 1) // d
    crates += tail * (blocks * p + layers)
    for j in range(1, layers):
        crates -= j * d // p
    return sleeves + costs[2] * crates
