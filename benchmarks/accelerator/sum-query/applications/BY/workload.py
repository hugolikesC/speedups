"""Price possible assignments on a warehouse's scheduled pick loops."""


SOURCE = "sum(10 * cart[3] + picker[1] * (route[1] * cart[1] + route[2] + wave[1] * cart[2] + wave[2] * picker[2] + wave[3] * picker[3]) for wave in waves for route in routes if wave[0] < route[0] for cart in carts if cart[0] >= wave[1] for picker in pickers if route[3] == picker[0])"


def direct(data):
    waves = data["waves"]
    routes = data["routes"]
    carts = data["carts"]
    pickers = data["pickers"]
    return sum(
        10 * cart[3] + picker[1] * (
            route[1] * cart[1] + route[2] + wave[1] * cart[2]
            + wave[2] * picker[2] + wave[3] * picker[3]
        )
        for wave in waves
        for route in routes if wave[0] < route[0]
        for cart in carts if cart[0] >= wave[1]
        for picker in pickers if route[3] == picker[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    state = seed & 0xffffffff

    def draw(bound):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * bound) >> 32

    # The warehouse releases batches on a quarter-hour grid for twelve hours.
    waves = []
    for _ in range(n):
        ready = 15 * draw(48)
        lines = 1 + draw(20)
        units = lines + draw(3 * lines + 1)
        per_tote = 7 + draw(5)
        totes = (units + per_tote - 1) // per_tote
        waves.append((ready, totes, lines, units))

    # Every loop serves the same picking area. Crossings delay busy runs.
    routes = []
    departures = min(48, (n + 2) // 3)
    for i in range(departures):
        cutoff = 15 * (48 * (i + 1) // departures)
        shift = int(cutoff > 360)
        delay = 5 * draw(17) + (30 if 240 <= cutoff <= 420 else 0)
        routes.append((cutoff, 20 + draw(46), delay, shift))

    # Large powered carts trade a higher hire fee for quicker travel.
    carts = []
    capacities = (12, 4, 8, 12, 6, 2, 10, 4)
    for i in range(min(48, (n + 3) // 4)):
        capacity = capacities[i % len(capacities)]
        travel = (6 if capacity >= 10 else 9) + draw(3)
        load = 4 + draw(6)
        hire = 12 + 7 * capacity + draw(16)
        carts.append((capacity, travel, load, hire))

    pickers = []
    for i in range(min(96, (n + 1) // 2)):
        shift = 1 - i % 2
        experience = draw(4)
        rate = 8 + experience + shift
        per_line = 23 - 4 * experience + draw(6)
        per_unit = 1 + draw(4)
        pickers.append((shift, rate, per_line, per_unit))

    return {
        "waves": tuple(waves),
        "routes": tuple(routes),
        "carts": tuple(carts),
        "pickers": tuple(pickers),
    }
