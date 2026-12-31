"""Total completion latency for early inspections and late rechecks."""

SOURCE = "sum((early + 1) * index_us + late * link_us + (position + 1) * write_us for early in range(n) for late in range(early + 2) for position in range(early + late + 1))"


def generate(seed, n):
    return {
        "n": n,
        "index_us": 2 + (3 * seed + 1) % 11,
        "link_us": 6 + (7 * seed + 2) % 23,
        "write_us": 4 + (5 * seed + 3) % 17,
    }


def direct(params):
    n = params["n"]
    index_us = params["index_us"]
    link_us = params["link_us"]
    write_us = params["write_us"]
    return sum((early + 1) * index_us + late * link_us + (position + 1) * write_us for early in range(n) for late in range(early + 2) for position in range(early + late + 1))


def specialist(params):
    n = params["n"]
    # Sum the three operation counts separately, keeping a common divisor.
    weighted = ((9 * n + 3) * params["index_us"]
                + (5 * n + 3) * params["link_us"]
                + (7 * n + 9) * params["write_us"])
    return n * (n + 1) * (n + 2) * weighted // 24
