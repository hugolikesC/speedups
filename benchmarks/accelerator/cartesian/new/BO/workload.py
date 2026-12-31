"""Walking distance saved by opening a second restaurant service station."""

from random import Random


def _service(rng):
    # Twelve bays line a 24 m aisle. Larger booths are at the far end.
    bay = rng.randrange(12)
    capacity = 2 if bay < 3 else 4 if bay < 9 else 6
    guests = rng.randint(max(1, capacity - 2), capacity)
    water = (guests + 2) // 3 + rng.randrange(2)
    clearing = ((guests + 3) // 4) * rng.choice((1, 2, 2, 3))
    supplies = rng.randrange(1 + guests // 2)
    return 100 + 200 * bay, water, clearing, supplies


def _layout(rng):
    # The water tap, dish return and supplies share one service corridor.
    approach = 10 * rng.randint(5, 30)
    first = 10 * rng.randint(4, 9)
    pitch = 10 * rng.randint(7, 12)
    positions = [first, first + pitch, first + 2 * pitch]
    rng.shuffle(positions)
    return approach, *positions


def _roster(rng):
    # Of fourteen shifts, some open all three posts, others just one or none.
    full = rng.randint(4, 10)
    single = [0, 0, 0]
    for _ in range(14 - full):
        post = rng.choice((0, 1, 1, 2, None, None))
        if post is not None:
            single[post] += 1
    return full, *single


def _saving():
    position = ("col", 0, 0)
    front = ("+", position, 150)
    rear = ("+", ("-", 2400, position), ("col", 1, 0))
    full = ("col", 2, 0)

    def task(k):
        trips = ("col", 0, k)
        open_shifts = ("+", full, ("col", 2, k))
        destination = ("+", rear, ("col", 1, k))
        return ("*", ("*", trips, open_shifts), ("-", front, destination))

    # Only trips that switch stations change the walking distance.
    return ("*", 2, ("+", ("+", task(1), task(2)), task(3)))


def generate(seed, n):
    """Return shift observations, rear layouts, weekly rosters and net saving."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 service observations")
    rng = Random(seed)
    service = tuple(_service(rng) for _ in range(n))
    layouts = tuple(_layout(rng) for _ in range((n + 15) // 16))
    rosters = tuple(_roster(rng) for _ in range((n + 31) // 32))
    return (service, layouts, rosters), _saving()
