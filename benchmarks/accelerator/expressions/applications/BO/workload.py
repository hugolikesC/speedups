"""Price alternative placements for museum audio guide bookings."""

from random import Random


class _Draws:
    """Keep integer choices independent of changes to randrange and choice."""

    def __init__(self, seed):
        self.bits = Random(seed).getrandbits

    def below(self, limit):
        width = (limit - 1).bit_length()
        value = self.bits(width)
        while value >= limit:
            value = self.bits(width)
        return value

    def integer(self, low, high):
        return low + self.below(high - low + 1)

    def pick(self, choices):
        return choices[self.below(len(choices))]


def _booking(rng, profiles):
    # Lower profile numbers represent more popular tours and languages.
    profile = min(rng.below(profiles), rng.below(profiles))
    if rng.below(3) == 0:
        listeners = rng.integer(12, 38)
        concessions = listeners - 2  # School group with two adults
    else:
        listeners = rng.integer(3, 24)
        concessions = rng.integer(0, listeners // 3)
    fare = 400 + 50 * (profile % 4) - 25 * (listeners // 12)
    return profile, listeners, concessions, fare


def _edition(rng, i, profiles):
    version, profile = divmod(i, profiles)
    # Longer routes have higher base fares. Longer editions cost more to play.
    minutes = 25 + 5 * (profile % 4) + 10 * (version % 4)
    royalty = 15 + minutes // 2 + rng.below(21)
    licence = 50 * rng.integer(2, 12)
    return profile, minutes, royalty, licence


def _slot(rng):
    length = rng.pick((45, 60, 60, 75, 90))
    handover = rng.pick((5, 10, 15))
    attendants = rng.pick((1, 1, 1, 2))
    wage = rng.pick((30, 35, 40, 45))
    return length - handover, handover, attendants, wage


def _cart(rng):
    receivers = rng.pick((8, 12, 16, 20, 24, 24, 30, 36, 40))
    dispatch = 50 * rng.integer(2, 8)
    rent = 2 + receivers // 6 + rng.below(3)
    cover = rng.integer(8, 25)
    return receivers, dispatch, rent, cover


def _margin():
    listeners, concessions, fare = (("col", 0, k) for k in (1, 2, 3))
    duration, royalty, licence = (("col", 1, k) for k in (1, 2, 3))
    handover, attendants, wage = (("col", 2, k) for k in (1, 2, 3))
    dispatch, rent, cover = (("col", 3, k) for k in (1, 2, 3))
    net_fare = ("-", ("-", fare, royalty), cover)
    receipts = ("-", ("*", listeners, net_fare), ("*", 100, concessions))
    per_minute = ("+", ("*", attendants, wage), rent)
    timed_cost = ("*", ("+", duration, handover), per_minute)
    return ("-", ("-", receipts, ("+", licence, dispatch)), timed_cost)


def generate(seed, n):
    """Return bookings, editions, slots and carts with the placement rules."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 bookings")
    rng = _Draws(seed)
    profiles = min(128, (n + 15) // 16)
    bookings = tuple(_booking(rng, profiles) for _ in range(n))
    editions = tuple(_edition(rng, i, profiles) for i in range((n + 7) // 8))
    slots = tuple(_slot(rng) for _ in range((n + 3) // 4))
    carts = tuple(_cart(rng) for _ in range((n + 31) // 32))
    edges = ((0, 0, "==", 0), (1, 1, "<=", 0), (0, 1, "<=", 0))
    return (bookings, editions, slots, carts), edges, 0, _margin()
