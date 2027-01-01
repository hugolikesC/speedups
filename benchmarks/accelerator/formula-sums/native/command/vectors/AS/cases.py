"""Signed charges for batch counters with large scales and fixed readings.

The eight scales are one more than consecutive multiples of 210. Any
common factor of two scales would divide their difference, whose prime
factors all divide 210. Thus the scales are pairwise coprime. Nonzero
steps are also coprime to their scale. Constant readings test both sides
of a bundle boundary, including negative readings just below a multiple.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    start = rng.randint(10**12, 2 * 10**12)
    short = (0, 1, 2, 7, 16, 37, 61, 80)
    amounts = (
        "rate * {q} + x",
        "x * {q} - rate * {q}",
        "({q} - x)**2 + rate * {q}",
        "{q}**3 + rate * x",
        "rate * x**2 * {q} - {q}**2",
        "x * {q}**2 - rate * x**2",
        "({q} + x)**3 - rate * {q}",
        "rate * ({q} - 1) * ({q} + 1) + x",
    )
    for i in range(8):
        d = 210 * (start + i) + 1
        long = (d - 1, d, d + 1, 2 * d - 1, 2 * d, 2 * d + 1, limit - 1, limit)
        near = (1, -1, d - 1, 1 - d, d + 1, -d - 1, 2 * d - 1, 1 - 2 * d)
        fixed = (-d - 1, -d, -d + 1, -1, 0, d - 1, d, d + 1)
        steps = (2**rng.randint(44, 49), -limit, near[i], 0)
        for j, step in enumerate(steps):
            k = (i + 2 * j) % 8
            if step:
                # Put the middle reading on or one unit from a boundary.
                base = (-step * (short[k] // 2)) % d
                base += (i % 3) - 1 - (k % 2) * d
            else:
                base = fixed[i]

            params = {"base": base, "rate": rng.randint(2, 17)}
            literal = step in (-1, 1) or (step == 0 and i % 2 == 0)
            slope = str(step) if literal else "step"
            scale = "scale" if i % 4 < 2 else str(d)
            if slope == "step":
                params["step"] = step
            if scale == "scale":
                params["scale"] = d
            q = f"(({slope} * x + base) // {scale})"
            amount = amounts[(i + j) % 8].format(q=q)
            source = f"sum({amount} for x in range(n))"
            for n in (short[k], long[k]):
                yield source, dict(params, n=n)
