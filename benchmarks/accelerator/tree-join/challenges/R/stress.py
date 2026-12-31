"""Eight small join trees that preserve every occurrence of a repeated row."""


def cases():
    lo, hi = -(1 << 31), (1 << 31) - 1

    # Some positions reference the same tuple. Another holds an equal copy.
    a = (2, 9, -3, 0)
    b = (2, 9, 4, 0)
    block = (a, b, (0, 9, 0, 0), a, tuple(list(a)), b, a, (-4, 9, 4, 0))
    yield "copies_root_positions", (block * 4,), (), 2

    # Both labels must see all four matching child positions on every visit.
    a, b = (2, 42, 0, lo), (-3, 42, 0, hi)
    root = (b, a, (5, 99, 0, 0), b, a, b)
    hit, miss = (-2, 0, 42, 9), (5, 0, -42, 9)
    child = (hit, miss, (1, 0, 42, 9), hit, miss, hit)
    yield "copies_shared_groups", (root, child), ((0, 1, 2),), 3

    # The same position may be selected in two independent child roles.
    root = ((2, -7, 3, 3), (-2, 0, 5, 5), (3, 9, 3, 5))
    p, q = (-1, 3, 20, 9), (2, 5, 24, 9)
    side = (p, q, p, q, p)
    yield "copies_sibling_roles", (root, side, side), ((0, 2, 1), (0, 3, 1)), 1

    # The same table plays three roles, with the join direction reversed.
    x, y, z = (1, 0, 1, -1), (2, 1, 2, 0), (-3, 2, 0, 1)
    cycle = (x, y, x, z, y, x)
    yield "copies_reverse_chain", (cycle,) * 3, ((0, 2, 1), (1, 1, 2)), 3

    # Three rows cancel for key 5. Both copies at key 8 have zero weight.
    a = (2, 0, 5, -1)
    root = (a, (-1, 7, 5, 1), a, (3, 0, 8, 0))
    x, y, z = (1, 5, 6, 6), (-2, 5, 6, 6), (0, 8, 5, 5)
    p, q = (3, 6, 5, 0), (-2, 5, 8, 0)
    tables = (root, (x, z, y, z, x), (p, q, p, q, p))
    yield "copies_zero_subtotals", tables, ((0, 2, 1), (1, 2, 1)), 3

    # At key 8, different rows satisfy the two branches separately.
    a, b, c = (1, -2, 5, 12), (2, 8, 5, 12), (1, 0, 8, 12)
    u, v, w = (3, 5, 7, 8), (1, 5, 7, 9), (-2, 5, 6, 8)
    p, q = (4, 8, 7, 9), (5, 8, 6, 8)
    inner = (p, u, w, v, q, u, p, q)
    tables = ((a, c, b, c, a), inner, ((-1, 7, 11, 0),) * 2, ((2, 8, 12, 0),) * 3)
    yield "copies_split_matches", tables, ((0, 2, 1), (1, 2, 1), (1, 3, 1)), 1

    # The negative label has an odd total beyond exact binary64 integers.
    k = 1 << 20
    a = (hi, hi, 0, lo)
    root = (a, (lo, hi, 0, hi), (hi - 2, hi, 0, lo), a)
    p = (k, 1, hi, 1)
    child = (p, p, (k - 1, 1, hi, 1), p)
    yield "copies_odd_total", (root, child), ((0, 1, 2),), 3

    # Every nonroot table doubles the number of choices for each root row.
    a, b = (1, 0, -9, 0), (-1, 0, 9, 0)
    root = (a, b) * 4 + (a,)
    twins = ((-2, 0, 0, 0),) * 2
    edges = tuple(((i - 1) // 2, 1, 1) for i in range(1, 12))
    yield "copies_twelve_tables", (root,) + (twins,) * 11, edges, 2
