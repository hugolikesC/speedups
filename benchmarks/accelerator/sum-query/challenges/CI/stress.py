"""Eight direct sums with nested additions and explicit grouping."""


def cases():
    readings = ((10, -4, 2, -1), (10, -4, 2, -1), (-3, 4, 0, 1))
    source = "sum((r[0] + (r[1] + (r[2] + (r[3] + (-2))))) for r in readings)"
    expected = sum((r[0] + (r[1] + (r[2] + (r[3] + (-2))))) for r in readings)
    yield "drift", source, {"readings": readings}, expected

    costs = ((2, -1, 3, 0), (-1, 5, 2, 2))
    rates = ((3, 4, -2, 0), (3, 0, -2, 0), (2, 1, 0, -1))
    source = "sum((((((((x[0] + y[0]) + x[1]) + y[1]) + x[2]) + y[2]) + x[3]) + y[3]) + (-5) for x in costs for y in rates if x[2] == y[0])"
    expected = sum((((((((x[0] + y[0]) + x[1]) + y[1]) + x[2]) + y[2]) + x[3]) + y[3]) + (-5) for x in costs for y in rates if x[2] == y[0])
    yield "carry", source, {"costs": costs, "rates": rates}, expected

    plans = ((30, 2, 3, 5), (20, -1, 4, 2))
    fees = ((5, 2, 1, 1), (6, 3, 1, 2), (1, 0, 1, 5))
    source = "sum(p[0] - (p[1] + (q[0] + (q[1] + (p[2] + (q[2] + 1))))) for p in plans for q in fees if q[3] < p[3])"
    expected = sum(p[0] - (p[1] + (q[0] + (q[1] + (p[2] + (q[2] + 1))))) for p in plans for q in fees if q[3] < p[3])
    yield "debit", source, {"plans": plans, "fees": fees}, expected

    samples = ((2, -1, 0, 1), (4, 1, 5, 0))
    biases = ((2, 1, 0, 0), (-1, 0, 0, 0), (-1, 0, 0, 0))
    source = "sum((p[0] + (p[1] + (q[0] + (-3)))) * (p[0] + (p[1] + (q[0] + (-3)))) for p in samples for q in biases if p[3] >= q[1])"
    expected = sum((p[0] + (p[1] + (q[0] + (-3)))) * (p[0] + (p[1] + (q[0] + (-3)))) for p in samples for q in biases if p[3] >= q[1])
    yield "squared", source, {"samples": samples, "biases": biases}, expected

    parts = ((1, 2, 3, 4), (-1, 2, 3, 4))
    gains = ((1, 1, 1, 1), (2, 2, 0, -1))
    scales = ((3, -1, 1, 1), (0, 1, 1, -2))
    source = "sum((u[0] + v[0]) * ((u[1] + v[1]) * ((u[2] + v[2]) * ((u[3] + v[3]) * ((w[0] + w[1]) * (w[2] + w[3]))))) for u in parts for v in gains if v[0] != u[0] for w in scales if w[0] > u[1])"
    expected = sum((u[0] + v[0]) * ((u[1] + v[1]) * ((u[2] + v[2]) * ((u[3] + v[3]) * ((w[0] + w[1]) * (w[2] + w[3]))))) for u in parts for v in gains if v[0] != u[0] for w in scales if w[0] > u[1])
    yield "products", source, {"parts": parts, "gains": gains, "scales": scales}, expected

    heads = ((1, 0, 1, 1),)
    tails = ((0, 1, 0, 1), (1, 1, 0, 0))
    source = "sum(t[0] + 2 * (t[1] + 2 * (t[2] + 2 * (t[3] + 2 * (u[0] + 2 * (u[1] + 2 * (u[2] + 2 * (u[3] + 1))))))) for t in heads for u in tails if u[3] <= t[3])"
    expected = sum(t[0] + 2 * (t[1] + 2 * (t[2] + 2 * (t[3] + 2 * (u[0] + 2 * (u[1] + 2 * (u[2] + 2 * (u[3] + 1))))))) for t in heads for u in tails if u[3] <= t[3])
    yield "horner", source, {"heads": heads, "tails": tails}, expected

    bases = ((1, 2, 1000000, 0),)
    corrections = ((3, 4, -1000000, 0),)
    weights = ((5, 6, 1000000, 0), (-1, -2, 1000000, 0))
    source = "sum(x[2] * (x[0] + (y[0] + (z[0] + (x[1] + (y[1] + z[1]))))) * y[2] * z[2] for x in bases for y in corrections for z in weights)"
    expected = sum(x[2] * (x[0] + (y[0] + (z[0] + (x[1] + (y[1] + z[1]))))) * y[2] * z[2] for x in bases for y in corrections for z in weights)
    yield "wide", source, {"bases": bases, "corrections": corrections, "weights": weights}, expected

    posts = ((1, 2, 5, 0),)
    entries = ((2, 1, 5, 0), (2, 1, 5, 0))
    offsets = ((8, 6, 0, 0), (6, 8, 0, 0))
    adjustments = ((0, 0, 0, 0),)
    source = "sum((a[0] + (b[0] + (c[0] + (d[0] + 1)))) - ((((a[1] + b[1]) + c[1]) + d[1]) + 1) for a in posts for b in entries if a[2] == b[2] for c in offsets for d in adjustments if d[2] <= a[2])"
    expected = sum((a[0] + (b[0] + (c[0] + (d[0] + 1)))) - ((((a[1] + b[1]) + c[1]) + d[1]) + 1) for a in posts for b in entries if a[2] == b[2] for c in offsets for d in adjustments if d[2] <= a[2])
    yield "cancel", source, {"posts": posts, "entries": entries, "offsets": offsets, "adjustments": adjustments}, expected
