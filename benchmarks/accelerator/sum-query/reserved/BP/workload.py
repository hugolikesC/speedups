"""Budget balances for possible school visits to an ice rink."""


SOURCE = "sum(trip[3] - bus[1] - lesson[1] - trip[1] * (bus[2] + slot[2] + lesson[2]) - trip[2] * slot[3] for trip in trips for bus in buses if bus[0] == trip[0] for slot in sessions if slot[1] >= trip[1] for lesson in lessons if lesson[0] == slot[0])"


def direct(data):
    trips = data["trips"]
    buses = data["buses"]
    sessions = data["sessions"]
    lessons = data["lessons"]
    return sum(trip[3] - bus[1] - lesson[1] - trip[1] * (bus[2] + slot[2] + lesson[2]) - trip[2] * slot[3] for trip in trips for bus in buses if bus[0] == trip[0] for slot in sessions if slot[1] >= trip[1] for lesson in lessons if lesson[0] == slot[0])


def generate(seed, n):
    """Return equal-sized lists of class requests, offers and rink sessions."""
    # Fixed integer sampling keeps generation independent of library versions.
    value = 1 + seed % 2_147_483_646

    def draw(bound):
        nonlocal value
        value = 48271 * value % 2_147_483_647
        return value * bound // 2_147_483_647

    def codes(start, typical_max):
        clients = []
        keys = []
        while len(clients) < n:
            remaining = n - len(clients)
            size = min(remaining, 2 + draw(typical_max - 1))
            if remaining - size == 1:
                size += 1
            key = start + len(keys)
            keys.append(key)
            clients.extend([key] * size)
        # Solicit two bids per school or day when possible, then extra bids.
        bids = (keys * 2)[:n]
        while len(bids) < n:
            bids.append(keys[draw(len(keys))])
        return clients, bids

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    schools, routes = codes(1001, 5)
    days, teaching_days = codes(10001, 4)
    trips = []
    for school in schools:
        pupils = 12 + draw(21)
        rentals = pupils - draw(pupils // 2 + 1)
        budget = 100 * (170 + draw(161)) + 25 * pupils * (45 + draw(30))
        trips.append((school, pupils, rentals, budget))

    sessions = []
    previous = None
    for day in days:
        # One slot opens with all places free. Others can be partly booked.
        capacity = 32 if day != previous else 12 + draw(21)
        sessions.append((day, capacity, 25 * (24 + draw(24)), 25 * (10 + draw(11))))
        previous = day

    buses = [(school, 100 * (120 + draw(121)), 25 * (2 + draw(9)), serial)
             for serial, school in enumerate(routes, 1)]
    lessons = [(day, 100 * (50 + draw(81)), 25 * (3 + draw(10)), serial)
               for serial, day in enumerate(teaching_days, 1)]
    return {"trips": shuffled(trips), "buses": shuffled(buses),
            "sessions": shuffled(sessions), "lessons": shuffled(lessons)}
