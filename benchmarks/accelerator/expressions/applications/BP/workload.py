"""Budget headroom for compatible stage lighting rental quotes."""


def _booking(draw):
    days = (1, 1, 1, 2, 2, 3, 4, 7)[draw(8)]
    minimum = 4 * (1 + draw(9))
    km = 5 * (1 + draw(24))
    daily = 5000 + minimum * (1600 + 100 * draw(9))
    budget = days * daily + 7200 + 2 * (5000 + 190 * km)
    return days, minimum, km, budget


def _rig(draw):
    cases = 1 + draw(10)
    profile = draw(4)
    kg = 25 + cases * (40 + 5 * draw(6))
    daily = 1800 + cases * (4800 + 400 * draw(8))
    return 4 * cases, profile, kg, daily


def _desk(draw):
    profile = draw(4)
    daily = 2500 + 500 * profile + 250 * draw(8)
    minutes = 10 * (3 + profile + draw(5))
    labor_per_minute = 75 + 5 * draw(10)
    return profile, daily, minutes, labor_per_minute


def _van(draw):
    # Payload in kilograms after reserving space and weight for the console.
    payload = 50 * (3 + draw(12))
    dispatch = 2600 + 5 * payload + 200 * draw(6)
    per_km = 60 + payload // 10 + 5 * draw(5)
    per_kg = 2 + draw(6)
    return payload, dispatch, per_km, per_kg


def _headroom():
    days, _, km, budget = (("col", 0, k) for k in range(4))
    _, _, kg, rig_day = (("col", 1, k) for k in range(4))
    _, desk_day, minutes, labor = (("col", 2, k) for k in range(4))
    _, dispatch, mileage, handling = (("col", 3, k) for k in range(4))

    hire = ("*", days, ("+", rig_day, desk_day))
    programming = ("*", minutes, labor)
    travel = ("*", ("*", 2, km), mileage)
    trip = ("+", ("+", dispatch, travel), ("*", kg, handling))
    return ("-", budget, ("+", ("+", hire, programming), ("*", 2, trip)))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 bookings")

    # A fixed integer recurrence keeps the draw sequence independent of
    # changes to the interpreter's random sampling routines.
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = (48271 * state) % 2147483647
        return (state * limit) // 2147483647

    bookings = tuple(_booking(draw) for _ in range(n))
    rigs = tuple(_rig(draw) for _ in range(max(1, n // 2)))
    desks = tuple(_desk(draw) for _ in range(max(1, n // 4)))
    vans = tuple(_van(draw) for _ in range(max(1, n // 3)))
    edges = ((0, 1, "<=", 0), (1, 1, "==", 0), (1, 2, "<=", 0))
    return (bookings, rigs, desks, vans), edges, 0, _headroom()
