"""Meal capacity margins for food trucks at scheduled stops."""


SOURCE = "sum(truck[2] + truck[3] + (stop[2] - drill[3]) * (truck[0] - drill[1] - drill[2]) - stop[3] - stop[2] * (crowd[1] + 2 * crowd[2]) - crowd[3] for stop in stops for truck in trucks if truck[0] >= stop[1] for drill in drills if drill[0] == truck[1] for crowd in forecasts if crowd[0] == stop[0])"


def direct(data):
    stops = data["stops"]
    trucks = data["trucks"]
    drills = data["drills"]
    forecasts = data["forecasts"]
    return sum(
        truck[2] + truck[3]
        + (stop[2] - drill[3]) * (truck[0] - drill[1] - drill[2])
        - stop[3] - stop[2] * (crowd[1] + 2 * crowd[2]) - crowd[3]
        for stop in stops
        for truck in trucks if truck[0] >= stop[1]
        for drill in drills if drill[0] == truck[1]
        for crowd in forecasts if crowd[0] == stop[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 stops")
    state = seed & 0xFFFFFFFF

    def draw(bound):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * bound) >> 32

    # Busy zones ask for a higher posted rate and draw more walk-ups.
    stops = tuple(
        (zone, 12 + 4 * zone + 2 * draw(3), 4 + draw(9), 4 + draw(41))
        for zone in (i % 4 for i in range(n))
    )
    # Three kitchen layouts have overlapping ranges of advertised rates.
    trucks = tuple(
        (16 + 4 * layout + 2 * draw(7), layout, 2 + draw(13), draw(9))
        for layout in (i % 3 for i in range((3 * n + 3) // 4))
    )
    drills = tuple(
        (i % 3, draw(5), draw(4), draw(3))
        for i in range((n + 1) // 2)
    )
    forecasts = tuple(
        (zone, 4 + 2 * zone + draw(7), 1 + zone // 2 + draw(4), 8 * draw(4))
        for zone in (i % 4 for i in range((2 * n + 2) // 3))
    )
    return {
        "stops": stops,
        "trucks": trucks,
        "drills": drills,
        "forecasts": forecasts,
    }
