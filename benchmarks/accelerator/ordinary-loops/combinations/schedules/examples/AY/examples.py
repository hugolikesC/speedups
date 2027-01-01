"""Count controller ticks when two factory screens show the same assembly step.

Each screen repeats the same sequence of numbered diagrams, holding each
for its own fixed number of ticks. A signed offset locates the screen in
its rotation at the start of the observation.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _rotation(hold, m, offset):
    """Lay out one rotation in cells and start it at the given phase."""
    cells = [step for step in range(m) for _ in range(hold)]
    cut = offset % len(cells)
    return cells[cut:] + cells[:cut]


def _case(n, scale, x, y, m, left, right):
    # At tick k*scale + r, 0 <= r < scale, the first quotient is
    # floor((k + left)/x). The fractional cell cannot cross a boundary,
    # even for a negative offset. The same argument applies on the right.
    # The coprime holds x and y give a joint period of m*x*y cells.
    first = _rotation(x, m, left) * y
    second = _rotation(y, m, right) * x
    matches = [p == q for p, q in zip(first, second)]

    cells, extra = divmod(n, scale)
    cycles, tail = divmod(cells, len(matches))
    answer = scale * (cycles * sum(matches) + sum(matches[:tail]))
    if matches[tail]:
        answer += extra
    return n, scale * x, scale * y, m, scale * left, scale * right, answer


def examples():
    # With phases -1 and -3 the screens disagree in cell 2, agree in
    # cell 3 and disagree in cell 4. The pattern repeats every 60 cells.
    scale = 10**12 + 39
    start = (11 * 60 + 3) * scale
    end = start + scale
    return [
        _case(0, 97, 2, 3, 5, -1, 1),
        _case(1, 37, 3, 5, 7, -1, -2),
        _case(58, 19, 3, 5, 4, -1, -3),
        _case(1999, 11, 2, 7, 3, -8, 6),
        _case(2000, 10**14, 5, 3, 3, -10, 0),
        _case(start - 1, scale, 3, 5, 4, -1, -3),
        _case(start, scale, 3, 5, 4, -1, -3),
        _case(start + 1, scale, 3, 5, 4, -1, -3),
        _case(end - 1, scale, 3, 5, 4, -1, -3),
        _case(end + 1, scale, 3, 5, 4, -1, -3),
        _case(10**15 - 37, 10**8, 5, 2, 9, -(10**7), 10**7),
        _case(10**15, 10**14, 1, 10, 8, -10, 9),
        _case(10**15 - 1, 10**15, 1, 1, 2, -1, 1),
        _case(10**15, 2**40, 7, 11, 13, -231, 527),
        _case(10**15 - 1, 999_983, 11, 4, 7, -123456, 765432),
        _case(10**14 + 5, 1_000_000_007, 2, 9, 1, 9999, -9777),
    ]
