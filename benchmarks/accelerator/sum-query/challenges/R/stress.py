"""Small integer sums whose filters reach past an intervening loop."""


def cases():
    starts = ((-2, 4, 0, 0), (1, 3, 0, 0))
    rates = ((1, 2, 0, 0), (1, -1, 0, 0))
    ends = ((-2, 5, 0, 0), (-2, 5, 0, 0), (1, -4, 0, 0))
    yield (
        "lookup",
        "sum(start[1] * rate[1] * end[1] for start in starts for rate in rates for end in ends if end[0] == start[0])",
        {"starts": starts, "rates": rates, "ends": ends},
        sum(start[1] * rate[1] * end[1]
            for start in starts for rate in rates for end in ends if end[0] == start[0]),
    )

    bases = ((-1, 3, 0, 0), (2, -2, 0, 0))
    steps = ((1, 4, 0, 0), (2, -1, 0, 0))
    caps = ((0, 0, -1, 0), (0, 0, 2, 0), (0, 0, 3, 0))
    yield (
        "strict",
        "sum((step[1] - base[1]) * (cap[2] - base[0] + 1) for base in bases for step in steps if step[0] >= base[0] for cap in caps if base[0] < cap[2])",
        {"bases": bases, "steps": steps, "caps": caps},
        sum((step[1] - base[1]) * (cap[2] - base[0] + 1)
            for base in bases for step in steps if step[0] >= base[0]
            for cap in caps if base[0] < cap[2]),
    )

    levels = ((-3, 0, 0, 0), (1, 0, 0, 0))
    bands = ((-2, 0, 0, 0), (1, 0, 0, 0), (1, 0, 0, 0))
    draws = ((1, 0, 0, 0), (1, 0, 0, 0), (-2, 0, 0, 0))
    masks = ((-2, 0, 0, 0), (-2, 0, 0, 0), (1, 0, 0, 0), (4, 0, 0, 0))
    yield (
        "exclude",
        "sum(1 for level in levels for band in bands if level[0] <= band[0] for draw in draws for mask in masks if mask[0] != band[0])",
        {"levels": levels, "bands": bands, "draws": draws, "masks": masks},
        sum(1 for level in levels for band in bands if level[0] <= band[0]
            for draw in draws for mask in masks if mask[0] != band[0]),
    )

    pairs = ((-1, 1, 0, 0), (2, 3, 0, 0))
    samples = ((1, 0, 0, 5), (3, 0, 0, -2))
    biases = ((1, 0, 5, 0), (2, 0, -1, 0))
    limits = ((2, 0, 0, 0), (3, 0, 0, 0))
    yield (
        "crossed",
        "sum((pair[1] + bias[2]) * (sample[3] - limit[0]) for pair in pairs for sample in samples for bias in biases if bias[0] <= pair[0] for limit in limits if limit[0] > sample[0])",
        {"pairs": pairs, "samples": samples, "biases": biases, "limits": limits},
        sum((pair[1] + bias[2]) * (sample[3] - limit[0])
            for pair in pairs for sample in samples
            for bias in biases if bias[0] <= pair[0]
            for limit in limits if limit[0] > sample[0]),
    )

    roots = ((1, 0, 0, 0), (3, 0, 0, 0))
    arcs = ((1, 0, 0, -2), (1, 0, 0, 3), (3, 0, 0, 1))
    costs = ((0, 1, 0, 2), (0, 3, 0, 4))
    bounds = ((0, 0, -1, 0), (0, 0, 1, 0), (0, 0, 3, 0))
    yield (
        "branch",
        "sum((arc[3] - bound[2] + 1) * cost[3] for root in roots for arc in arcs if arc[0] == root[0] for cost in costs if root[0] == cost[1] for bound in bounds if arc[3] >= bound[2])",
        {"roots": roots, "arcs": arcs, "costs": costs, "bounds": bounds},
        sum((arc[3] - bound[2] + 1) * cost[3] for root in roots
            for arc in arcs if arc[0] == root[0]
            for cost in costs if root[0] == cost[1]
            for bound in bounds if arc[3] >= bound[2]),
    )

    H = ((-10, -1000000, 0, 0), (5, 1000000, 0, 0))
    A = ((5, 2, 0, 0), (5, -1, 0, 0))
    B = ((5, 1, 0, 0), (5, 1, 0, 0))
    C = ((0, -1, 0, 0),)
    D = ((1, 1, 0, 0),)
    E = ((2, -1, 0, 0),)
    F = ((5, 1, 0, 0),)
    T = ((-10, 1000000, 0, 0), (5, -1000000, 0, 0))
    yield (
        "distant",
        "sum(h[1] * h[1] * h[1] * a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * t[1] for h in H for a in A for b in B for c in C for d in D for e in E for f in F for t in T if h[0] == t[0])",
        {"H": H, "A": A, "B": B, "C": C, "D": D, "E": E, "F": F, "T": T},
        sum(h[1] * h[1] * h[1] * a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * t[1]
            for h in H for a in A for b in B for c in C for d in D
            for e in E for f in F for t in T if h[0] == t[0]),
    )

    marks = ((5, 0, 0, 0), (5, 0, 0, 0))
    shifts = ((1, 0, 0, 0), (-1, 0, 0, 0))
    amounts = ((5, 4, 0, 0), (5, -1, 0, 0))
    yield (
        "blocked",
        "sum(-3 * amount[1] for mark in marks for shift in shifts for amount in amounts if mark[0] != amount[0])",
        {"marks": marks, "shifts": shifts, "amounts": amounts},
        sum(-3 * amount[1] for mark in marks for shift in shifts
            for amount in amounts if mark[0] != amount[0]),
    )

    lefts = ((1, 0, 0, 0), (2, 0, 0, 0))
    middle = ()
    rights = ((3, 0, 0, 0), (1, 0, 0, 0))
    yield (
        "empty",
        "sum(right[0] + left[0] for left in lefts for mid in middle for right in rights if right[0] >= left[0])",
        {"lefts": lefts, "middle": middle, "rights": rights},
        sum(right[0] + left[0] for left in lefts for mid in middle
            for right in rights if right[0] >= left[0]),
    )
