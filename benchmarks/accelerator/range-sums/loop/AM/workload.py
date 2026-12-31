"""Overlap of scheduled departures on a corridor with staggered termini."""

from random import Random


SOURCE = "sum((trunk + shorter * extension) * (runs + shorter * extra) * (runs + longer * extra) for longer in range(n) for shorter in range(longer))"


def generate(seed, n):
    """Lengths are metres and frequencies are one-way departures per day."""
    rng = Random(seed)
    return {
        "n": n,
        "trunk": rng.choice((800, 1200, 1600, 2400, 3500)),
        "extension": rng.choice((150, 250, 400, 500, 750)),
        "runs": rng.randint(4, 18),
        "extra": rng.randint(0, 3),
    }


def direct(params):
    n = params["n"]
    trunk = params["trunk"]
    extension = params["extension"]
    runs = params["runs"]
    extra = params["extra"]
    return sum((trunk + shorter * extension) * (runs + shorter * extra) * (runs + longer * extra)
               for longer in range(n) for shorter in range(longer))


def specialist(params):
    n = params["n"]
    if n < 2:
        return 0
    trunk = params["trunk"]
    extension = params["extension"]
    runs = params["runs"]
    extra = params["extra"]
    if not extra:
        return n * (n - 1) * runs * runs * (3 * trunk + (n - 2) * extension) // 6

    # For longer line i, shorter lines supply a weighted distance of
    # u C(i,1) + v C(i,2) + 2w C(i,3), before including i's departures.
    u = trunk * runs
    w = extension * extra
    v = trunk * extra + extension * runs + w

    # Multiply by runs + i*extra and sum over i. Each coefficient below
    # now multiplies C(n,k) for k from two through five.
    pair = u * (runs + extra)
    triple = v * (runs + 2 * extra) + 2 * extra * u
    quartet = 2 * w * (runs + 3 * extra) + 3 * extra * v
    quintet = 8 * extra * w
    tail = 5 * quartet + (n - 4) * quintet
    middle = 20 * triple + (n - 3) * tail
    return n * (n - 1) * (60 * pair + (n - 2) * middle) // 120
