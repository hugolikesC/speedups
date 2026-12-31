"""Forecast bridge, trolley and hoist usage for a pallet shuttle."""


def _move(axis, distance, next_mass=None, release=False):
    rows = [[0] * 9 for _ in range(8)]
    for i in range(8):
        rows[i][i] = 1
    rows[axis][-1] = distance
    rows[axis + 4][3] = abs(distance)
    if next_mass is not None:
        rows[3][3] = 0
        rows[3][-1] = next_mass
    if release:
        rows[7][3] = 1
        rows[7][-1] = -next_mass
    return tuple(map(tuple, rows))


def generate(seed, ticks):
    # Fixed integer draws keep the same layout on every Python version.
    def draw(size):
        nonlocal seed
        seed = (6364136223846793005 * seed + 1442695040888963407) & 0xffffffffffffffff
        return (seed * size) >> 64

    x = 120 + draw(250)
    y = 100 + draw(100)
    dx = 245 + draw(506)
    dy = 100 + draw(301)
    if draw(2):
        x, dx = x + dx, -dx
    if draw(2):
        y, dy = y + dy, -dy

    pickup = 65 + draw(80)
    destination = 45 + draw(111)
    clearance = 290 + draw(141)
    rise = clearance - pickup
    drop = clearance - destination

    tare = 35 + draw(41)
    payload = 90 + draw(231)
    measured = payload + draw(31) - 15
    completed = draw(3)
    # Earlier standard trips have one loaded and one empty traversal per axis.
    mass_sum = completed * (payload + 2 * tare)
    state = (x, y, pickup, tare + measured, mass_sum * abs(dx),
             mass_sum * abs(dy), mass_sum * (rise + drop), completed * payload)
    schedule = (
        _move(2, rise),
        _move(0, dx),
        _move(1, dy),
        _move(2, -drop, tare, release=True),
        _move(2, drop),
        _move(0, -dx),
        _move(1, -dy),
        _move(2, -rise, tare + payload),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Apply each leg in order, using local variables for complete trips."""
    trips, tail = divmod(ticks, 8)
    if trips:
        x, y, z, mass, bridge, trolley, hoist, delivered = state
        rise = schedule[0][2][-1]
        dx = schedule[1][0][-1]
        dy = schedule[2][1][-1]
        drop = -schedule[3][2][-1]
        tare = schedule[3][3][-1]
        loaded = schedule[7][3][-1]
        span_x, span_y = abs(dx), abs(dy)
        for _ in range(trips):
            z += rise
            hoist += mass * rise
            x += dx
            bridge += mass * span_x
            y += dy
            trolley += mass * span_y
            z -= drop
            hoist += mass * drop
            delivered += mass - tare
            mass = tare

            z += drop
            hoist += mass * drop
            x -= dx
            bridge += mass * span_x
            y -= dy
            trolley += mass * span_y
            z -= rise
            hoist += mass * rise
            mass = loaded
        state = (x, y, z, mass, bridge, trolley, hoist, delivered)

    if tail:
        fields = list(state)
        for leg, axis in enumerate((2, 0, 1, 2, 2, 0, 1)[:tail]):
            distance = schedule[leg][axis][-1]
            fields[axis] += distance
            fields[axis + 4] += fields[3] * abs(distance)
            if leg == 3:
                tare = schedule[leg][3][-1]
                fields[7] += fields[3] - tare
                fields[3] = tare
        state = tuple(fields)
    return state
