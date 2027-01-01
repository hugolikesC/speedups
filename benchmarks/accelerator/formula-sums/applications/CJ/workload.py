"""Estimate catalog migration work in microseconds.

Each move transfers one listing from the old catalog to the new one.
The importer checks the incoming listing against every listing already
in the new catalog. When the two catalogs are exactly equal in size
after a move, it also checks every old listing against every new one.
At that instant the number of cross-catalog pairs is the square of the
new catalog size. This single audit can cost as much as all the imports.
"""

from random import Random


def generate(seed, n, h):
    """Choose an even combined inventory and per-operation costs."""
    rng = Random(seed)
    # Up to 65 listings are already in the destination. Matching the
    # parity of n gives exactly one mid-migration audit for n >= 2.
    initial = n % 2 + 2 * rng.randint(0, min(32, n // 12))
    probe = rng.randint(2, 9)
    params = {
        "n": n,
        "initial": initial,
        "move": rng.randint(30, 200),
        "probe": probe,
        "pair": rng.randint(2 * probe, 3 * probe),
    }
    source = (
        "sum(move + probe*(initial + x) + pair*(initial + x + 1)**2 "
        "if initial + x + 1 == n - x - 1 "
        "else move + probe*(initial + x) for x in range(n))"
    )
    return source, params


def direct(params):
    n, initial = params["n"], params["initial"]
    move, probe, pair = params["move"], params["probe"], params["pair"]
    total = 0
    for x in range(n):
        before = initial + x
        after = before + 1
        charge = move + probe * before
        if after == n - x - 1:
            charge += pair * (after * after)
        total += charge
    return total
