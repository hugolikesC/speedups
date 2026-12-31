"""Storage for keyboard replay fixtures covering all two-row selections."""

from random import Random


SOURCE = (
    "sum(header_bytes + (press + 1) * event_bytes for high in range(n) "
    "for low in range(high) for press in range(high + low + 2))"
)


def generate(seed, n):
    rng = Random(0 if seed is None else seed)
    return {
        "n": n,
        "header_bytes": rng.randrange(12, 65, 4),
        "event_bytes": rng.choice((1, 2, 4, 8)),
    }


def direct(params):
    n = params["n"]
    header_bytes = params["header_bytes"]
    event_bytes = params["event_bytes"]
    return sum(
        header_bytes + (press + 1) * event_bytes
        for high in range(n)
        for low in range(high)
        for press in range(high + low + 2)
    )


def specialist(params):
    n = params["n"]
    header_bytes = params["header_bytes"]
    event_bytes = params["event_bytes"]
    return n * (n * n - 1) * (12 * header_bytes + (7 * n + 10) * event_bytes) // 24
