"""Compare distance surcharge cards on the same delivery manifest."""


def _picker(seed):
    # Specify the integer draw and its mapping so results do not depend on
    # library sampling algorithms, set iteration or the Python hash seed.
    state = seed & 0xFFFFFFFF

    def pick(choices):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return choices[(state * len(choices)) >> 32]

    return pick


def _rules(pick, count):
    rules = []
    for card in range(1, count + 1):
        free = pick((5, 8, 10, 12, 15, 20))
        outer = free + pick((10, 15, 20, 25))
        trunk = outer + pick((20, 30, 40, 50))
        first = pick((18, 20, 24, 28, 32, 36))
        peak = first + pick((5, 8, 10, 15))
        last = first - pick((0, 2, 4))
        # A row changes the marginal rate on all kilometres past its start.
        rules.append((free, first, pick((100, 150, 200, 250)), card))
        rules.append((outer, peak - first, pick((0, 0, 100, 150)), card))
        rules.append((trunk, last - peak, 0, card))
    return tuple(rules)


def _manifest(pick, n):
    depots = []
    for i in range((n + 47) // 48):
        # Route index, temporary fuel adjustment, dispatch index, depot.
        route, dispatch = pick(((90, 120), (95, 115), (100, 100), (110, 95), (115, 90)))
        fuel = pick((-6, -3, 0, 0, 2, 4, 7, 10))
        depots.append((route, fuel, dispatch, 200 + i))

    contracts = []
    routes = []
    for i in range((n + 7) // 8):
        account = 10_000 + i
        volume = pick((0, 0, 5, 10, 15, 20))
        promo = pick((0, 0, 0, 3, 5))
        waiver = pick((0, 25, 50, 100)) if volume >= 10 else 0
        contracts.append((volume, account, promo, waiver))
        route, _, _, depot = pick(depots)
        if route > 100:
            km = pick((15, 20, 25, 40, 55, 65, 75, 90, 125, 150))
        else:
            km = pick((3, 5, 8, 10, 12, 15, 20, 25, 30, 35, 45, 60))
        vans = pick((1, 1, 2, 3)) if volume >= 10 else 1
        routes.append((account, km, depot, vans))

    trips = []
    for _ in range(n):
        account, km, depot, vans = pick(routes)
        # Recurring runs retain their distance. Detours and shorter rounds
        # change only the billed distance for this physical trip.
        km = max(1, km + pick((0, 0, 0, 0, -8, -3, 2, 6, 14)))
        trips.append((account, km, depot, vans))
    return tuple(trips), tuple(contracts), tuple(depots)


def _charge():
    start, change, fee = (("col", 0, k) for k in range(3))
    km, vans = ("col", 1, 1), ("col", 1, 3)
    volume, promo, waiver = (("col", 2, k) for k in (0, 2, 3))
    route, fuel, dispatch = (("col", 3, k) for k in range(3))

    distance = ("*", ("-", km, start), change)
    adjusted = ("*", distance, ("+", route, fuel))
    mileage = ("*", adjusted, ("-", ("-", 100, volume), promo))
    handling = ("*", ("*", fee, dispatch), ("-", 100, waiver))
    return ("*", vans, ("+", mileage, handling))


def generate(seed, n):
    """Return rule, trip, contract and depot tables with the grouped query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 trips")
    pick = _picker(seed)
    rules = _rules(pick, (n + 31) // 32)
    tables = (rules,) + _manifest(pick, n)
    edges = ((0, 0, "<", 1), (1, 0, "==", 1), (1, 2, "==", 3))
    return tables, edges, 3, _charge()
