"""Energy above standby for daylight-controlled gallery track spotlights."""

SOURCE = "sum((run[1] + run[2]) * reading[2] * bank[2] * (part[2] - part[3]) for rail in rails for bank in banks if bank[0] == rail[0] for part in parts if part[0] == bank[1] for reading in readings if reading[1] < rail[1] for run in runs if run[0] == reading[0])"


def direct(data):
    rails = data["rails"]
    banks = data["banks"]
    parts = data["parts"]
    readings = data["readings"]
    runs = data["runs"]
    return sum((run[1] + run[2]) * reading[2] * bank[2] * (part[2] - part[3]) for rail in rails for bank in banks if bank[0] == rail[0] for part in parts if part[0] == bank[1] for reading in readings if reading[1] < rail[1] for run in runs if run[0] == reading[0])


def generate(seed, n):
    """Make a track inventory and a library of daylight profiles for open days."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows")
    state = 0 if seed is None else seed

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 4294967295
        return (state * limit) >> 32

    def mixed(rows):
        for stop in range(len(rows), 1, -1):
            pick = draw(stop)
            rows[pick], rows[stop - 1] = rows[stop - 1], rows[pick]
        return tuple(rows)

    rails, banks, parts, readings, runs = [], [], [], [], []
    models = (n + 1) // 2
    profiles = (n + 4) // 5
    for i in range(n):
        # The installer can move a bank along the rails in one room.
        room, position = divmod(i, 8)
        rails.append((i, 200 + 50 * draw(9), room, position))
        base = room * 8
        rail_id = i if draw(4) else base + draw(min(8, n - base))
        model = i if i < models else min(draw(models), draw(models))
        banks.append((rail_id, model, 1 + draw(6), i))

        # Every head has a light engine. Most have a separate driver.
        if i < models:
            parts.append((i, 0, 8000 + 500 * draw(55), 0))
        else:
            parts.append((i - models, 1, 900 + 50 * draw(43), 100 + 25 * draw(17)))

        # Each profile begins in low daylight. Further intervals and rail
        # settings share a 50-lux grid, so equality can occur naturally.
        if i < profiles:
            trace = i
            lux = 50 * draw(4)
        else:
            trace = i - profiles if i < 2 * profiles else draw(profiles)
            lux = 50 * (2 + draw(16))
        readings.append((trace, lux, 300 * (1 + draw(18)), i))

        # The same conditions can recur across several exhibition weeks.
        profile = i % profiles if i < 2 * profiles else min(draw(profiles), draw(profiles))
        runs.append((profile, 1 + draw(5), draw(3), i))

    return {
        "rails": mixed(rails),
        "banks": mixed(banks),
        "parts": mixed(parts),
        "readings": mixed(readings),
        "runs": mixed(runs),
    }
