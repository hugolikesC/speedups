"""Press and packing counters for alternating local newspaper editions."""


NAMES = (
    "bundles", "rejects", "next_bundles", "next_rejects",
    "last_run", "printed", "packed",
)

SOURCE = (
    "last_run = 25 * bundles + rejects\n"
    "printed += last_run\n"
    "packed += last_run - rejects\n"
    "bundles, next_bundles = next_bundles, bundles\n"
    "rejects, next_rejects = next_rejects, rejects"
)


def generate(seed):
    """Start after zero or more complete runs in a synthetic print schedule."""
    city = 440 + (17 * seed + 31) % 281
    county = 120 + (29 * seed + 19) % 241
    city_rejects = (13 * seed + 20) % 161
    county_rejects = (17 * seed + 7) % 121
    nights, city_done = divmod(seed % 64, 2)
    packed = 25 * nights * (city + county)
    printed = packed + nights * (city_rejects + county_rejects)
    last_run = 25 * county + county_rejects if nights else 0
    if city_done:
        last_run = 25 * city + city_rejects
        printed += last_run
        packed += 25 * city
        return county, county_rejects, city, city_rejects, last_run, printed, packed
    return city, city_rejects, county, county_rejects, last_run, printed, packed


def direct(state, ticks):
    bundles, rejects, next_bundles, next_rejects, last_run, printed, packed = state
    for _ in range(ticks):
        last_run = 25 * bundles + rejects
        printed += last_run
        packed += last_run - rejects
        bundles, next_bundles = next_bundles, bundles
        rejects, next_rejects = next_rejects, rejects
    return bundles, rejects, next_bundles, next_rejects, last_run, printed, packed
