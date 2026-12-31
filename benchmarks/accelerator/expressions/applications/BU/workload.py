"""Library workshop quotes with room, laptop cart and funding constraints."""


def _formula():
    people, loans, blocks = (("col", 0, k) for k in range(3))
    room_rate, setup = ("col", 1, 2), ("col", 1, 3)
    devices, hire = ("col", 2, 2), ("col", 2, 3)
    drop, pickup, prep = (("col", 3, k) for k in range(1, 4))
    grant, per_person, rebate = (("col", 4, k) for k in range(1, 4))

    room = ("+", setup, ("*", blocks, room_rate))
    logistics = ("+", drop, pickup)
    equipment = ("*", devices, ("+", prep, ("*", blocks, hire)))
    cost = ("+", room, ("+", logistics, equipment))
    funding = ("+", ("+", grant, ("*", people, per_person)),
               ("*", loans, ("*", blocks, rebate)))
    return ("-", cost, funding)


def generate(seed, n):
    """Return quote inputs for n workshop requests, with all money in cents."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")

    # A local integer recurrence fixes the same draws across Python versions.
    state = seed % 2_147_483_646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48_271 % 2_147_483_647
        return state * limit // 2_147_483_647

    room_count = (n + 31) // 32
    cart_count = (n + 47) // 48
    depot_count = (cart_count + 3) // 4
    programme_count = (n + 95) // 96

    requests = []
    for _ in range(n):
        people = (6, 10, 14, 18, 24, 28, 32)[draw(7)] + draw(5)
        loans = people - draw(people // 2 + 1)
        blocks = 2 + draw(5)
        requests.append((people, loans, blocks, draw(programme_count)))

    rooms = []
    for room in range(room_count):
        seats = (8, 12, 16, 24, 32, 40, 48)[draw(7)]
        rate = 150 + 12 * seats + 25 * draw(5)
        rooms.append((room, seats, rate, 100 * (3 + draw(7))))

    carts = []
    for cart in range(cart_count):
        # Keep up to two units out of service in each mobile cart.
        ready = (10, 16, 20, 24, 30, 36)[draw(6)] - draw(3)
        carts.append((cart, cart // 4, ready, 8 + draw(12)))

    depots = tuple((i, 200 + 50 * draw(9), 150 + 50 * draw(9), 15 + draw(31))
                   for i in range(depot_count))
    grants = tuple((i, 1000 + 100 * draw(21), 50 + 10 * draw(11), draw(21))
                   for i in range(programme_count))

    tables = (tuple(requests), tuple(rooms), tuple(carts), depots, grants)
    edges = ((0, 0, "<=", 1), (0, 1, "<=", 2), (2, 1, "==", 0), (0, 3, "==", 0))
    return tables, edges, 3, _formula()
