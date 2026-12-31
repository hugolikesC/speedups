"""Storage for cumulative daily reports in adjacent comparison periods."""

from random import Random


SOURCE = (
    "sum(header + entry * (day + 1) for run in range(n) "
    "for before in range(run + 1) for after in range(run + 1) "
    "for day in range(before + after + 2))"
)


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "header": 8 * rng.randint(3, 12), "entry": 4 * rng.randint(2, 9)}


def direct(params):
    n = params["n"]
    header = params["header"]
    entry = params["entry"]
    return sum(
        header + entry * (day + 1)
        for run in range(n)
        for before in range(run + 1)
        for after in range(run + 1)
        for day in range(before + after + 2)
    )


def specialist(params):
    n = params["n"]
    # Summing over runs gives the same cubic factor for headers and entries.
    headers = 5 * (3 * n + 1) * params["header"]
    entries = (n * (7 * n + 19) + 4) * params["entry"]
    return n * (n + 1) * (n + 2) * (headers + entries) // 60
