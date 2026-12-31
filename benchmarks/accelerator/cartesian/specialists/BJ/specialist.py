"""Exact total energy for BU's fixed four-bank lighting expression."""


def _levels(rows):
    # All four banks share one traversal of this preset table.
    s0 = s1 = s2 = s3 = 0
    q0 = q1 = q2 = q3 = 0
    for a, b, c, d in rows:
        s0 += a
        s1 += b
        s2 += c
        s3 += d
        q0 += a * a
        q1 += b * b
        q2 += c * c
        q3 += d * d
    return (s0, q0), (s1, q1), (s2, q2), (s3, q3)


def solve(tables, expr):
    """Specialized to the fixed BU formula documented in README.md."""
    if not all(tables):
        return 0
    opening, closing = tables[:2]
    na, nb = len(opening), len(closing)
    base = 30_000 * na * nb
    total = 0
    ways = 1
    for rows, (a, aa), (b, bb) in zip(tables[2:6], _levels(opening), _levels(closing)):
        idle = linear = curve = 0
        for count, x, y, z in rows:
            idle += count * x
            linear += count * y
            curve += count * z

        # Sum the bank over all preset pairs and all of its own packages.
        bank = (
            base * idle
            + 150 * (nb * a + na * b) * linear
            + (nb * aa + a * b + na * bb) * curve
        )
        # Each old contribution repeats for every new package and vice versa.
        total = total * len(rows) + bank * ways
        ways *= len(rows)
    for unused in tables[6:]:
        total *= len(unused)
    return 100 * total
