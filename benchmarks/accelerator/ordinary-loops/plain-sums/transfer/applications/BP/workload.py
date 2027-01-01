"""Count ordered four-player lineups across teams of consecutive sizes.

Each lineup draws four distinct players from a single team. A different
team or a different order counts as a separate lineup. The first roster
has six to twelve players and each subsequent roster has one more.
"""

from math import comb
from random import Random


def generate(seed, n):
    return n, Random(seed).randint(6, 12)


def total(n, first_size):
    """Each group of four has 24 orders. Pascal's identity gives
    C(k, 4) = C(k + 1, 5) - C(k, 5), so only the endpoints remain
    when summing over consecutive roster sizes. They coincide for n = 0.
    """
    return 24 * (comb(first_size + n, 5) - comb(first_size, 5))


def check(n, first_size):
    """Fill each position in turn, with one fewer player available each time."""
    return sum(k * (k - 1) * (k - 2) * (k - 3)
               for k in range(first_size, first_size + n))
