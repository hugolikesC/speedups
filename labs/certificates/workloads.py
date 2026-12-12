"""Generated inputs with exact answers known by construction."""
from random import Random

from certificates import _P


def matrix_cases(rng, n=18, width=44, transpose=False):
    """A border changes the determinant by a known scalar factor."""
    def sample():
        return rng.randrange(-(1 << width), 1 << width)

    b = [[sample()//4 for _ in range(n-1)] for _ in range(n-1)]
    for i, row in enumerate(b):
        row[i] = (n << width) + abs(sample())  # strict row and column dominance
    y = [sample() for _ in b]
    y[0] |= 1
    z = [rng.choice((-3, -2, -1, 1, 2, 3)) for _ in b]

    def border(delta, coefficients):
        rows = [tuple(row)+(sum(x*c for x,c in zip(row, coefficients)),)
                for row in [*b, y]]
        rows[-1] = rows[-1][:-1]+(rows[-1][-1]+delta,)
        m = tuple(zip(*rows)) if transpose else tuple(rows)
        return m, delta != 0

    def larger(low, high):
        bits = rng.randint(low, high)
        return [rng.choice((-1, 1))*rng.randrange(1 << (bits-1), 1 << bits), *z[1:]]

    elusive = larger(64, 80)
    medium = border(0, larger(20, 27))
    rows = rng.sample(medium[0], n)
    cols = rng.sample(range(n), n)
    shuffled = tuple(tuple(row[j] for j in cols) for row in rows)
    return {
        "easy": border(1, z),
        "linked": border(0, z),
        "collision": border(_P, z),
        "deep-collision": border(_P**5, z),
        "medium": medium,
        "large": border(0, larger(33, 42)),
        "permuted": (shuffled, False),
        "unresolved": border(_P**6, elusive),
        "hidden": border(0, elusive),
    }


def total_cases(rng, n=128, width=80):
    """Telescoping rational adjustments to integer amounts."""
    terms = []
    total = 0
    widths = [width or rng.choice((16, 32, 48, 72, 112)) for _ in range(n)]
    d = [rng.randrange(1 << (w-1), 1 << w) | 1 for w in widths]
    r = [rng.randrange(1, x) for x in d]
    for i in range(n):
        whole = rng.randrange(-50, 51)
        total += whole
        b = d[i-1]*d[i]
        terms.append((whole*b + r[i-1]*d[i] - r[i]*d[i-1], b))
    rng.shuffle(terms)
    a, b = terms[0]
    sign = rng.choice((-1, 1))

    def offset(delta):
        return ((a+delta, b), *terms[1:]), total+delta//b

    return {"easy": offset(sign*(b//3)), "boundary": offset(sign), "integer": offset(0)}


def batches(seed):
    rng = Random(seed)
    amounts = Random(seed+2)
    matrix_mix = ("easy", "linked", "medium", "permuted", "easy",
                  "large", "linked", "easy", "hidden", "easy")
    total_mix = ("easy", "boundary", "easy", "integer", "easy",
                 "boundary", "easy", "easy", "boundary", "easy")
    groups = {"matrix": {}, "total": {}}
    widths = (16, 32, 48, 72, 112)
    for i in range(10):
        width = widths[i % 5]
        a = matrix_cases(rng, transpose=bool(i % 2))
        a["small"] = matrix_cases(rng, 4, 6)["easy"]
        a["zero-column"] = tuple((0, *row[1:]) for row in a["easy"][0]), False
        # A large final pivot divisible by p^6 is cheap to handle directly.
        triangular = [tuple([0]*i + [1] + list(row[i+1:]))
                      for i,row in enumerate(a["easy"][0])]
        triangular[-1] = triangular[-1][:-1] + (_P**6,)
        a["triangular"] = tuple(triangular), True
        b = total_cases(rng, width=width)
        b["varied"] = total_cases(rng, width=None)["boundary"]
        b["cap"] = total_cases(rng, n=48, width=160)["boundary"]
        b["small"] = total_cases(rng, 4, 8)["easy"]
        values = [amounts.randrange(-10**7, 10**7) for _ in range(127)]
        values.append((-sum(values)) % 10000)
        b["common"] = tuple((v, 10000) for v in values), sum(values)//10000
        for group, cases in (("matrix", a), ("total", b)):
            for kind, item in cases.items():
                groups[group].setdefault(kind, []).append(item)
    # Cross the same mixture with both matrix orientations and every
    # denominator width. Each point uses a new input.
    groups["matrix"]["mixed"] = [matrix_cases(rng, transpose=t)[label]
                                  for t in (False, True) for label in matrix_mix]
    groups["total"]["mixed"] = [total_cases(rng, width=w)[label]
                                 for w in widths for label in total_mix]
    for group in groups.values():
        rng.shuffle(group["mixed"])
    return groups
