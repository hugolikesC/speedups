"""Score proposed coach changeovers against arrival and servicing records."""

SOURCE = "sum(sample[2] * turn[2] * (departure[2] - sample[1] - turn[1]) * (departure[2] - sample[1] - turn[1]) for arrival in arrivals for departure in departures if departure[0] == arrival[0] for sample in records if sample[0] == arrival[1] for turn in turnarounds)"


def direct(data):
    arrivals = data["arrivals"]
    departures = data["departures"]
    records = data["records"]
    turnarounds = data["turnarounds"]
    return sum(
        sample[2] * turn[2]
        * (departure[2] - sample[1] - turn[1])
        * (departure[2] - sample[1] - turn[1])
        for arrival in arrivals
        for departure in departures if departure[0] == arrival[0]
        for sample in records if sample[0] == arrival[1]
        for turn in turnarounds
    )


def generate(seed, n):
    """Create a balanced set of changeover windows at a single depot."""
    state = seed & 0xffffffff

    def draw(limit):
        # Specify the integer stream and range conversion independently of
        # any library's choice or shuffle implementation.
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    arrivals = []
    departures = []
    records = []
    window = 0
    while len(arrivals) < n:
        anchor = 390 + draw(930)
        first = len(arrivals) + 1
        trips = [(first + i, anchor - draw(13), 1 + draw(24))
                 for i in range(2 + draw(4))]
        # Some recurring arrivals serve up to three timetable variants.
        # Each variant has its own outbound slots and changeover window.
        for _ in range(1 + draw(3)):
            window += 1
            for trip, planned, route in trips:
                arrivals.append((window, trip, planned, route))
                departures.append((window, len(arrivals), anchor + 10 + draw(26), 1 + draw(24)))
                observed = planned + draw(9) + draw(16) - 6
                records.append((trip, observed, 1 + draw(8), len(arrivals)))
                if len(arrivals) == n:
                    break
            if len(arrivals) == n:
                break

    # Each timing batch concerns the same standard vehicle and service.
    turnarounds = [(i, 8 + draw(9) + draw(13), 1 + draw(6), 1 + draw(12))
                   for i in range(1, n + 1)]
    for rows in (arrivals, departures, records, turnarounds):
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
    return {"arrivals": tuple(arrivals), "departures": tuple(departures),
            "records": tuple(records), "turnarounds": tuple(turnarounds)}
