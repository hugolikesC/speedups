"""Time to test every two-aisle order along a warehouse cross aisle."""

from random import Random


SOURCE = "sum(empty * (lead + near * pitch) + single * (far - near) * pitch + full * (lead + far * pitch) + 2 * handoff for far in range(n) for near in range(far))"


def generate(seed, n):
    """Return distances in metres and travel rates in milliseconds per metre."""
    if not 0 <= n <= 10**12:
        raise ValueError("expected 0 to 10**12 aisle entrances")
    rng = Random(seed)
    empty = rng.randrange(550, 851, 10)
    single = empty + rng.randrange(30, 151, 10)
    full = single + rng.randrange(30, 201, 10)
    return {
        "n": n,
        "lead": rng.randint(2, 12),
        "pitch": rng.randint(3, 7),
        "empty": empty,
        "single": single,
        "full": full,
        "handoff": rng.randrange(1500, 6501, 100),
    }


def direct(params):
    n = params["n"]
    lead = params["lead"]
    pitch = params["pitch"]
    empty = params["empty"]
    single = params["single"]
    full = params["full"]
    handoff = params["handoff"]
    return sum(
        empty * (lead + near * pitch)
        + single * (far - near) * pitch
        + full * (lead + far * pitch)
        + 2 * handoff
        for far in range(n)
        for near in range(far)
    )


def specialist(params):
    n = params["n"]
    if n < 2:
        return 0

    pitch = params["pitch"]
    empty = params["empty"]
    single = params["single"]
    full = params["full"]

    # Start with a trip to the first two entrances for each pair.
    base = (empty + full) * params["lead"] + (single + full) * pitch + 2 * params["handoff"]
    # Each triple accounts for one entrance before the first stop
    # and, on another trip, one entrance between the two stops.
    extra = (empty + single + 2 * full) * pitch
    return n * (n - 1) * (3 * base + (n - 2) * extra) // 6
